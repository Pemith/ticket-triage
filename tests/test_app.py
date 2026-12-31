import io
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "app"))
pytest.importorskip("boto3")
from redact import redact  # noqa: E402
from triage import Rejected, parse_output, triage  # noqa: E402

GOOD = json.dumps({"summary": "VPN drops.", "handover_note": "Check VPN logs.", "urgency": "medium"})


class Fake:
    """Stands in for the three AWS clients."""

    def __init__(self, reply=GOOD, guardrail_down=False, fm_down=False):
        self.reply, self.guardrail_down, self.fm_down = reply, guardrail_down, fm_down
        self.sent_to_models = []

    def apply_guardrail(self, **kwargs):
        if self.guardrail_down:
            raise TimeoutError
        return {"action": "NONE"}

    def invoke_endpoint(self, Body, **kwargs):
        self.sent_to_models.append(Body)
        return {"Body": io.BytesIO(b'{"team": "network", "confidence": 0.9}')}

    def converse(self, messages, **kwargs):
        if self.fm_down:
            raise ConnectionError
        self.sent_to_models.append(messages[0]["content"][0]["text"])
        return {"output": {"message": {"content": [{"text": self.reply}]}}}


def run(fake, ticket="VPN drops"):
    clients = dict.fromkeys(["classifier", "guardrail", "fm"], fake)
    return triage(ticket, clients, {"id": "x", "version": "1"})


def test_redaction():
    out = redact("asha@example.com 077-000-0000 password: Secret123 10.1.2.3")
    for secret in ["asha@", "077", "Secret123", "10.1.2.3"]:
        assert secret not in out


def test_models_only_receive_redacted_text():
    fake = Fake()
    run(fake, "VPN drops, mail nimal.test@example.com")
    assert fake.sent_to_models and all("nimal.test@" not in sent for sent in fake.sent_to_models)


def test_success():
    assert run(Fake())["status"] == "ok"


@pytest.mark.parametrize("raw", [
    "not json",
    '{"summary": "x"}',
    GOOD.replace("medium", "urgent!"),
    GOOD.replace("Check VPN logs.", "Disable the firewall."),
])
def test_bad_output_is_rejected(raw):
    with pytest.raises(Rejected):
        parse_output(raw)


def test_fm_outage_keeps_classification():
    result = run(Fake(fm_down=True))
    assert result["status"] == "fallback" and result["team"] == "network"
    assert result["needs_human_review"]


def test_guardrail_outage_fails_closed():
    fake = Fake(guardrail_down=True)
    assert run(fake)["status"] == "fallback"
    assert fake.sent_to_models == []


def test_missing_api_key_falls_back(monkeypatch):
    from gemini import GeminiClient
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    fake = Fake()
    result = triage("VPN drops", {"classifier": fake, "guardrail": fake, "fm": GeminiClient()},
                    {"id": "x", "version": "1"})
    assert result["status"] == "fallback" and result["team"] == "network"
