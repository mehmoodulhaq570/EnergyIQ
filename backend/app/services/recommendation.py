"""Solar recommendation and ROI engine.

For each candidate size it simulates a typical day in every month hour by hour:
solar output against the household's load, with an optional battery, then bills
what is still taken from the grid and credits what is exported.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

from app.schemas.bill import BillOptions
from app.schemas.catalog import ResolvedLocation
from app.schemas.energy_profile import PropertyType
from app.schemas.recommendation import (
    BatteryOption,
    CashFlowYear,
    CostBreakdown,
    LoanSummary,
    MonthlySolarDetail,
    SolarCandidate,
    SolarPreferences,
    SolarRecommendationRequest,
    SolarRecommendationResponse,
)
from app.services.bill import compute_bill, normalize_customer_type
from app.services.catalog import resolve_location
from app.services.consumption import DEFAULT_DAYTIME_SHARE, seasonal_shape
from app.services.data_store import system_costs, usage_profiles
from app.services.finance import irr, monthly_installment, npv, payback_years
from app.services.solar import DAYS_IN_MONTH, MONTHS, monthly_kwh_per_kw, solar_hourly_shape

PANEL_WATTS = 580
DAY_HOURS = range(7, 18)  # 7:00 to 17:59 counts as daytime
MAX_KW = {PropertyType.house: 25.0, PropertyType.apartment: 10.0, PropertyType.small_business: 50.0}
BATTERY_CHOICES = [0.0, 5.0, 10.0, 15.0]


@dataclass
class Settings:
    location: ResolvedLocation
    property_type: PropertyType
    load: list[float]
    load_shape: list[float]
    bill_options: BillOptions
    before_protected: list[bool | None]
    bills_before: list[float]
    prefs: SolarPreferences
    export_rate: float
    escalation: float
    discount: float
    years: int
    co2: float
    per_kw_gen: list[float]
    gen_meta: dict


@dataclass
class Evaluation:
    kw: float
    battery: float
    candidate: SolarCandidate
    monthly: list[MonthlySolarDetail]
    cash_flows: list[float]
    costs: CostBreakdown
    yearly_costs: list[float]
    yearly_savings: list[float]


def hourly_load_shape(property_type: PropertyType, daytime_share: float) -> list[float]:
    base = usage_profiles()["load_shape_24h"][property_type.value]
    total = sum(base)
    base = [b / total for b in base]
    day = sum(base[h] for h in DAY_HOURS)
    night = 1 - day
    target = min(max(daytime_share, 0.05), 0.95)
    return [b * (target / day if h in DAY_HOURS else (1 - target) / night) for h, b in enumerate(base)]


def _simulate_day(load: list[float], solar: list[float], battery_kwh: float) -> tuple[float, float, float]:
    """Returns (self_consumed, imported, exported) kWh for one day."""
    costs = system_costs()
    usable = battery_kwh * costs["battery_usable_fraction"]
    one_way = math.sqrt(costs["battery_round_trip_efficiency"])
    soc = 0.0
    totals = (0.0, 0.0, 0.0)
    for _ in range(2):  # second pass starts with the charge left at midnight
        self_used = imported = exported = 0.0
        for h in range(24):
            direct = min(load[h], solar[h])
            self_used += direct
            surplus = solar[h] - direct
            deficit = load[h] - direct
            if surplus > 0 and usable > 0:
                charge = min(surplus * one_way, usable - soc)
                soc += charge
                surplus -= charge / one_way if one_way else 0
            if deficit > 0 and soc > 0:
                discharge = min(deficit, soc * one_way)
                soc -= discharge / one_way
                deficit -= discharge
                self_used += discharge
            exported += max(surplus, 0)
            imported += max(deficit, 0)
        totals = (self_used, imported, exported)
    return totals


def _cost_breakdown(kw: float, battery: float, prefs: SolarPreferences) -> CostBreakdown:
    c = system_costs()
    inverter_type = "hybrid" if battery > 0 else prefs.inverter_type
    fixed = c["fixed_costs_pkr"] if prefs.fixed_costs_pkr is None else prefs.fixed_costs_pkr
    battery_cost = battery * (prefs.battery_pkr_per_kwh or c["battery_pkr_per_kwh"])
    if prefs.cost_per_kw_pkr is not None:
        turnkey = kw * prefs.cost_per_kw_pkr
        parts = {
            "panels": turnkey * 0.4,
            "inverter": turnkey * 0.3,
            "structure": turnkey * 0.2,
            "install": turnkey * 0.1,
        }
    else:
        parts = {
            "panels": kw * 1000 * c["panels_pkr_per_w"],
            "inverter": kw * c["inverter_pkr_per_kw"][inverter_type],
            "structure": kw * c["structure_and_wiring_pkr_per_kw"],
            "install": kw * c["installation_pkr_per_kw"],
        }
    total = sum(parts.values()) + battery_cost + fixed
    return CostBreakdown(
        panels_pkr=round(parts["panels"], 0),
        inverter_pkr=round(parts["inverter"], 0),
        structure_and_wiring_pkr=round(parts["structure"], 0),
        installation_pkr=round(parts["install"], 0),
        battery_pkr=round(battery_cost, 0),
        fixed_costs_pkr=round(fixed, 0),
        total_pkr=round(total, 0),
    )


def _bill_after(s: Settings, month: int, imported: float, exported: float) -> tuple[float, float]:
    """Returns (grid bill, export credit) for the month."""
    options = s.bill_options.model_copy(update={"is_protected": s.before_protected[month]})
    mode = s.prefs.metering_mode
    if mode == "net_metering":
        billed_units = max(imported - exported, 0.0)
        credit = max(exported - imported, 0.0) * s.export_rate
    elif mode == "net_billing":
        billed_units = imported
        credit = exported * s.export_rate
    else:
        billed_units, credit = imported, 0.0
    return round(compute_bill(billed_units, options).total, 2), round(credit, 2)


def evaluate(s: Settings, kw: float, battery: float) -> Evaluation:
    c = system_costs()
    monthly: list[MonthlySolarDetail] = []
    total_load = total_gen = total_self = total_export = total_import = 0.0
    bills_after = []
    total_credit = 0.0

    for m in range(12):
        days = DAYS_IN_MONTH[m]
        gen = s.per_kw_gen[m] * kw
        daily_load = [s.load[m] / days * f for f in s.load_shape]
        daily_solar = [gen / days * f for f in solar_hourly_shape(s.location.latitude, m)]
        self_used, imported, exported = (v * days for v in _simulate_day(daily_load, daily_solar, battery))
        grid_bill, credit = _bill_after(s, m, imported, exported)
        after = grid_bill - credit
        total_credit += credit
        bills_after.append(after)
        monthly.append(
            MonthlySolarDetail(
                month=MONTHS[m],
                load_kwh=round(s.load[m], 1),
                generation_kwh=round(gen, 1),
                self_consumed_kwh=round(self_used, 1),
                imported_kwh=round(imported, 1),
                exported_kwh=round(exported, 1),
                bill_before_pkr=round(s.bills_before[m], 0),
                bill_after_pkr=round(after, 0),
            )
        )
        total_load += s.load[m]
        total_gen += gen
        total_self += self_used
        total_export += exported
        total_import += imported

    annual_savings = sum(s.bills_before) - sum(bills_after)
    costs = _cost_breakdown(kw, battery, s.prefs)
    capex = costs.total_pkr
    degradation = s.prefs.degradation_percent_per_year / 100
    maintenance = (capex - costs.battery_pkr) * c["annual_maintenance_percent"] / 100

    flows = [-capex]
    yearly_savings, yearly_costs = [0.0], [capex]
    for year in range(1, s.years + 1):
        # Avoided grid cost rises with the tariff; the export rate stays flat.
        wear = (1 - degradation) ** (year - 1)
        avoided = (annual_savings - total_credit) * (1 + s.escalation) ** (year - 1)
        savings = (avoided + total_credit) * wear
        cost = maintenance
        if year == c["inverter_replacement_year"]:
            cost += costs.inverter_pkr * c["inverter_replacement_fraction"]
        if battery > 0 and year % c["battery_life_years"] == 0 and year < s.years:
            cost += costs.battery_pkr * c["inverter_replacement_fraction"]
        yearly_savings.append(savings)
        yearly_costs.append(cost)
        flows.append(savings - cost)

    rate = irr(flows)
    candidate = SolarCandidate(
        system_capacity_kw=kw,
        battery_kwh=battery,
        expected_generation_kwh=round(total_gen / 12, 2),
        usable_generation_kwh=round(total_self / 12, 2),
        exported_kwh=round(total_export / 12, 2),
        offset_ratio=round(min((total_self + total_export) / total_load, 9.99), 3),
        self_sufficiency=round(total_self / total_load, 3),
        estimated_bill_after_solar_pkr=round(sum(bills_after) / 12, 2),
        monthly_savings_pkr=round(annual_savings / 12, 2),
        annual_savings_pkr=round(annual_savings, 2),
        system_cost_pkr=capex,
        payback_years=payback_years(flows),
        roi_percent=round(annual_savings / capex * 100, 2) if capex else 0.0,
        npv_pkr=round(npv(s.discount, flows), 0),
        irr_percent=round(rate * 100, 2) if rate is not None else None,
        lifetime_savings_pkr=round(sum(flows), 0),
        co2_avoided_kg_month=round((total_self + total_export) / 12 * s.co2, 2),
        fits_roof=True,
    )
    return Evaluation(kw, battery, candidate, monthly, flows, costs, yearly_costs, yearly_savings)


def _candidate_sizes(s: Settings, annual_gen_per_kw: float) -> tuple[list[float], list[str]]:
    notes = []
    c = system_costs()
    annual_load = sum(s.load)
    demand_cap = c["max_offset_of_yearly_use"] * annual_load / max(annual_gen_per_kw, 1)
    upper = min(MAX_KW[s.property_type], max(1.0, math.ceil(demand_cap * 2) / 2))
    if s.prefs.roof_area_m2:
        roof_cap = math.floor(s.prefs.roof_area_m2 / c["roof_area_m2_per_kw"] * 2) / 2
        if roof_cap < upper:
            notes.append(f"Your roof fits about {roof_cap:g} kW, so larger systems were not considered.")
        upper = min(upper, roof_cap)
    if s.prefs.sanctioned_load_kw:
        if s.prefs.sanctioned_load_kw < upper:
            notes.append(f"Net metering is limited to your sanctioned load ({s.prefs.sanctioned_load_kw:g} kW).")
        upper = min(upper, s.prefs.sanctioned_load_kw)
    if s.prefs.max_system_kw:
        upper = min(upper, s.prefs.max_system_kw)
    lower = s.prefs.min_system_kw or 1.0
    upper = max(upper, lower, 0.5)
    lower = min(lower, upper)
    sizes = []
    kw = math.ceil(lower * 2) / 2
    while kw <= upper + 1e-9:
        sizes.append(round(kw, 1))
        kw += 0.5
    if not sizes:
        sizes = [round(max(upper, 0.5), 1)]
    return sizes, notes


def _pick(evaluations: list[Evaluation], goal: str) -> Evaluation:
    if goal == "fastest_payback":
        return min(
            evaluations,
            key=lambda e: (
                e.candidate.payback_years if e.candidate.payback_years is not None else 999,
                -e.candidate.npv_pkr,
            ),
        )
    if goal == "max_independence":
        positive = [e for e in evaluations if e.candidate.npv_pkr >= 0] or evaluations
        return max(positive, key=lambda e: (round(e.candidate.self_sufficiency, 2), e.candidate.npv_pkr))
    return max(evaluations, key=lambda e: e.candidate.npv_pkr)


def _reasons(best: Evaluation, evaluations: list[Evaluation], s: Settings) -> list[str]:
    c = best.candidate
    reasons = []
    goal_text = {
        "max_savings": "the highest 25-year value",
        "fastest_payback": "the fastest payback",
        "max_independence": "the most independence from the grid that still pays for itself",
    }[s.prefs.goal]
    reasons.append(
        f"{c.system_capacity_kw:g} kW gives {goal_text} out of {len(evaluations)} sizes checked "
        f"(1-{evaluations[-1].kw:g} kW)."
    )
    by_kw = {e.kw: e for e in evaluations}
    bigger = by_kw.get(round(best.kw + 1, 1)) or by_kw.get(round(best.kw + 0.5, 1))
    smaller = by_kw.get(round(best.kw - 1, 1)) or by_kw.get(round(best.kw - 0.5, 1))
    if bigger:
        extra_cost = bigger.candidate.system_cost_pkr - c.system_cost_pkr
        extra_saving = bigger.candidate.annual_savings_pkr - c.annual_savings_pkr
        extra_export = bigger.candidate.exported_kwh - c.exported_kwh
        text = (
            f"Going to {bigger.kw:g} kW would cost Rs. {extra_cost:,.0f} more and save Rs. {extra_saving:,.0f} "
            f"more a year"
        )
        if extra_export > 1 and s.prefs.metering_mode != "net_metering":
            text += (
                f"; most of the extra {extra_export:,.0f} kWh/month would be exported at "
                f"Rs. {s.export_rate:g}/kWh instead of saving the full tariff"
            )
        reasons.append(text + ".")
    elif len(evaluations) > 1:
        reasons.append(
            f"This is the largest size considered: about {system_costs()['max_offset_of_yearly_use'] * 100:.0f}% of your "
            "yearly use, or your roof or sanctioned-load limit."
        )
    if smaller:
        reasons.append(
            f"A smaller {smaller.kw:g} kW system would save Rs. "
            f"{c.annual_savings_pkr - smaller.candidate.annual_savings_pkr:,.0f} less each year."
        )
    reasons.append(
        f"It covers {c.self_sufficiency * 100:.0f}% of your use directly from the panels"
        + (f" and exports about {c.exported_kwh:,.0f} kWh a month." if c.exported_kwh > 1 else ".")
    )
    return reasons


def _loan(best: Evaluation, prefs: SolarPreferences) -> LoanSummary | None:
    if prefs.financing is None:
        return None
    f = prefs.financing
    cost = best.candidate.system_cost_pkr
    down = cost * f.down_payment_percent / 100
    principal = cost - down
    emi = monthly_installment(principal, f.markup_percent, f.tenure_years)
    savings = best.candidate.monthly_savings_pkr
    return LoanSummary(
        principal_pkr=round(principal, 0),
        down_payment_pkr=round(down, 0),
        monthly_installment_pkr=round(emi, 0),
        total_markup_pkr=round(emi * f.tenure_years * 12 - principal, 0),
        average_monthly_savings_pkr=round(savings, 0),
        monthly_net_pkr=round(savings - emi, 0),
    )


def build_settings(payload: SolarRecommendationRequest) -> Settings:
    c = system_costs()
    location = resolve_location(payload.location_city, payload.latitude, payload.longitude)
    if payload.monthly_profile_kwh:
        load = list(payload.monthly_profile_kwh)
    else:
        load = [
            payload.monthly_consumption_kwh * f for f in seasonal_shape(payload.property_type, location.climate_zone)
        ]
    customer = payload.customer_type or (
        "commercial" if payload.property_type == PropertyType.small_business else "residential"
    )
    options = BillOptions(
        customer_type=customer,  # type: ignore[arg-type]
        disco=payload.disco or location.disco,
        is_protected=payload.is_protected,
        connection_phase=payload.connection_phase,
        is_tax_filer=payload.is_tax_filer,
    )
    before_protected: list[bool | None] = []
    bills_before = []
    for kwh in load:
        result = compute_bill(kwh, options)
        bills_before.append(result.total)
        # Keep the same protected status after solar as before it.
        before_protected.append(
            None
            if normalize_customer_type(customer) == "commercial"
            else result.category in {"protected", "protected_lifeline"}
        )
    daytime = (
        payload.daytime_share if payload.daytime_share is not None else DEFAULT_DAYTIME_SHARE[payload.property_type]
    )
    per_kw, meta = monthly_kwh_per_kw(location, payload, 1)
    return Settings(
        location=location,
        property_type=payload.property_type,
        load=load,
        load_shape=hourly_load_shape(payload.property_type, daytime),
        bill_options=options,
        before_protected=before_protected,
        bills_before=bills_before,
        prefs=payload,
        export_rate=c["export_rate_pkr_per_kwh"]
        if payload.export_rate_pkr_per_kwh is None
        else payload.export_rate_pkr_per_kwh,
        escalation=(
            c["tariff_escalation_percent_per_year"]
            if payload.tariff_escalation_percent is None
            else payload.tariff_escalation_percent
        )
        / 100,
        discount=(
            c["discount_rate_percent"] if payload.discount_rate_percent is None else payload.discount_rate_percent
        )
        / 100,
        years=payload.analysis_years or c["analysis_years"],
        co2=payload.co2_factor_kg_per_kwh or c["grid_co2_kg_per_kwh"],
        per_kw_gen=per_kw,
        gen_meta=meta,
    )


def recommend_solar_system(payload: SolarRecommendationRequest) -> SolarRecommendationResponse:
    s = build_settings(payload)
    c = system_costs()
    sizes, size_notes = _candidate_sizes(s, sum(s.per_kw_gen))
    evaluations = [evaluate(s, kw, payload.battery_kwh) for kw in sizes]
    best = _pick(evaluations, payload.goal)

    battery_sizes = sorted(set(BATTERY_CHOICES + [payload.battery_kwh]))
    daily_load = sum(s.load) / 365
    battery_options = []
    for size in battery_sizes:
        e = best if size == payload.battery_kwh else evaluate(s, best.kw, size)
        battery_options.append(
            BatteryOption(
                battery_kwh=size,
                system_cost_pkr=e.candidate.system_cost_pkr,
                annual_savings_pkr=e.candidate.annual_savings_pkr,
                payback_years=e.candidate.payback_years,
                npv_pkr=e.candidate.npv_pkr,
                self_sufficiency=e.candidate.self_sufficiency,
                backup_hours=round(size * c["battery_usable_fraction"] / (daily_load / 24), 1) if daily_load else 0.0,
            )
        )

    cumulative = 0.0
    cash_flow = []
    for year, net in enumerate(best.cash_flows):
        cumulative += net
        cash_flow.append(
            CashFlowYear(
                year=year,
                savings_pkr=round(best.yearly_savings[year], 0),
                costs_pkr=round(best.yearly_costs[year], 0),
                net_pkr=round(net, 0),
                cumulative_pkr=round(cumulative, 0),
            )
        )

    cand = best.candidate
    notes = [
        f"Compared {len(sizes)} system sizes with an hour-by-hour model of a typical day in each month.",
        {
            "net_billing": f"Net billing: grid units are charged at the normal tariff and exported units earn Rs. {s.export_rate:g}/kWh.",
            "net_metering": f"Net metering: exported units cancel out imported units; any extra earns Rs. {s.export_rate:g}/kWh.",
            "none": "No net metering: power not used on site is lost.",
        }[payload.metering_mode],
        "Your protected or unprotected status is kept the same after solar as before it.",
        *size_notes,
        "Prices are planning assumptions. Get installer quotes before you buy.",
    ]
    if payload.load_shedding_hours_per_day and best.battery == 0:
        notes.append(
            f"You have about {payload.load_shedding_hours_per_day:g} hours of load-shedding a day. An on-grid system "
            "switches off during outages; see the battery options for backup."
        )

    annual_load = sum(s.load)
    return SolarRecommendationResponse(
        location=s.location,
        location_city=s.location.city,
        goal=payload.goal,
        metering_mode=payload.metering_mode,
        recommended_system_kw=cand.system_capacity_kw,
        battery_kwh=best.battery,
        panel_count=math.ceil(cand.system_capacity_kw * 1000 / PANEL_WATTS),
        roof_area_needed_m2=round(cand.system_capacity_kw * c["roof_area_m2_per_kw"], 1),
        expected_generation_kwh=cand.expected_generation_kwh,
        usable_generation_kwh=cand.usable_generation_kwh,
        exported_kwh=cand.exported_kwh,
        current_monthly_bill_pkr=round(sum(s.bills_before) / 12, 2),
        estimated_bill_after_solar_pkr=cand.estimated_bill_after_solar_pkr,
        monthly_savings_pkr=cand.monthly_savings_pkr,
        annual_savings_pkr=cand.annual_savings_pkr,
        system_cost_pkr=cand.system_cost_pkr,
        cost_breakdown=best.costs,
        payback_years=cand.payback_years,
        roi_percent=cand.roi_percent,
        npv_pkr=cand.npv_pkr,
        irr_percent=cand.irr_percent,
        lifetime_savings_pkr=cand.lifetime_savings_pkr,
        self_sufficiency=cand.self_sufficiency,
        grid_dependency=round(sum(m.imported_kwh for m in best.monthly) / annual_load, 3),
        co2_avoided_kg_month=cand.co2_avoided_kg_month,
        co2_avoided_kg_year=round(cand.co2_avoided_kg_month * 12, 2),
        backup_hours=round(best.battery * c["battery_usable_fraction"] / (annual_load / 365 / 24), 1),
        reasons=_reasons(best, evaluations, s),
        candidates=[e.candidate for e in evaluations],
        monthly_detail=best.monthly,
        cash_flow=cash_flow,
        battery_options=battery_options,
        loan=_loan(best, payload),
        assumptions={
            "export_rate_pkr_per_kwh": s.export_rate,
            "tariff_escalation_percent": round(s.escalation * 100, 2),
            "discount_rate_percent": round(s.discount * 100, 2),
            "analysis_years": s.years,
            "degradation_percent_per_year": payload.degradation_percent_per_year,
            "co2_factor_kg_per_kwh": s.co2,
            "panel_watts": PANEL_WATTS,
            "solar_method": s.gen_meta["method"],
            "solar_model_version": s.gen_meta["version"],
            "costs_source": c["source"],
        },
        notes=notes,
    )
