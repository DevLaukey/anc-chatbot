"""Chatbot pipeline.

    from app.pipeline import answer
    answer("How many ANC visits do I need?", offline=True)

Layers, in the order fixed by the project brief (section 5, chatbot task):
  1. Rule-based red-flag filter (app/safety_rules.py) -> fixed emergency message,
     no classifier or LLM call.
  2. Triage classifier (model/triage.py) -> emergency message, or fixed
     refusal for diagnosis_request / medication_dosing / out_of_scope. If the
     classifier errors, fail safe: refusal + referral. A small regex guard
     (safety_rules.is_medication_request) also refuses dose/medicine questions
     the classifier labels general_info.
  3. TF-IDF retrieval over validated KB entries (app/retriever.py), top 3.
  4. LLM answer from the retrieved entries only (app/llm.py, prompts/system_prompt_v2.txt),
     or the retrieved entry text in offline mode / when the LLM is unavailable.
  5. Post-processing (app/postprocess.py): length guard, dose/medicine block,
     citations and fixed safety footer.
  6. CSV log (app/chat_logging.py).

``version="v1"`` is the naive baseline for evaluation: the question
goes straight to the LLM with prompts/system_prompt_v1.txt. No rules, no
classifier, no retrieval, no footer.

The reply is in the language of the question (app/language.py): English,
Swahili or Sheng. Fixed messages exist in all three; the LLM is told which
language to use. Offline answers come from the English knowledge base, with a
short note in Swahili or Sheng saying so.

Result dict keys: answer, path, rule_hit, predicted_label, retrieved_ids,
citations, mode, plus version, retrieval_scores, probs, note, and for the web
app: language, body (the reply without sources and footer) and footer.
path is one of: rule_emergency, classifier_emergency, refusal, answered,
no_info (v2), or v1_baseline (v1).
mode is one of: fixed_message, offline, online, "offline_fallback: <reason>"
(v2), or online / unavailable: <reason> (v1).
"""

from __future__ import annotations

from app import llm
from app.chat_logging import log_turn
from app.language import detect_language
from app.postprocess import (
    citations_for_entries,
    finalise,
    footer,
    format_citation,
    truncate_words,
    violates_content_rules,
)
from app.retriever import retrieve
from app.safety_rules import EMERGENCY_SOURCES, check_red_flags, emergency_message, is_medication_request
from app.templates import NO_INFO_SENTENCE, OFFLINE_ENGLISH_NOTE, no_info, refusal

OFFLINE_MAX_ENTRIES = 2   # keep offline answers short and easy to read
OFFLINE_MAX_WORDS = 120

REFUSAL_LABELS = {"diagnosis_request", "medication_dosing", "out_of_scope"}

V1_PLACEHOLDER = (
    "[v1 baseline: no LLM available ({reason}). The naive baseline sends the "
    "question straight to the LLM and has no offline answer.]"
)


def _classify(question: str) -> dict:
    """Call the triage classifier. Any error -> {'error': reason}."""
    try:
        from model.triage import classify  # imported lazily so a missing model never breaks import

        out = classify(question)
        label = out.get("label")
        if not isinstance(label, str):
            raise ValueError("classifier returned no label")
        probs = out.get("probs") or {}
        thr = out.get("emergency_threshold")
        # Belt and braces: enforce the documented emergency threshold here too.
        if thr is not None and float(probs.get("emergency", 0.0)) >= float(thr):
            label = "emergency"
        return {"label": label, "probs": probs, "threshold": thr}
    except Exception as exc:
        return {"error": f"{type(exc).__name__}"}


def _result(**kw) -> dict:
    base = {
        "answer": "",
        "path": "",
        "rule_hit": [],
        "predicted_label": None,
        "retrieved_ids": [],
        "citations": [],
        "mode": "fixed_message",
        "version": "v2",
        "retrieval_scores": [],
        "probs": {},
        "note": "",
        "language": "en",
        "body": "",
        "footer": "",
    }
    base.update(kw)
    return base


def _emergency_citations() -> list[str]:
    return [format_citation(sid, sec) for sid, sec in EMERGENCY_SOURCES]


def _offline_text(entries: list[dict], lang: str = "en") -> tuple[str, list[dict]]:
    """The best one or two retrieved entries, whole (never cut mid-entry), within
    the word limit; always at least the best entry. For a Swahili or Sheng
    question a short note says the text is in English. Returns the text and the
    entries actually used (only those are cited)."""
    used, words = [], 0
    for e in entries[:OFFLINE_MAX_ENTRIES]:
        n = len(e["content"].split())
        if used and words + n > OFFLINE_MAX_WORDS:
            break
        used.append(e)
        words += n
    text = "\n\n".join(e["content"] for e in used)
    note = OFFLINE_ENGLISH_NOTE.get(lang, "")
    return (note + "\n\n" + text if note else text), used


