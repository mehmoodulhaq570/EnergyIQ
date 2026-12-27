"""EnergyIQ advisor: an LLM explains engine results and never invents numbers."""

from __future__ import annotations

import json
import re
from collections.abc import Iterator
from typing import Any

from app.core.logging import get_logger
from app.schemas.advisor import AdvisorChatRequest, AdvisorChatResponse, AdvisorContext
from app.services.advisor_tools import TOOL_SPECS, run_tool
from app.services.grounding import collect_numbers, ungrounded_numbers
from app.services.llm import Message, Provider, get_provider

logger = get_logger("advisor")

GROUNDED_FIELDS = [
    "location_city",
    "monthly_consumption_kwh",
    "estimated_bill_pkr",
    "recommended_solar_kw",
    "expected_solar_generation_kwh",
    "bill_after_solar_pkr",
    "monthly_savings_pkr",
    "payback_years",
    "co2_avoided_kg_year",
]
_URDU = re.compile(r"[\u0600-\u06FF]")
_WHAT_IF = re.compile(
    r"what if|agar|if i|instead|battery|bater|\bkw\b|\d+\s*kw|kilowatt|units?|net meter|بیٹری|اگر|کلو", re.I
)


def active_provider_name() -> str:
    provider = get_provider()
    return provider.name if provider else "fallback"


def wants_urdu(request: AdvisorChatRequest) -> bool:
    if request.language != "auto":
        return request.language == "ur"
    return bool(_URDU.search(request.question))


def _public_context(context: AdvisorContext) -> dict[str, Any]:
    data = context.model_dump(exclude={"engine_inputs"}, exclude_none=True)
    return data


def system_prompt(context: AdvisorContext, urdu: bool, strict: bool = False) -> str:
    language = (
        "Answer in Urdu (Urdu script), keeping numbers in Western digits and units like kW, kWh and Rs."
        if urdu
        else "Answer in clear, simple English."
    )
    rules = (
        "You are the EnergyIQ energy advisor for households and small businesses in Pakistan.\n"
        "The JSON below holds EnergyIQ's calculated results for this user. Rules:\n"
        "1. Use ONLY numbers that appear in the JSON or in tool results. Never calculate, estimate or invent "
        "new bills, savings, sizes, costs or payback figures yourself.\n"
        "2. For any what-if (another system size, a battery, a different usage), call a tool and quote its result.\n"
        "3. If a number you need is not available, say you don't have that number.\n"
        "4. Be practical: explain tariff slabs, protected status, net metering, load-shedding and cooling use "
        "in Pakistani terms. Keep answers under 180 words; use short paragraphs or bullets.\n"
        "5. Money is in Pakistani rupees (Rs.). Prices are planning estimates; suggest getting installer quotes.\n"
        f"{language}\n"
    )
    if strict:
        rules += (
            "IMPORTANT: your previous answer contained numbers that were not in the data. Rewrite it using only "
            "numbers copied exactly from the JSON or tool results.\n"
        )
    return rules + "\nEnergyIQ results:\n" + json.dumps(_public_context(context), ensure_ascii=False, default=str)


def _messages(request: AdvisorChatRequest) -> list[Message]:
    turns = [Message(role=t.role, content=t.content) for t in request.history[-10:]]
    return turns + [Message(role="user", content=request.question)]


def allowed_numbers(request: AdvisorChatRequest, tool_results: list[dict]) -> set[float]:
    return collect_numbers(
        _public_context(request.context),
        tool_results,
        request.question,
        [t.content for t in request.history],
    )


# ---------------------------------------------------------------- fallback


def _rs(value: float | None) -> str:
    return f"Rs. {value:,.0f}" if value is not None else "n/a"


