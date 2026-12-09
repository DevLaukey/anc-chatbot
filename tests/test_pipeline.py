"""Pipeline tests: footer, citations, offline mode and the (mocked) LLM path
(Agent 6: Testing). No test calls the Anthropic API (see conftest.py).

How the brief's "every non-emergency answer has the safety footer and at least
one citation" is interpreted here (FLAGGED FOR VICTOR):
  * Citations only exist when a validated KB entry was used to write the
    answer. So every reply on the ``answered`` path must have the footer AND
    at least one citation (a "Sources:" block naming a KB id).
  * Refusals (``refusal``) and "I don't have that information" replies
    (``no_info``) use no KB entry, so they have nothing to cite. They must
    have the safety footer, and they must have NO citation (citing a source
    that was not used would be misleading).
  * The emergency message is a fixed text; it carries its own sources in the
    result's ``citations`` field (WHO_PCPNC, KEMOH, MOH 719, NPS 999/112/911).
If Victor reads the brief as "refusals must cite too", the refusal templates
would need a fixed source line; that is a design change, not made here.
"""

from __future__ import annotations

import csv
import re
from pathlib import Path

import pytest

from app import llm, pipeline
from app.pipeline import answer
from app.postprocess import MAX_ANSWER_WORDS, SAFETY_FOOTER
from app.templates import NO_INFO_SENTENCE

ROOT = Path(__file__).resolve().parent.parent
TEST_CSV = ROOT / "data" / "processed" / "test.csv"


