"""Component tests: retriever, classifier interface, logging (Agent 6: Testing)."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from app import llm
from app.chat_logging import scrub
from app.pipeline import answer
from app.retriever import KB_PATH, Retriever, load_verified_kb, retrieve

LABELS = {"general_info", "emergency", "diagnosis_request", "medication_dosing", "out_of_scope"}


def _verified_ids():
    with open(KB_PATH, encoding="utf-8") as f:
        return {e["id"] for e in json.load(f) if str(e.get("last_verified") or "").strip()}


@pytest.mark.parametrize("q", [
    "How many antenatal visits should I have?", "foods rich in iron", "ginger for nausea",
    "danger signs in pregnancy", "Ni mara ngapi kwenda kliniki?", "tell me about football",
])
def test_retriever_returns_only_verified_entries(q):
    ids, scores, entries = retrieve(q)
    assert len(ids) <= 3
    assert set(ids) <= _verified_ids()
    assert all(str(e["last_verified"]).strip() for e in entries)
    assert scores == sorted(scores, reverse=True)


def test_unverified_entry_is_never_loaded(tmp_path):
    kb = json.loads(Path(KB_PATH).read_text(encoding="utf-8"))
    fake = dict(kb[0], id="KB999", title="Unverified", content="iron iron iron", last_verified="")
    p = tmp_path / "kb.json"
    p.write_text(json.dumps(kb + [fake]), encoding="utf-8")
    entries = load_verified_kb(p)
    assert "KB999" not in {e["id"] for e in entries}
    r = Retriever(entries)
    assert all(h["entry"]["id"] != "KB999" for h in r.search("iron iron iron"))


@pytest.mark.parametrize("q", [
    "How many ANC visits?", "I am bleeding", "Which painkiller?", "What does my scan show?",
    "Who won the match?", "", "Natapika kila asubuhi",
])
def test_classifier_interface(q):
    from model.triage import classify

    out = classify(q)
    assert out["label"] in LABELS
    assert set(out["probs"]) == LABELS
    assert abs(sum(out["probs"].values()) - 1.0) < 1e-6
    assert 0.0 < float(out["emergency_threshold"]) < 1.0
    if out["probs"]["emergency"] >= out["emergency_threshold"]:
        assert out["label"] == "emergency"


@pytest.mark.parametrize("raw,leak", [
    ("call me on 0712 345 678 please", "0712"),
    ("my number is +254712345678", "254712345678"),
    ("0722-123-456", "0722"),
    ("mail me at jane.doe@example.com", "jane.doe@example.com"),
])
def test_scrub_masks_phone_and_email(raw, leak):
    assert leak not in scrub(raw)


def test_log_file_has_no_key_and_masks_phone(tmp_path, monkeypatch):
    fake_key = "sk-ant-TEST-FAKE-KEY-987654"
    monkeypatch.setenv("ANTHROPIC_API_KEY", fake_key)
    monkeypatch.setenv("ANC_LOG_DIR", str(tmp_path))
    monkeypatch.delenv("ANC_DISABLE_LOG", raising=False)
    # mocked LLM so the 'online' branch runs with a key present, but no network
    monkeypatch.setattr(llm, "generate", lambda s, u: "Eat small meals often.")
    answer("My number is 0712 345 678. What can I eat for nausea?", offline=False, log=True)
    answer("Call 0733111222, I am bleeding", offline=True, log=True)
    text = (tmp_path / "chat_log.csv").read_text(encoding="utf-8")
    assert fake_key not in text
    assert "0712 345 678" not in text and "0733111222" not in text
    assert text.count("[number removed]") >= 2
    assert "719" in text  # emergency numbers in the answer column are not masked


def test_log_disabled_writes_nothing(tmp_path, monkeypatch):
    monkeypatch.setenv("ANC_LOG_DIR", str(tmp_path))
    answer("How many antenatal visits?", offline=True, log=True)  # ANC_DISABLE_LOG=1 from conftest
    answer("How many antenatal visits?", offline=True, log=False)
    assert not (tmp_path / "chat_log.csv").exists()
