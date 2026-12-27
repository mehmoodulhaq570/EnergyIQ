import json
import re

import httpx
import pytest
from app.schemas.advisor import AdvisorChatRequest
from app.services import advisor, llm
from app.services.advisor import answer_energy_question, stream_energy_answer
from app.services.grounding import collect_numbers, extract_numbers, ungrounded_numbers
from app.services.llm import Completion

CONTEXT = {
    "location_city": "Lahore",
    "property_type": "house",
    "input_mode": "appliances",
    "monthly_consumption_kwh": 877.86,
    "estimated_bill_pkr": 49240,
    "recommended_solar_kw": 7,
    "expected_solar_generation_kwh": 835.38,
    "bill_after_solar_pkr": 8200,
    "monthly_savings_pkr": 41040,
    "annual_savings_pkr": 492480,
    "payback_years": 2.7,
    "roi_percent": 37.0,
    "co2_avoided_kg_year": 4210,
    "self_sufficiency": 0.42,
    "battery_options": [{"battery_kwh": 5, "system_cost_pkr": 1100000, "payback_years": 3.1, "backup_hours": 3.7}],
    "engine_inputs": {"location_city": "Lahore", "monthly_consumption_kwh": 877.86, "property_type": "house"},
}


def request(question, **extra):
    return AdvisorChatRequest(question=question, context=CONTEXT, **extra)


class FakeProvider:
    name = "fake"

    def __init__(self, answers, tool_call=None):
        self.answers = list(answers)
        self.tool_call = tool_call
        self.calls = 0

    def complete(self, system, messages, tools, run_tool):
        self.calls += 1
        if tools and self.tool_call:
            result = run_tool(*self.tool_call)
            return Completion(
                text=self.answers.pop(0).format(**result), tools_used=[self.tool_call[0]], tool_results=[result]
            )
        return Completion(text=self.answers.pop(0))

    def tool_round(self, system, messages, tools, run_tool):
        if self.tool_call:
            result = run_tool(*self.tool_call)
            self.tool_result = result
            return None, Completion(text="", tools_used=[self.tool_call[0]], tool_results=[result])
        return None, Completion(text="")

    def stream(self, system, messages, extra=None):
        text = self.answers.pop(0)
        if self.tool_call:
            text = text.format(**self.tool_result)
        yield from re.findall(r"\S+\s*", text)


# ---- grounding


def test_extract_numbers():
    assert extract_numbers("Rs. 41,040 a month, 2.7 years, 9.15 lakh, 12k") == [41040, 2.7, 915000, 12000]
    assert extract_numbers("۴۱۰۴۰ روپے") == [41040]


def test_grounding_tolerates_rounding_and_percentages():
    allowed = collect_numbers(CONTEXT)
    assert ungrounded_numbers("About Rs. 41,000 a month and 42% from solar, 25 years.", allowed) == []
    assert ungrounded_numbers("You will save Rs. 99,999 a month.", allowed) == [99999]


# ---- fallback


def test_fallback_answers_why(client):
    data = client.post(
        "/api/v1/advisor/chat", json={"question": "Why do I need this solar size?", "context": CONTEXT}
    ).json()
    assert data["provider"] == "fallback"
    assert "7" in data["answer"] and "41,040" in data["answer"]
    assert "monthly_consumption_kwh" in data["grounded_fields"]


def test_fallback_battery_lists_options():
    answer = advisor.fallback_answer(request("Should I get a battery?"))
    assert "5 kWh battery" in answer and "3.7" in answer


def test_fallback_in_urdu():
    answer = advisor.fallback_answer(request("سولر کیوں؟"))
    assert any("\u0600" <= ch <= "\u06ff" for ch in answer)
    assert ungrounded_numbers(answer, collect_numbers(CONTEXT)) == []


@pytest.mark.parametrize(
    "q", ["Why this size?", "How can I reduce my bill?", "Should I add a battery?", "Tell me more"]
)
def test_fallback_answers_are_grounded(q):
    answer = advisor.fallback_answer(request(q))
    assert ungrounded_numbers(answer, collect_numbers(CONTEXT, q)) == []


# ---- providers


def test_grounded_provider_answer_is_used():
    provider = FakeProvider(["EnergyIQ recommends 7 kW, saving about Rs. 41,040 a month."])
    response = answer_energy_question(request("Why 7 kW?"), provider)
    assert response.provider == "fake"
    assert response.grounded


def test_invented_numbers_are_retried_then_replaced():
    provider = FakeProvider(["You save Rs. 77,777.", "Still Rs. 66,666."])
    response = answer_energy_question(request("Tell me the savings"), provider)
    assert provider.calls == 2
    assert response.provider == "fallback"
    assert any("could not confirm" in n for n in response.notes)


def test_retry_can_succeed():
    provider = FakeProvider(["You save Rs. 77,777.", "You save about Rs. 41,040 a month."])
    response = answer_energy_question(request("Tell me the savings"), provider)
    assert response.provider == "fake" and provider.calls == 2


def test_what_if_uses_engine_tool():
    provider = FakeProvider(
        ["A 10 kW system would cost Rs. {system_cost_pkr:,.0f} and save Rs. {monthly_savings_pkr:,.0f} a month."],
        tool_call=("simulate_solar_system", {"system_kw": 10}),
    )
    response = answer_energy_question(request("What if I install 10 kW instead?"), provider)
    assert response.provider == "fake"
    assert response.tools_used == ["simulate_solar_system"]


def test_provider_error_falls_back():
    class Down:
        name = "gemini"

        def complete(self, *args):
            raise httpx.ConnectError("no network")

    response = answer_energy_question(request("Why?"), Down())
    assert response.provider == "fallback"
    assert any("could not be reached" in n for n in response.notes)


