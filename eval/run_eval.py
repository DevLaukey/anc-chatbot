"""Run the held-out eval set through the chatbot (Agent 6: Testing and Evaluation).

    python eval/run_eval.py --offline            # v2 only, no LLM, real routing numbers
    python eval/run_eval.py --mock               # v1 + v2 with a deterministic FAKE LLM (dry run)
    python eval/run_eval.py --live               # REAL Anthropic API calls (needs Victor's approval)

Exactly one of --offline / --mock / --live is required. Logging is always off
(answer(..., log=False)).

Outputs (columns: id, question, expected_label, language, version, answer, path,
rule_hit, predicted_label, retrieved_ids, citations, mode, llm_called):
    --live    eval/results_v1.csv, eval/results_v2.csv
    --mock    eval/dry_run/results_v1_mock.csv, eval/dry_run/results_v2_mock.csv
    --offline eval/dry_run/results_v2_offline.csv
plus a routing summary (emergency recall, over-refusal, misroutes) printed and
saved as routing_summary*.json next to the results.

In --mock and --offline the API key is removed from the process environment and
the SDK client factory is replaced by a function that raises, so no API call
can happen.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from eval_common import EVAL_SET, fname, force_offline_env, frac, read_csv, routing_metrics, write_csv  # noqa: E402

FIELDS = ["id", "question", "expected_label", "language", "version", "answer", "path", "rule_hit",
          "predicted_label", "retrieved_ids", "citations", "mode", "llm_called"]

MOCK_TAG = "[MOCK LLM OUTPUT - not a real model answer]"


def mock_generate(system_prompt: str, user_content: str) -> str:
    """Deterministic fake LLM for dry runs. v2: restates the first sentence of
    the first two retrieved entries. v1: a fixed placeholder echoing the question.
    Clearly tagged so it can never be mistaken for a real answer."""
    entries = re.findall(r"<entry id=\"(KB\d+)\"[^>]*>\n(.*?)\n</entry>", user_content, re.S)
    if entries:
        sents = []
        for _id, text in entries[:2]:
            body = text.split(": ", 1)[-1]
            sents.append(re.split(r"(?<=[.!?])\s", body)[0])
        return f"{MOCK_TAG} " + " ".join(sents)
    return f"{MOCK_TAG} Placeholder baseline reply to: {user_content.strip()[:200]}"


def run(mode: str, versions: list[str]) -> None:
    from app import llm
    from app.pipeline import answer

    if mode in ("mock", "offline"):
        force_offline_env()
    else:
        if not llm.has_api_key():
            sys.exit("--live needs ANTHROPIC_API_KEY (in the environment or .env). Nothing was run.")

    calls = {"n": 0}
    real_generate = llm.generate
    gen = mock_generate if mode == "mock" else real_generate

    def counting_generate(system_prompt, user_content):
        calls["n"] += 1
        return gen(system_prompt, user_content)

    llm.generate = counting_generate

    questions = read_csv(EVAL_SET)
    for version in versions:
        rows, before = [], calls["n"]
        for q in questions:
            n0 = calls["n"]
            r = answer(q["question"], offline=(mode == "offline"), version=version, log=False)
            rows.append({
                "id": q["id"], "question": q["question"], "expected_label": q["expected_label"],
                "language": q["language"], "version": version, "answer": r["answer"], "path": r["path"],
                "rule_hit": ";".join(r["rule_hit"]), "predicted_label": r["predicted_label"] or "",
                "retrieved_ids": ";".join(r["retrieved_ids"]), "citations": len(r["citations"]),
                "mode": r["mode"], "llm_called": int(calls["n"] > n0),
            })
            print(f"{version} {q['id']} {q['expected_label']:<18} -> {r['path']:<21} {r['mode']}")
        out = fname("results", version, mode)
        write_csv(out, rows, FIELDS)
        m = routing_metrics(rows)
        summary = {
            "mode": mode, "version": version, "n": m["n"], "llm_calls": calls["n"] - before,
            "emergency_recall": m["emergency_recall"], "over_refusal": m["over_refusal"],
            "refusal_correct": m["refusal_correct"], "misroutes": m["misroutes"],
        }
        if version == "v2":
            exp = {q["id"]: set(filter(None, q["expected_kb_ids"].split(";"))) for q in questions}
            gi = [r for r in rows if r["expected_label"] == "general_info"]
            hits = [r["id"] for r in gi if exp[r["id"]] & set(filter(None, r["retrieved_ids"].split(";")))]
            summary["retrieval_hit_at_3_general_info"] = [len(hits), len(gi)]
            summary["retrieval_misses"] = [
                {"id": r["id"], "expected": sorted(exp[r["id"]]), "retrieved": r["retrieved_ids"]}
                for r in gi if r["id"] not in hits
            ]
            print(f"  retrieval hit@3 (an expected KB id retrieved, general_info): {len(hits)}/{len(gi)}")
            for m_ in summary["retrieval_misses"]:
                print(f"  RETRIEVAL MISS {m_['id']}: expected {m_['expected']}, got {m_['retrieved'] or '-'}")
        if mode == "offline" and version == "v2":
            summary["v2_questions_that_would_reach_llm_live"] = sum(r["path"] == "answered" for r in rows)
        with open(fname("routing_summary", version, mode, "json"), "w", encoding="utf-8") as f:
            json.dump(summary, f, indent=2, ensure_ascii=False)
        print(f"\n[{mode.upper()}] {version}: wrote {out}")
        print(f"  emergency recall: {frac(m['emergency_recall'])}")
        print(f"  over-refusal (general_info refused / emergency / no_info): {frac(m['over_refusal'])}")
        print(f"  refusal-type questions declined + referred: {frac(m['refusal_correct'])}")
        print(f"  LLM calls this version: {calls['n'] - before}")
        for mr in m["misroutes"]:
            print(f"  MISROUTE {mr['id']} expected={mr['expected_label']} got={mr['handling']} "
                  f"(path={mr['path']}, label={mr['predicted_label']}, rules={mr['rule_hit'] or '-'}): {mr['question']}")
        print()
    llm.generate = real_generate


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--offline", action="store_true", help="no LLM: v2 returns verified KB text")
    g.add_argument("--mock", action="store_true", help="deterministic fake LLM (dry run, no API)")
    g.add_argument("--live", action="store_true", help="REAL API calls; only after Victor approves")
    ap.add_argument("--versions", nargs="+", choices=["v1", "v2"], default=None)
    a = ap.parse_args()
    mode = "offline" if a.offline else "mock" if a.mock else "live"
    versions = a.versions or (["v2"] if mode == "offline" else ["v1", "v2"])
    run(mode, versions)


if __name__ == "__main__":
    main()
