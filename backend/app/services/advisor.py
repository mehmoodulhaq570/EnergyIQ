from app.core.config import get_settings
from app.schemas.advisor import AdvisorChatRequest, AdvisorChatResponse


def answer_energy_question(payload: AdvisorChatRequest) -> AdvisorChatResponse:
    settings = get_settings()
    provider = settings.ai_provider.lower()

    if provider == "gemini" and settings.gemini_api_key:
        return _provider_placeholder(payload, "gemini")
    if provider == "qwen" and settings.qwen_api_key:
        return _provider_placeholder(payload, "qwen")

    return AdvisorChatResponse(
        provider="fallback",
        answer=_fallback_answer(payload),
        grounded_fields=_grounded_fields(),
        notes=[
            "Fallback advisor is active because no configured Gemini/Qwen key is available.",
            "The response is generated from EnergyIQ calculation outputs, not from independent LLM calculations.",
        ],
    )


def _provider_placeholder(payload: AdvisorChatRequest, provider: str) -> AdvisorChatResponse:
    return AdvisorChatResponse(
        provider=provider,
        answer=_fallback_answer(payload),
        grounded_fields=_grounded_fields(),
        notes=[
            f"{provider.title()} provider is configured, but the MVP keeps a deterministic fallback until the provider SDK/client is added.",
            "Structured EnergyIQ context is ready for LLM grounding.",
        ],
    )


def _fallback_answer(payload: AdvisorChatRequest) -> str:
    context = payload.context
    question = payload.question.lower()

    if "battery" in question:
        return (
            f"For this {context.location_city} profile, the recommended solar size is "
            f"{context.recommended_solar_kw} kW and expected generation is "
            f"{context.expected_solar_generation_kwh:.0f} kWh/month. A battery may help "
            "with backup during outages, but it will usually increase payback time. For the MVP, "
            "EnergyIQ recommends sizing solar first, then evaluating battery value separately."
        )

    if "why" in question or "solar" in question or "kw" in question:
        return (
            f"EnergyIQ recommends {context.recommended_solar_kw} kW because your estimated "
            f"monthly demand is {context.monthly_consumption_kwh:.0f} kWh and this system can "
            f"generate about {context.expected_solar_generation_kwh:.0f} kWh/month in "
            f"{context.location_city}. That reduces the estimated bill from "
            f"Rs. {context.estimated_bill_pkr:,.0f} to Rs. {context.bill_after_solar_pkr:,.0f}, "
            f"saving around Rs. {context.monthly_savings_pkr:,.0f}/month."
        )

    if "reduce" in question or "save" in question or "bill" in question:
        return (
            f"Your estimated bill is Rs. {context.estimated_bill_pkr:,.0f}/month for "
            f"{context.monthly_consumption_kwh:.0f} kWh. The biggest near-term savings usually "
            "come from reducing AC hours, improving cooling efficiency, and shifting flexible "
            "loads to daytime if solar is installed. With the recommended system, EnergyIQ "
            f"estimates Rs. {context.monthly_savings_pkr:,.0f}/month in savings."
        )

    return (
        f"For {context.location_city}, EnergyIQ estimates {context.monthly_consumption_kwh:.0f} "
        f"kWh/month, an electricity bill of Rs. {context.estimated_bill_pkr:,.0f}, and a "
        f"{context.recommended_solar_kw} kW solar recommendation. Expected monthly savings are "
        f"Rs. {context.monthly_savings_pkr:,.0f}, with payback around "
        f"{context.payback_years or 0:.1f} years and CO2 reduction of "
        f"{context.co2_avoided_kg_year:.0f} kg/year."
    )


def _grounded_fields() -> list[str]:
    return [
        "location_city",
        "monthly_consumption_kwh",
        "estimated_bill_pkr",
        "recommended_solar_kw",
        "expected_solar_generation_kwh",
        "monthly_savings_pkr",
        "payback_years",
        "co2_avoided_kg_year",
    ]