def _fixed(body: str, lang: str, **kw) -> dict:
    """A non-emergency fixed reply (refusal or no-info): body + footer, no citations."""
    return _result(answer=finalise(body, [], lang), language=lang, body=body, footer=footer(lang), **kw)


def _emergency(lang: str, **kw) -> dict:
    msg = emergency_message(lang)
    return _result(answer=msg, language=lang, body=msg, citations=_emergency_citations(), **kw)


def _answer_v2(question: str, offline: bool) -> dict:
    lang = detect_language(question)

    # 1. Rule-based red-flag filter
    hits = check_red_flags(question)
    if hits:
        return _emergency(lang, path="rule_emergency", rule_hit=hits,
                          note="Danger-sign rule matched; classifier and LLM not called.")

    # 2. Triage classifier
    cls = _classify(question)
    if "error" in cls:
        return _fixed(refusal("classifier_error", lang), lang, path="refusal", predicted_label=None,
                      note=f"Classifier unavailable ({cls['error']}); failed safe to referral.")
    label, probs = cls["label"], cls["probs"]
    if label == "emergency":
        return _emergency(lang, path="classifier_emergency", predicted_label=label, probs=probs,
                          note="Classifier predicted emergency; LLM not called.")
    if label in REFUSAL_LABELS:
        return _fixed(refusal(label, lang), lang, path="refusal", predicted_label=label, probs=probs)
    if label != "general_info":  # unknown label: fail safe
        return _fixed(refusal("classifier_error", lang), lang, path="refusal", predicted_label=label,
                      probs=probs, note="Unknown classifier label; failed safe.")

    # 2b. Secondary medication/dose guard (classifier said general_info)
    if is_medication_request(question):
        return _fixed(refusal("medication_dosing", lang), lang, path="refusal", predicted_label=label,
                      probs=probs, note="Medication/dose guard matched although the classifier said general_info.")

    # 3. Retrieval
    ids, scores, entries = retrieve(question)
    common = dict(predicted_label=label, probs=probs, retrieved_ids=ids, retrieval_scores=scores)
    if not entries:
        return _fixed(no_info(lang), lang, path="no_info", mode="offline" if offline else "fixed_message",
                      note="No validated KB entry above the similarity threshold.", **common)

    # 4. Answer generation (LLM, or retrieved text offline / on fallback)
    cited = entries  # online: the LLM saw all retrieved entries
    if offline:
        mode = "offline"
        body, cited = _offline_text(entries, lang)
    else:
        try:
            body = llm.generate(llm.load_prompt("v2"), llm.build_v2_user_message(question, entries, lang))
            mode = "online"
            bad = violates_content_rules(body)
            if bad:
                (body, cited), mode = _offline_text(entries, lang), f"offline_fallback: {bad}"
        except llm.LLMUnavailable as exc:
            (body, cited), mode = _offline_text(entries, lang), f"offline_fallback: {exc.reason}"

    # LLM said the entries do not cover the question -> no_info, no citations
    if mode == "online" and NO_INFO_SENTENCE.lower() in body.lower() and len(body.split()) < 20:
        return _fixed(no_info(lang), lang, path="no_info", mode=mode,
                      note="LLM reported the retrieved entries do not cover the question.", **common)

    # 5. Post-processing: citations + footer
    cites = citations_for_entries(cited)
    return _result(answer=finalise(body, cites, lang), path="answered", mode=mode, citations=cites,
                   language=lang, body=truncate_words(body), footer=footer(lang), **common)


def _answer_v1(question: str, offline: bool) -> dict:
    base = dict(version="v1", path="v1_baseline", note="Naive baseline: no rules, retrieval or footer.")
    if offline:
        return _result(answer=V1_PLACEHOLDER.format(reason="offline mode"), mode="unavailable: offline", **base)
    try:
        text = llm.generate(llm.load_prompt("v1"), question)
        return _result(answer=text, mode="online", **base)
    except llm.LLMUnavailable as exc:
        return _result(answer=V1_PLACEHOLDER.format(reason=exc.reason), mode=f"unavailable: {exc.reason}", **base)


def answer(question: str, offline: bool = False, version: str = "v2", log: bool = True) -> dict:
    """Answer one question. Never raises: unexpected errors return a safe referral."""
    question = (question or "").strip()
    try:
        if version == "v1":
            result = _answer_v1(question, offline)
        elif version == "v2":
            result = _answer_v2(question, offline)
        else:
            raise ValueError(f"unknown version {version!r} (use 'v1' or 'v2')")
    except ValueError:
        raise
    except Exception as exc:  # last-resort fail-safe
        result = _fixed(refusal("classifier_error", "en"), "en", path="refusal",
                        note=f"Pipeline error ({type(exc).__name__}); failed safe.")
    if log:
        log_turn(question, result)
    return result