def fallback_answer(request: AdvisorChatRequest) -> str:
    c = request.context
    q = request.question.lower()
    urdu = wants_urdu(request)
    payback = f"{c.payback_years:.1f}" if c.payback_years is not None else "n/a"

    if "battery" in q or "بیٹری" in q or "backup" in q:
        options = [b for b in c.battery_options if b.battery_kwh > 0]
        if urdu:
            text = (
                f"{c.location_city} کے لیے تجویز کردہ سولر سسٹم {c.recommended_solar_kw} kW ہے۔ "
                "بیٹری لوڈشیڈنگ میں بیک اپ دیتی ہے لیکن لاگت اور ادائیگی کا وقت بڑھاتی ہے۔"
            )
            for b in options:
                text += f"\n- {b.battery_kwh:g} kWh: {_rs(b.system_cost_pkr)}، تقریباً {b.backup_hours:g} گھنٹے بیک اپ"
            return text
        text = (
            f"The recommended system for {c.location_city} is {c.recommended_solar_kw} kW. A battery gives backup during "
            "load-shedding, but it raises the cost and usually the payback time."
        )
        for b in options:
            pb = f"{b.payback_years:.1f} years" if b.payback_years is not None else "no payback"
            text += f"\n- {b.battery_kwh:g} kWh battery: total {_rs(b.system_cost_pkr)}, payback {pb}, about {b.backup_hours:g} hours of backup"
        return text

    if any(w in q for w in ("why", "size", "kw", "solar", "کیوں", "سولر")):
        if urdu:
            return (
                f"EnergyIQ نے {c.recommended_solar_kw} kW تجویز کیا ہے کیونکہ آپ کا اوسط ماہانہ استعمال "
                f"{c.monthly_consumption_kwh:,.0f} kWh ہے اور یہ سسٹم {c.location_city} میں ہر ماہ تقریباً "
                f"{c.expected_solar_generation_kwh:,.0f} kWh بجلی بنائے گا۔ اس سے بل {_rs(c.estimated_bill_pkr)} سے "
                f"{_rs(c.bill_after_solar_pkr)} ہو جائے گا، یعنی ہر ماہ تقریباً {_rs(c.monthly_savings_pkr)} کی بچت۔"
            )
        text = (
            f"EnergyIQ recommends {c.recommended_solar_kw} kW because you use about {c.monthly_consumption_kwh:,.0f} kWh "
            f"in an average month and this system makes about {c.expected_solar_generation_kwh:,.0f} kWh/month in "
            f"{c.location_city}. That takes the average bill from {_rs(c.estimated_bill_pkr)} to "
            f"{_rs(c.bill_after_solar_pkr)}, saving about {_rs(c.monthly_savings_pkr)} a month, with payback in "
            f"about {payback} years."
        )
        if c.reasons:
            text += "\n" + "\n".join(f"- {r}" for r in c.reasons[:3])
        return text

    if any(w in q for w in ("reduce", "save", "bill", "cut", "lower", "بل", "بچت", "کم")):
        top = c.top_appliances[:3]
        if urdu:
            text = f"آپ کا اوسط ماہانہ بل {_rs(c.estimated_bill_pkr)} ہے ({c.monthly_consumption_kwh:,.0f} kWh)۔"
            if top:
                text += (
                    " سب سے زیادہ بجلی یہ استعمال کرتے ہیں: "
                    + "، ".join(f"{a.name} ({a.share_percent:g}%)" for a in top)
                    + "۔"
                )
            text += " اے سی کا درجہ حرارت 26 پر رکھیں، انورٹر آلات استعمال کریں، اور سولر لگنے کے بعد بھاری کام دن میں کریں۔"
            return text
        text = f"Your average bill is {_rs(c.estimated_bill_pkr)} for {c.monthly_consumption_kwh:,.0f} kWh a month."
        if top:
            text += " Your biggest users are " + ", ".join(f"{a.name} ({a.share_percent:g}%)" for a in top) + "."
        text += (
            " The quickest wins are usually: set ACs to 26°C, switch to inverter ACs and DC fans, keep units under a "
            "slab limit where you are close to one, and once solar is installed, run pumps, irons and washing "
            f"machines during the day. With the recommended system EnergyIQ estimates {_rs(c.monthly_savings_pkr)} "
            "a month in savings."
        )
        return text

    if urdu:
        return (
            f"{c.location_city} کے لیے EnergyIQ کا اندازہ: ہر ماہ {c.monthly_consumption_kwh:,.0f} kWh، اوسط بل "
            f"{_rs(c.estimated_bill_pkr)}، اور {c.recommended_solar_kw} kW سولر۔ ماہانہ بچت {_rs(c.monthly_savings_pkr)} "
            f"اور ادائیگی کا وقت تقریباً {payback} سال۔"
        )
    return (
        f"For {c.location_city}, EnergyIQ estimates {c.monthly_consumption_kwh:,.0f} kWh a month, an average bill of "
        f"{_rs(c.estimated_bill_pkr)}, and recommends {c.recommended_solar_kw} kW of solar. Expected savings are "
        f"{_rs(c.monthly_savings_pkr)} a month, with payback in about {payback} years and "
        f"{c.co2_avoided_kg_year:,.0f} kg of CO2 avoided each year."
    )


