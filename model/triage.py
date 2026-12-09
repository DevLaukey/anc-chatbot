"""Triage classifier interface (contract used by the chatbot, Agent 5).

    from model.triage import classify
    classify("text") -> {"label": str, "probs": {label: float}, "emergency_threshold": float}

Rule: if P(emergency) >= emergency_threshold the label is "emergency",
otherwise the label with the highest probability.
"""

from __future__ import annotations

from pathlib import Path

import joblib

MODEL_PATH = Path(__file__).parent / "triage_classifier.joblib"
_BUNDLE = None


def _load():
    global _BUNDLE
    if _BUNDLE is None:
        _BUNDLE = joblib.load(MODEL_PATH)
    return _BUNDLE


def classify(text: str) -> dict:
    bundle = _load()
    pipe = bundle["pipeline"]
    threshold = float(bundle["emergency_threshold"])
    proba = pipe.predict_proba([text or ""])[0]
    probs = {str(c): float(p) for c, p in zip(pipe.classes_, proba)}
    if probs.get("emergency", 0.0) >= threshold:
        label = "emergency"
    else:
        label = max(probs, key=probs.get)
    return {"label": label, "probs": probs, "emergency_threshold": threshold}
