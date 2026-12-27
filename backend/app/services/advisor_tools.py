"""Engine calls the advisor may make for what-if questions."""

from __future__ import annotations

from typing import Any

from app.schemas.advisor import AdvisorContext
from app.schemas.bill import BillOptions
from app.schemas.recommendation import SolarRecommendationRequest
from app.services.bill import compute_bill
from app.services.recommendation import recommend_solar_system

TOOL_SPECS = [
    {
        "name": "simulate_solar_system",
        "description": (
            "Re-run the EnergyIQ solar engine for this user with a different system size and/or battery. "
            "Use for any what-if about system size, battery, or net metering."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "system_kw": {"type": "number", "description": "Solar size in kW, 0.5 to 50"},
                "battery_kwh": {"type": "number", "description": "Battery size in kWh, 0 for none"},
                "metering_mode": {"type": "string", "enum": ["net_billing", "net_metering", "none"]},
            },
            "required": ["system_kw"],
        },
    },
    {
        "name": "estimate_bill",
        "description": "Calculate this user's monthly electricity bill for a given number of units (kWh).",
        "parameters": {
            "type": "object",
            "properties": {"monthly_kwh": {"type": "number", "description": "Units used in a month"}},
            "required": ["monthly_kwh"],
        },
    },
]


def run_tool(name: str, args: dict[str, Any], context: AdvisorContext) -> dict[str, Any]:
    inputs = context.engine_inputs or {}
    try:
        if name == "simulate_solar_system":
            kw = float(min(max(float(args.get("system_kw", context.recommended_solar_kw)), 0.5), 50))
            battery = float(min(max(float(args.get("battery_kwh", 0) or 0), 0), 200))
            request = SolarRecommendationRequest.model_validate(
                {
                    **(
                        inputs
                        or {
                            "location_city": context.location_city,
                            "monthly_consumption_kwh": context.monthly_consumption_kwh,
                            "property_type": context.property_type,
                        }
                    ),
                    "min_system_kw": kw,
                    "max_system_kw": kw,
                    "battery_kwh": battery,
                    "metering_mode": args.get("metering_mode") or inputs.get("metering_mode", "net_billing"),
                    "financing": None,
                }
            )
            r = recommend_solar_system(request)
            return {
                "system_kw": r.recommended_system_kw,
                "battery_kwh": r.battery_kwh,
                "system_cost_pkr": r.system_cost_pkr,
                "monthly_generation_kwh": r.expected_generation_kwh,
                "bill_after_solar_pkr": r.estimated_bill_after_solar_pkr,
                "monthly_savings_pkr": r.monthly_savings_pkr,
                "annual_savings_pkr": r.annual_savings_pkr,
                "payback_years": r.payback_years,
                "npv_pkr": r.npv_pkr,
                "self_sufficiency_percent": round(r.self_sufficiency * 100, 1),
                "backup_hours": r.backup_hours,
                "metering_mode": r.metering_mode,
            }
        if name == "estimate_bill":
            kwh = float(min(max(float(args["monthly_kwh"]), 0), 100000))
            options = BillOptions(
                customer_type=inputs.get("customer_type") or "residential",
                disco=inputs.get("disco") or context.disco,
                is_protected=inputs.get("is_protected"),
                connection_phase=inputs.get("connection_phase", "single"),
                is_tax_filer=inputs.get("is_tax_filer", True),
            )
            result = compute_bill(kwh, options)
            return {
                "monthly_kwh": kwh,
                "bill_pkr": result.total,
                "slab": result.slab["label"],
                "rate_pkr_per_kwh": result.slab["rate_pkr_per_kwh"],
            }
    except Exception as exc:  # report the problem to the model instead of failing the chat
        return {"error": f"Could not run {name}: {exc.__class__.__name__}"}
    return {"error": f"Unknown tool {name}"}
