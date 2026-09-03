import json
import math
from typing import Any

from app.core.paths import DATA_DIR
from app.schemas.bill import BillEstimateRequest, BillEstimateResponse, TariffLineItem


def estimate_bill(payload: BillEstimateRequest) -> BillEstimateResponse:
    customer_type = _normalize_customer_type(payload.customer_type)
    tariff = _load_tariff(customer_type)
    slab = _select_slab(tariff, payload.monthly_kwh, payload.is_protected)

    energy_charge = round(payload.monthly_kwh * slab["rate_pkr_per_kwh"], 2)
    fixed_charge = float(slab["fixed_charge_pkr"])
    subtotal = round(energy_charge + fixed_charge, 2)
    placeholders = _placeholder_items(subtotal) if payload.include_placeholders else []
    estimated_bill = round(subtotal + sum(item.amount_pkr for item in placeholders), 2)

    forecast_payload = BillEstimateRequest(
        monthly_kwh=round(payload.monthly_kwh * 1.1, 2),
        customer_type=customer_type,
        is_protected=payload.is_protected,
        include_placeholders=payload.include_placeholders,
    )

    return BillEstimateResponse(
        customer_type=customer_type,
        monthly_kwh=round(payload.monthly_kwh, 2),
        tariff_source=tariff["source"],
        tariff_source_url=tariff["source_url"],
        slab_label=slab["label"],
        rate_pkr_per_kwh=slab["rate_pkr_per_kwh"],
        fixed_charge_pkr=fixed_charge,
        energy_charge_pkr=energy_charge,
        subtotal_pkr=subtotal,
        estimated_bill_pkr=estimated_bill,
        forecast_plus_10_percent_pkr=_estimate_without_forecast(forecast_payload),
        line_items=[
            TariffLineItem(label="Energy charge", amount_pkr=energy_charge),
            TariffLineItem(label="Fixed charge", amount_pkr=fixed_charge),
            *placeholders,
        ],
        notes=tariff["notes"],
    )


def _estimate_without_forecast(payload: BillEstimateRequest) -> float:
    tariff = _load_tariff(_normalize_customer_type(payload.customer_type))
    slab = _select_slab(tariff, payload.monthly_kwh, payload.is_protected)
    subtotal = round(
        payload.monthly_kwh * slab["rate_pkr_per_kwh"] + float(slab["fixed_charge_pkr"]),
        2,
    )
    placeholders = _placeholder_items(subtotal) if payload.include_placeholders else []
    return round(subtotal + sum(item.amount_pkr for item in placeholders), 2)


def _load_tariff(customer_type: str) -> dict[str, Any]:
    filename = "commercial.json" if customer_type == "commercial" else "residential.json"
    path = DATA_DIR / "tariffs" / filename
    return json.loads(path.read_text(encoding="utf-8"))


def _select_slab(
    tariff: dict[str, Any],
    monthly_kwh: float,
    is_protected: bool | None,
) -> dict[str, Any]:
    slabs = tariff["slabs"]
    billable_units = math.ceil(monthly_kwh)
    if tariff["customer_type"] == "residential":
        protected = billable_units <= 200 if is_protected is None else is_protected
        category = "protected" if protected else "unprotected"
        candidate_slabs = [
            slab
            for slab in slabs
            if slab["category"] == category and _in_range(billable_units, slab)
        ]
    else:
        candidate_slabs = [slab for slab in slabs if _in_range(billable_units, slab)]

    if not candidate_slabs:
        raise ValueError("No tariff slab matched the supplied consumption")

    return candidate_slabs[0]


def _in_range(monthly_kwh: float, slab: dict[str, Any]) -> bool:
    max_units = slab["max_units"]
    return monthly_kwh >= slab["min_units"] and (
        max_units is None or monthly_kwh <= max_units
    )


def _normalize_customer_type(customer_type: str) -> str:
    if customer_type in {"commercial", "small_business"}:
        return "commercial"
    return "residential"


def _placeholder_items(subtotal: float) -> list[TariffLineItem]:
    gst = round(subtotal * 0.17, 2)
    return [
        TariffLineItem(label="GST placeholder 17%", amount_pkr=gst),
    ]


def reverse_calculate_kwh_from_bill(
    bill_pkr: float,
    customer_type: str = "residential",
    is_protected: bool | None = None,
) -> tuple[float, float]:
    """Estimate monthly kWh from a bill amount using tariff slabs.

    Returns (estimated_kwh, effective_rate_pkr_per_kwh).
    Strips the placeholder GST (17 %) before reversing, then iterates
    through applicable slabs to find the one whose range matches.
    """
    customer_type = _normalize_customer_type(customer_type)
    tariff = _load_tariff(customer_type)

    # Strip the placeholder GST to get the pre-tax subtotal
    GST_FACTOR = 1.17
    subtotal = bill_pkr / GST_FACTOR

    slabs = tariff["slabs"]
    if tariff["customer_type"] == "residential":
        # Try unprotected first (most bill-paying users), then protected
        categories = ["unprotected", "protected"] if is_protected is None else (
            ["protected"] if is_protected else ["unprotected"]
        )
    else:
        categories = ["commercial"]

    best_match: tuple[float, float] | None = None

    for category in categories:
        candidate_slabs = [s for s in slabs if s["category"] == category]
        for slab in candidate_slabs:
            rate = slab["rate_pkr_per_kwh"]
            fixed = float(slab["fixed_charge_pkr"])
            if rate <= 0:
                continue
            energy_portion = subtotal - fixed
            if energy_portion < 0:
                continue
            estimated_kwh = energy_portion / rate
            billable = math.ceil(estimated_kwh)
            eff_rate = bill_pkr / estimated_kwh if estimated_kwh > 0 else rate
            if _in_range(billable, slab):
                return round(estimated_kwh, 2), round(eff_rate, 2)
            # Keep as fallback if no slab matches perfectly
            if best_match is None:
                best_match = (round(estimated_kwh, 2), round(eff_rate, 2))

    if best_match is not None:
        return best_match

    # Ultimate fallback: use the highest unprotected slab rate
    fallback_rate = max(
        (s["rate_pkr_per_kwh"] for s in slabs), default=55.0
    )
    estimated_kwh = round(bill_pkr / fallback_rate, 2)
    return estimated_kwh, round(fallback_rate, 2)
