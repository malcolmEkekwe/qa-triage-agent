import json
from pathlib import Path

import pytest

from qa_triage.agent import triage
from qa_triage.evaluation import evaluate
from qa_triage.providers import BaselineProvider, OpenAIProvider, ProviderError


def test_openai_adapter_sends_structured_schema_and_uses_bounded_loop(shipping):
    baseline = BaselineProvider()
    sent = []

    def transport(request, timeout):
        assert request.full_url == "https://api.openai.com/v1/responses"
        assert request.get_header("Authorization") == "Bearer fake-key"
        assert timeout == 30.0
        body = json.loads(request.data)
        assert body["store"] is False
        assert body["text"]["format"]["strict"] is True
        assert body["text"]["format"]["schema"]["additionalProperties"] is False
        assert "fake-key" not in json.dumps(body)
        sent.append(body)
        state = json.loads(body["input"])
        return json.dumps(
            {
                "status": "completed",
                "output": [
                    {
                        "type": "message",
                        "content": [{"type": "output_text", "text": baseline.decide(state)}],
                    }
                ],
            }
        ).encode()

    result = triage(shipping, OpenAIProvider("test-model", "fake-key", transport))
    assert result.provider == "openai:test-model"
    assert result.category == "product"
    assert len(sent) == 2


@pytest.mark.parametrize(
    "envelope",
    [
        {"status": "incomplete", "output": []},
        {
            "status": "completed",
            "output": [{"type": "message", "content": [{"type": "refusal", "refusal": "refused"}]}],
        },
        {"status": "completed", "output": []},
        {
            "status": "completed",
            "output": [
                {
                    "type": "message",
                    "content": [
                        {"type": "output_text", "text": "{}"},
                        {"type": "output_text", "text": "{}"},
                    ],
                }
            ],
        },
        None,
    ],
)
def test_provider_failures_abstain(shipping, envelope):
    def transport(request, timeout):
        return json.dumps(envelope).encode()

    d = triage(shipping, OpenAIProvider("test-model", "fake-key", transport))
    assert d.category == "unknown"
    assert d.disposition == "escalate"


def test_missing_api_key_never_sends(monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    with pytest.raises(ProviderError):
        OpenAIProvider.from_env("test-model")


def test_benchmark_quality_gate():
    result = evaluate(Path("data/eval/benchmark.json"), BaselineProvider())
    assert result["cases"] == 33
    assert result["origin_counts"] == {"observed": 3, "synthetic": 30}
    assert result["correct"] == result["cases"]
    assert result["unsafe_classifications_on_abstain_cases"] == 0
    assert result["citation_grounding"] == 1.0
    assert 0 < result["coverage"] < 1
    assert len(result["confusion"]) == 6