def _fallback_response(request: AdvisorChatRequest, note: str) -> AdvisorChatResponse:
    return AdvisorChatResponse(
        provider="fallback",
        answer=fallback_answer(request),
        grounded=True,
        grounded_fields=GROUNDED_FIELDS,
        notes=[note, "This answer is built from EnergyIQ's calculated results."],
    )


# ---------------------------------------------------------------- chat


def _runner(context: AdvisorContext):
    return lambda name, args: run_tool(name, args, context)


def _needs_tools(request: AdvisorChatRequest) -> bool:
    return bool(_WHAT_IF.search(request.question))


def answer_energy_question(request: AdvisorChatRequest, provider: Provider | None = None) -> AdvisorChatResponse:
    provider = provider or get_provider()
    if provider is None:
        return _fallback_response(request, "No Gemini or Qwen key is configured, so the built-in advisor answered.")

    urdu = wants_urdu(request)
    tools = TOOL_SPECS if _needs_tools(request) else None
    try:
        for attempt in range(2):
            completion = provider.complete(
                system_prompt(request.context, urdu, strict=attempt > 0),
                _messages(request),
                tools,
                _runner(request.context),
            )
            bad = ungrounded_numbers(completion.text, allowed_numbers(request, completion.tool_results))
            if completion.text.strip() and not bad:
                return AdvisorChatResponse(
                    provider=provider.name,
                    answer=completion.text.strip(),
                    grounded=True,
                    grounded_fields=GROUNDED_FIELDS,
                    tools_used=completion.tools_used,
                    notes=["Numbers in this answer were checked against EnergyIQ results."],
                )
            logger.warning("Ungrounded numbers from %s (attempt %d): %s", provider.name, attempt + 1, bad[:5])
    except Exception:
        logger.exception("Advisor provider %s failed", provider.name)
        return _fallback_response(
            request, f"{provider.name.title()} could not be reached, so the built-in advisor answered."
        )

    return _fallback_response(request, "The AI answer used numbers EnergyIQ could not confirm, so it was replaced.")


def stream_energy_answer(request: AdvisorChatRequest, provider: Provider | None = None) -> Iterator[dict[str, Any]]:
    """Yields events: meta, token (many), done. 'done' carries the checked final answer."""
    provider = provider or get_provider()
    if provider is None:
        response = _fallback_response(request, "No Gemini or Qwen key is configured, so the built-in advisor answered.")
        yield {"event": "meta", "provider": "fallback"}
        for chunk in re.findall(r"\S+\s*", response.answer):
            yield {"event": "token", "text": chunk}
        yield {"event": "done", **response.model_dump()}
        return

    urdu = wants_urdu(request)
    system = system_prompt(request.context, urdu)
    messages = _messages(request)
    yield {"event": "meta", "provider": provider.name}

    tools_used: list[str] = []
    tool_results: list[dict] = []
    text = ""
    try:
        extra = None
        if _needs_tools(request):
            extra, first = provider.tool_round(system, messages, TOOL_SPECS, _runner(request.context))
            tools_used, tool_results = first.tools_used, first.tool_results
            if first.text:
                text = first.text
                yield {"event": "token", "text": text}
                extra = None
        if not text:
            for chunk in provider.stream(system, messages, extra):
                text += chunk
                yield {"event": "token", "text": chunk}
    except Exception:
        logger.exception("Advisor stream from %s failed", provider.name)
        response = _fallback_response(
            request, f"{provider.name.title()} could not be reached, so the built-in advisor answered."
        )
        yield {"event": "done", **response.model_dump(), "replace": True}
        return

    bad = ungrounded_numbers(text, allowed_numbers(request, tool_results))
    if bad or not text.strip():
        logger.warning("Ungrounded streamed answer from %s: %s", provider.name, bad[:5])
        response = _fallback_response(
            request, "The AI answer used numbers EnergyIQ could not confirm, so it was replaced."
        )
        yield {"event": "done", **response.model_dump(), "replace": True}
        return

    yield {
        "event": "done",
        "replace": False,
        **AdvisorChatResponse(
            provider=provider.name,
            answer=text.strip(),
            grounded=True,
            grounded_fields=GROUNDED_FIELDS,
            tools_used=tools_used,
            notes=["Numbers in this answer were checked against EnergyIQ results."],
        ).model_dump(),
    }
