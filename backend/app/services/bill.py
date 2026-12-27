"""Pakistan electricity bill engine.

Base tariff (energy + fixed charge) comes from the NEPRA uniform tariff files.
Adjustments, duty, GST and fees come from bill_charges.json and discos.json and
are marked as assumed until they are checked against the latest notifications.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any

from app.schemas.bill import (
    BillEstimateRequest,
    BillEstimateResponse,
    BillFromAmountRequest,
    BillFromAmountResponse,
    BillOptions,
    SlabWarning,
    TariffLineItem,
)
from app.services.catalog import get_disco, resolve_location
from app.services.data_store import bill_charges, commercial_tariff, residential_tariff

PROTECTED_LIMIT_UNITS = 200
LIFELINE_LIMIT_UNITS = 100
DEFAULT_DISCO = "IESCO"


@dataclass(frozen=True)
class BillResult:
    units: int
    category: str
    slab: dict[str, Any]
    line_items: list[TariffLineItem]

    @property
    def total(self) -> float:
        return round(sum(item.amount_pkr for item in self.line_items), 2)

    def amount(self, key: str) -> float:
        return sum(item.amount_pkr for item in self.line_items if item.key == key)


def normalize_customer_type(customer_type: str) -> str:
    return "commercial" if customer_type in {"commercial", "small_business"} else "residential"


def resolve_disco_code(options: BillOptions) -> str:
    if options.disco:
        return get_disco(options.disco.upper()).code
    if options.location_city:
        try:
            return resolve_location(options.location_city).disco
        except Exception:
            return DEFAULT_DISCO
    return DEFAULT_DISCO


def _tariff(customer_type: str) -> dict[str, Any]:
    return commercial_tariff() if customer_type == "commercial" else residential_tariff()


def _in_range(units: int, slab: dict[str, Any]) -> bool:
    max_units = slab["max_units"]
    return units >= slab["min_units"] and (max_units is None or units <= max_units)


def _category(options: BillOptions, customer_type: str, units: int) -> str:
    if customer_type == "commercial":
        return "commercial"
    if options.is_lifeline and units <= LIFELINE_LIMIT_UNITS:
        return "protected_lifeline"
    protected = units <= PROTECTED_LIMIT_UNITS if options.is_protected is None else options.is_protected
    # Protected rates only exist up to 200 units.
    if protected and units <= PROTECTED_LIMIT_UNITS:
        return "protected"
    return "unprotected"


def _select_slab(tariff: dict[str, Any], category: str, units: int) -> dict[str, Any]:
    for slab in tariff["slabs"]:
        if slab["category"] == category and _in_range(units, slab):
            return slab
    raise ValueError(f"No {category} tariff slab matched {units} units")


def compute_bill(monthly_kwh: float, options: BillOptions, disco_code: str | None = None) -> BillResult:
    """Pure bill calculation used by every other engine."""
    customer_type = normalize_customer_type(options.customer_type)
    disco = get_disco(disco_code or resolve_disco_code(options))
    tariff = _tariff(customer_type)
    charges = bill_charges()["items"]

    units = max(math.ceil(round(monthly_kwh, 4)), 0)
    category = _category(options, customer_type, units)
    slab = _select_slab(tariff, category, units)
    kwh = round(monthly_kwh, 2)

    energy = round(kwh * slab["rate_pkr_per_kwh"], 2)
    fixed = round(float(slab["fixed_charge_pkr"]), 2)
    items = [
        TariffLineItem(key="energy", label="Energy charge", amount_pkr=energy, status="official"),
        TariffLineItem(key="fixed", label="Fixed charge", amount_pkr=fixed, status="official"),
    ]

    if options.include_taxes:
        fpa = round(kwh * disco.fpa_pkr_per_kwh, 2)
        qta = round(kwh * charges["qta_pkr_per_kwh"]["value"], 2)
        duty = round(energy * charges["electricity_duty_percent"]["value"] / 100, 2)
        gst = round((energy + fixed + fpa + qta) * charges["gst_percent"]["value"] / 100, 2)
        tv_fee = float(charges["tv_fee_pkr"]["value"])
        meter_rent = float(charges["meter_rent_pkr"][f"{options.connection_phase}_phase"])

        if fpa:
            items.append(TariffLineItem(key="fpa", label=charges["fpa"]["label"], amount_pkr=fpa, status="assumed"))
        if qta:
            items.append(
                TariffLineItem(key="qta", label=charges["qta_pkr_per_kwh"]["label"], amount_pkr=qta, status="assumed")
            )
        items += [
            TariffLineItem(
                key="duty", label=charges["electricity_duty_percent"]["label"], amount_pkr=duty, status="assumed"
            ),
            TariffLineItem(key="gst", label=charges["gst_percent"]["label"], amount_pkr=gst, status="assumed"),
            TariffLineItem(key="tv_fee", label=charges["tv_fee_pkr"]["label"], amount_pkr=tv_fee, status="assumed"),
            TariffLineItem(
                key="meter_rent", label=charges["meter_rent_pkr"]["label"], amount_pkr=meter_rent, status="assumed"
            ),
        ]

        wht = charges["withholding_tax"]
        running_total = sum(item.amount_pkr for item in items)
        if not options.is_tax_filer and running_total > wht["threshold_pkr"]:
            items.append(
                TariffLineItem(
                    key="income_tax",
                    label=wht["label"],
                    amount_pkr=round(running_total * wht["non_filer_percent"] / 100, 2),
                    status="assumed",
                )
            )

    return BillResult(units=units, category=category, slab=slab, line_items=items)


def bill_total(monthly_kwh: float, options: BillOptions, disco_code: str | None = None) -> float:
    if monthly_kwh <= 0:
        # A connected meter still pays fixed charges and fees.
        monthly_kwh = 0.0
    return compute_bill(monthly_kwh, options, disco_code).total


def _slab_warning(result: BillResult, kwh: float, options: BillOptions, disco_code: str) -> SlabWarning | None:
    max_units = result.slab["max_units"]
    if max_units is None:
        return None
    units_to_next = max_units + 1 - result.units
    if units_to_next > 50:
        return None
    nxt = compute_bill(max_units + 1, options, disco_code)
    current = result.total
    return SlabWarning(
        units_to_next_slab=units_to_next,
        next_slab_label=nxt.slab["label"],
        extra_cost_pkr=round(nxt.total - current, 2),
    )


def estimate_bill(payload: BillEstimateRequest) -> BillEstimateResponse:
    customer_type = normalize_customer_type(payload.customer_type)
    disco_code = resolve_disco_code(payload)
    disco = get_disco(disco_code)
    tariff = _tariff(customer_type)
    result = compute_bill(payload.monthly_kwh, payload, disco_code)

    energy = result.amount("energy")
    fixed = result.amount("fixed")
    total = result.total
    notes = list(tariff["notes"])
    if result.category == "protected" and payload.is_protected is None:
        notes.append("Treated as protected because usage is 200 units or less. Set is_protected to override.")
    if payload.include_taxes:
        notes.append(bill_charges()["source"])

    return BillEstimateResponse(
        customer_type=customer_type,  # type: ignore[arg-type]
        disco=disco.code,
        disco_name=disco.name,
        monthly_kwh=round(payload.monthly_kwh, 2),
        billable_units=result.units,
        category=result.category,
        slab_label=result.slab["label"],
        rate_pkr_per_kwh=result.slab["rate_pkr_per_kwh"],
        energy_charge_pkr=energy,
        fixed_charge_pkr=fixed,
        subtotal_pkr=round(energy + fixed, 2),
        other_charges_pkr=round(total - energy - fixed, 2),
        estimated_bill_pkr=total,
        effective_rate_pkr_per_kwh=round(total / payload.monthly_kwh, 2),
        forecast_plus_10_percent_pkr=bill_total(payload.monthly_kwh * 1.1, payload, disco_code),
        line_items=result.line_items,
        slab_warning=_slab_warning(result, payload.monthly_kwh, payload, disco_code),
        tariff_source=tariff["source"],
        tariff_source_url=tariff["source_url"],
        notes=notes,
    )


def kwh_from_bill(bill_pkr: float, options: BillOptions, disco_code: str | None = None) -> tuple[float, bool]:
    """Invert the full bill (all line items) with a binary search over kWh.

    The bill grows with usage but jumps at slab edges, so some amounts have no exact
    match. Returns (kWh, exact_match); without an exact match, the highest usage whose
    bill is still at or below the amount is returned.
    """
    code = disco_code or resolve_disco_code(options)
    lo, hi = 0.01, 100000.0
    if bill_total(lo, options, code) >= bill_pkr:
        return lo, False
    if bill_total(hi, options, code) < bill_pkr:
        return hi, False
    for _ in range(80):
        mid = (lo + hi) / 2
        if bill_total(mid, options, code) <= bill_pkr:
            lo = mid
        else:
            hi = mid
    kwh = round(lo, 2)
    exact = abs(bill_total(kwh, options, code) - bill_pkr) <= max(1.0, bill_pkr * 0.002)
    return kwh, exact


def estimate_kwh_from_bill(payload: BillFromAmountRequest) -> BillFromAmountResponse:
    code = resolve_disco_code(payload)
    kwh, exact = kwh_from_bill(payload.bill_pkr, payload, code)
    at_estimate = bill_total(kwh, payload, code)
    return BillFromAmountResponse(
        bill_pkr=round(payload.bill_pkr, 2),
        estimated_kwh=kwh,
        effective_rate_pkr_per_kwh=round(payload.bill_pkr / kwh, 2) if kwh > 0 else 0.0,
        exact_match=exact,
        bill_at_estimate_pkr=at_estimate,
    )
