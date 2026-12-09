"""Language tests: the reply is in the language of the question. Offline only."""

from __future__ import annotations

import csv
from pathlib import Path

import pytest

from app import llm
from app.language import detect_language
from app.pipeline import answer
from app.postprocess import footer
from app.safety_rules import emergency_message
from app.templates import refusal

ROOT = Path(__file__).resolve().parent.parent


def _rows(path):
    with open(ROOT / path, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def test_detector_accuracy_on_labelled_questions():
    rows = _rows("data/processed/questions_dataset.csv")
    correct = sum(detect_language(r["question"]) == r["language"] for r in rows)
    assert correct / len(rows) >= 0.95


def test_no_swahili_or_sheng_question_is_read_as_english():
    """The costly mistake is answering a Swahili or Sheng speaker in English.
    Swahili read as Sheng (or the reverse) is harmless: both readers understand both."""
    for path in ["data/processed/questions_dataset.csv", "eval/eval_set.csv"]:
        for r in _rows(path):
            if r["language"] in {"sw", "sheng"}:
                assert detect_language(r["question"]) != "en", r["question"]


@pytest.mark.parametrize("question,lang", [
    ("Is morning sickness normal?", "en"),
    ("Kichefuchefu cha asubuhi ni kawaida wakati wa ujauzito?", "sw"),
    ("Morning sickness ni normal ama?", "sheng"),
])
def test_answered_reply_uses_that_language(question, lang):
    r = answer(question, offline=True, log=False)
    assert r["language"] == lang
    assert r["footer"] == footer(lang) and footer(lang) in r["answer"]


def test_emergency_in_swahili_and_sheng():
    sw = answer("Mtoto hachezi tumboni tangu jana", offline=True, log=False)
    assert sw["answer"] == emergency_message("sw")
    sheng = answer("Beby haichezi tangu jana aki", offline=True, log=False)
    assert sheng["answer"] == emergency_message("sheng")


def test_refusal_in_sheng():
    r = answer("Panadol iko safe kwa mtu ako preggy?", offline=True, log=False)
    assert r["path"] == "refusal"
    assert refusal("medication_dosing", "sheng") in r["answer"]


def test_llm_is_told_the_reply_language():
    msg = llm.build_v2_user_message("Morning sickness ni normal ama?", [], "sheng")
    assert "Reply in: Sheng" in msg