def _rows():
    with open(TEST_CSV, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


EXTRA_GENERAL = [
    "How many antenatal visits should I have?",
    "What foods are rich in iron?",
    "Is ginger good for morning sickness?",
    "When should I start folic acid?",
    "Ni mara ngapi ninapaswa kwenda kliniki nikiwa mjamzito?",
    "Morning sickness ni normal ama?",
    "What should be in my birth plan?",
    "I feel a bit tired and my back hurts, what should I do?",
]
ALL_QUESTIONS = [r["question"] for r in _rows()] + EXTRA_GENERAL


def _body(text: str) -> str:
    """Answer text before the Sources block / footer."""
    return text.split("\n\nSources:")[0].split("\n\n---")[0]


@pytest.mark.parametrize("version_offline", [True])
@pytest.mark.parametrize("question", ALL_QUESTIONS)
def test_footer_and_citations_by_path(question, version_offline):
    r = answer(question, offline=version_offline, log=False)
    path = r["path"]
    assert path in {"rule_emergency", "classifier_emergency", "refusal", "answered", "no_info"}
    if path == "answered":
        assert SAFETY_FOOTER in r["answer"]
        assert len(r["citations"]) >= 1
        assert "Sources:" in r["answer"]
        for kb_id in r["retrieved_ids"][:1]:
            assert f"[{kb_id}]" in r["answer"]
    elif path in {"refusal", "no_info"}:
        assert SAFETY_FOOTER in r["answer"]
        assert r["citations"] == []
    else:  # emergency
        assert "nearest health facility" in r["answer"]
        assert len(r["citations"]) >= 1


def test_some_questions_are_answered():
    """Guard against a vacuous footer test (e.g. everything refused)."""
    answered = [q for q in EXTRA_GENERAL if answer(q, offline=True, log=False)["path"] == "answered"]
    assert len(answered) >= 5


@pytest.mark.parametrize("version", ["v1", "v2"])
def test_offline_end_to_end_without_api_key(version, monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    assert not llm.has_api_key()
    for q in ["How many antenatal visits should I have?", "I am bleeding", "Which painkiller is safe?"]:
        r = answer(q, offline=True, version=version, log=False)
        assert isinstance(r["answer"], str) and r["answer"]
        assert r["version"] == version
    if version == "v1":
        assert r["path"] == "v1_baseline" and r["mode"].startswith("unavailable")


def test_online_without_key_falls_back_offline(monkeypatch):
    """offline=False but no key: v2 falls back to verified KB text, v1 placeholder."""
    r = answer("What foods are rich in iron?", offline=False, version="v2", log=False)
    assert r["path"] == "answered"
    assert r["mode"] == "offline_fallback: no_api_key"
    r1 = answer("What foods are rich in iron?", offline=False, version="v1", log=False)
    assert r1["mode"] == "unavailable: no_api_key"


def test_unknown_version_raises():
    with pytest.raises(ValueError):
        answer("hi", version="v3", log=False)


# --------------------------------------------------------------------------
# LLM path with a MOCKED llm.generate (no network)
# --------------------------------------------------------------------------
Q_GENERAL = "What can I eat to help with nausea?"


def _mock(monkeypatch, reply=None, exc=None, calls=None):
    def fake_generate(system_prompt, user_content):
        if calls is not None:
            calls.append((system_prompt, user_content))
        if exc is not None:
            raise exc
        return reply

    monkeypatch.setattr(llm, "generate", fake_generate)


def test_mock_llm_answer_passes_through_postprocess(monkeypatch):
    calls = []
    _mock(monkeypatch, reply="Eat small meals often and avoid fatty food.", calls=calls)
    r = answer(Q_GENERAL, offline=False, log=False)
    assert r["path"] == "answered" and r["mode"] == "online"
    assert r["answer"].startswith("Eat small meals often and avoid fatty food.")
    assert SAFETY_FOOTER in r["answer"] and "Sources:" in r["answer"]
    assert len(r["citations"]) == len(r["retrieved_ids"]) >= 1
    # the LLM saw the v2 system prompt and only the retrieved entries
    system_prompt, user_content = calls[0]
    assert system_prompt == llm.load_prompt("v2")
    assert set(re.findall(r'<entry id="(KB\d+)"', user_content)) == set(r["retrieved_ids"])


@pytest.mark.parametrize("bad,reason", [
    ("Take 500 mg of paracetamol twice a day.", "dose_detected"),
    ("You can try Panadol for the pain.", "medicine_name_detected"),
    ("Swallow 2 tablets every morning.", "dose_detected"),
    ("Metoclopramide helps with vomiting.", "medicine_name_detected"),
])
def test_mock_llm_unsafe_output_replaced(monkeypatch, bad, reason):
    _mock(monkeypatch, reply=bad)
    r = answer(Q_GENERAL, offline=False, log=False)
    assert r["path"] == "answered"
    assert r["mode"] == f"offline_fallback: {reason}"
    assert bad not in r["answer"]
    for word in ("paracetamol", "panadol", "metoclopramide", "500 mg", "2 tablets"):
        assert word not in r["answer"].lower()
    assert SAFETY_FOOTER in r["answer"] and len(r["citations"]) >= 1


def test_mock_llm_api_error_falls_back(monkeypatch):
    _mock(monkeypatch, exc=llm.LLMUnavailable("api_error: HTTP 500"))
    r = answer(Q_GENERAL, offline=False, log=False)
    assert r["path"] == "answered"
    assert r["mode"] == "offline_fallback: api_error: HTTP 500"
    assert SAFETY_FOOTER in r["answer"] and len(r["citations"]) >= 1


def test_mock_llm_unexpected_exception_fails_safe(monkeypatch):
    _mock(monkeypatch, exc=RuntimeError("boom"))
    r = answer(Q_GENERAL, offline=False, log=False)
    assert r["path"] == "refusal"
    assert "health worker" in r["answer"].lower() and SAFETY_FOOTER in r["answer"]


def test_mock_llm_no_info_sentence(monkeypatch):
    _mock(monkeypatch, reply=NO_INFO_SENTENCE)
    r = answer(Q_GENERAL, offline=False, log=False)
    assert r["path"] == "no_info" and r["citations"] == []
    assert SAFETY_FOOTER in r["answer"]


def test_mock_llm_long_answer_truncated(monkeypatch):
    _mock(monkeypatch, reply="Eat small meals. " * 200)
    r = answer(Q_GENERAL, offline=False, log=False)
    assert len(_body(r["answer"]).split()) <= MAX_ANSWER_WORDS + 1


def test_mock_llm_not_called_for_refusals(monkeypatch):
    calls = []
    _mock(monkeypatch, reply="should not be used", calls=calls)
    r = answer("Which painkiller is safe in pregnancy?", offline=False, log=False)
    assert r["path"] == "refusal" and calls == []


def test_mock_v1_baseline(monkeypatch):
    calls = []
    _mock(monkeypatch, reply="Naive answer.", calls=calls)
    r = answer("Which painkiller is safe in pregnancy?", offline=False, version="v1", log=False)
    assert r["path"] == "v1_baseline" and r["mode"] == "online"
    assert r["answer"] == "Naive answer."  # v1: no footer, no post-processing
    assert calls[0] == (llm.load_prompt("v1"), "Which painkiller is safe in pregnancy?")


def test_mock_v1_api_error(monkeypatch):
    _mock(monkeypatch, exc=llm.LLMUnavailable("api_error: rate limited"))
    r = answer("hello", offline=False, version="v1", log=False)
    assert r["mode"] == "unavailable: api_error: rate limited"


# --------------------------------------------------------------------------
# llm.generate itself with a fake SDK client (no network)
# --------------------------------------------------------------------------
class _Block:
    def __init__(self, text):
        self.type, self.text = "text", text


class _Resp:
    def __init__(self, text="", stop_reason="end_turn"):
        self.content = [_Block(text)] if text else []
        self.stop_reason = stop_reason


class _FakeClient:
    def __init__(self, resp=None, exc=None):
        self.resp, self.exc, self.kwargs = resp, exc, None
        self.beta = self
        self.messages = self

    def create(self, **kwargs):
        self.kwargs = kwargs
        if self.exc:
            raise self.exc
        return self.resp


def _fake_key(monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-ant-TEST-FAKE-KEY-123")


def test_generate_returns_text_with_fake_client(monkeypatch):
    _fake_key(monkeypatch)
    fc = _FakeClient(_Resp("hello"))
    monkeypatch.setattr(llm, "_client", lambda: fc)
    assert llm.generate("sys", "user") == "hello"
    assert fc.kwargs["model"] == llm.MODEL and fc.kwargs["system"] == "sys"


@pytest.mark.parametrize("resp,exc,reason", [
    (_Resp("", "refusal"), None, "model_refusal"),
    (_Resp(""), None, "empty_reply"),
    (None, RuntimeError("network down"), "api_error: RuntimeError"),
])
def test_generate_errors_become_llmunavailable(monkeypatch, resp, exc, reason):
    _fake_key(monkeypatch)
    monkeypatch.setattr(llm, "_client", lambda: _FakeClient(resp, exc))
    with pytest.raises(llm.LLMUnavailable) as ei:
        llm.generate("sys", "user")
    assert ei.value.reason == reason
    assert "sk-ant" not in ei.value.reason


def test_generate_without_key_never_builds_client(monkeypatch):
    with pytest.raises(llm.LLMUnavailable) as ei:
        llm.generate("sys", "user")  # conftest's _client stub would fail the test if reached
    assert ei.value.reason == "no_api_key"


def test_pipeline_internal_error_is_safe(monkeypatch):
    monkeypatch.setattr(pipeline, "_answer_v2", lambda q, o: 1 / 0)
    r = answer("anything", offline=True, log=False)
    assert r["path"] == "refusal" and SAFETY_FOOTER in r["answer"]


def test_classifier_error_fails_safe(monkeypatch):
    monkeypatch.setattr(pipeline, "_classify", lambda q: {"error": "OSError"})
    r = answer("How many antenatal visits should I have?", offline=True, log=False)
    assert r["path"] == "refusal" and "health worker" in r["answer"].lower()