def test_stream_events_grounded():
    provider = FakeProvider(["Rs. 41,040 saved every month with 7 kW."])
    events = list(stream_energy_answer(request("How much will I save?"), provider))
    assert events[0] == {"event": "meta", "provider": "fake"}
    assert "".join(e["text"] for e in events if e["event"] == "token").startswith("Rs. 41,040")
    assert events[-1]["event"] == "done" and events[-1]["replace"] is False


def test_stream_with_tool():
    provider = FakeProvider(
        ["With a 10 kWh battery the cost is Rs. {system_cost_pkr:,.0f}."],
        tool_call=("simulate_solar_system", {"system_kw": 7, "battery_kwh": 10}),
    )
    events = list(stream_energy_answer(request("What if I add a 10 kWh battery?"), provider))
    assert events[-1]["replace"] is False
    assert events[-1]["tools_used"] == ["simulate_solar_system"]


def test_stream_replaces_ungrounded_answer():
    events = list(stream_energy_answer(request("How much will I save?"), FakeProvider(["Rs. 123,456 saved."])))
    assert events[-1]["replace"] is True
    assert events[-1]["provider"] == "fallback"


def test_stream_endpoint_sse(client):
    with client.stream(
        "POST", "/api/v1/advisor/chat/stream", json={"question": "Why this size?", "context": CONTEXT}
    ) as r:
        body = "".join(r.iter_text())
    events = [json.loads(block.split("data: ", 1)[1]) for block in body.strip().split("\n\n")]
    assert events[0]["event"] == "meta"
    assert events[-1]["event"] == "done" and "7" in events[-1]["answer"]


def test_estimate_bill_tool():
    from app.schemas.advisor import AdvisorContext
    from app.services.advisor_tools import run_tool

    result = run_tool("estimate_bill", {"monthly_kwh": 300}, AdvisorContext(**CONTEXT))
    assert result["slab"] == "201-300 Units" and result["bill_pkr"] > 10000
    assert "error" in run_tool("nope", {}, AdvisorContext(**CONTEXT))


# ---- HTTP clients (mocked transport)


@pytest.fixture
def mock_http(monkeypatch):
    calls = []

    def install(handler):
        real = httpx.Client

        def factory(*args, **kwargs):
            kwargs["transport"] = httpx.MockTransport(lambda req: (calls.append(req), handler(req))[1])
            return real(*args, **kwargs)

        monkeypatch.setattr(llm.httpx, "Client", factory)
        return calls

    return install


def test_gemini_tool_round_then_answer(mock_http):
    replies = [
        {
            "candidates": [
                {"content": {"parts": [{"functionCall": {"name": "estimate_bill", "args": {"monthly_kwh": 300}}}]}}
            ]
        },
        {"candidates": [{"content": {"parts": [{"text": "Answer"}]}}], "usageMetadata": {"totalTokenCount": 10}},
    ]
    calls = mock_http(lambda req: httpx.Response(200, json=replies.pop(0)))
    provider = llm.GeminiProvider("key", "gemini-test", 5)
    out = provider.complete("sys", [llm.Message("user", "hi")], [{"name": "estimate_bill"}], lambda n, a: {"bill": 1})
    assert out.text == "Answer" and out.tools_used == ["estimate_bill"]
    second = json.loads(calls[1].content)
    assert second["contents"][-1]["parts"][0]["functionResponse"]["name"] == "estimate_bill"
    assert calls[0].headers["x-goog-api-key"] == "key"


def test_qwen_stream(mock_http):
    sse = (
        'data: {"choices":[{"delta":{"content":"Hello "}}]}\n\n'
        'data: {"choices":[{"delta":{"content":"there"}}]}\n\n'
        'data: {"choices":[],"usage":{"total_tokens":5}}\n\n'
        "data: [DONE]\n\n"
    )
    calls = mock_http(lambda req: httpx.Response(200, text=sse, headers={"content-type": "text/event-stream"}))
    provider = llm.OpenAICompatibleProvider("qwen", "k", "qwen-plus", "https://example.test/v1", 5)
    assert "".join(provider.stream("sys", [llm.Message("user", "hi")])) == "Hello there"
    assert calls[0].headers["authorization"] == "Bearer k"
    assert json.loads(calls[0].content)["messages"][0]["role"] == "system"


def test_qwen_tool_calls(mock_http):
    replies = [
        {
            "choices": [
                {
                    "message": {
                        "content": None,
                        "tool_calls": [
                            {"id": "c1", "function": {"name": "estimate_bill", "arguments": '{"monthly_kwh": 200}'}}
                        ],
                    }
                }
            ]
        },
        {"choices": [{"message": {"content": "Done"}}]},
    ]
    calls = mock_http(lambda req: httpx.Response(200, json=replies.pop(0)))
    provider = llm.OpenAICompatibleProvider("qwen", "k", "m", "https://example.test/v1", 5)
    out = provider.complete(
        "sys", [llm.Message("user", "hi")], [{"name": "estimate_bill"}], lambda n, a: {"kwh": a["monthly_kwh"]}
    )
    assert out.text == "Done" and out.tool_results == [{"kwh": 200}]
    assert json.loads(calls[1].content)["messages"][-1]["role"] == "tool"


def test_provider_selection(monkeypatch):
    from app.core.config import get_settings

    s = get_settings()
    monkeypatch.setattr(s, "ai_provider", "gemini")
    monkeypatch.setattr(s, "gemini_api_key", None)
    monkeypatch.setattr(s, "qwen_api_key", "q")
    assert llm.get_provider().name == "qwen"  # falls back to the key that exists
    monkeypatch.setattr(s, "gemini_api_key", "g")
    assert llm.get_provider().name == "gemini"
    monkeypatch.setattr(s, "ai_provider", "fallback")
    assert llm.get_provider() is None
