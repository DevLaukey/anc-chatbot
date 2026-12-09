"""Rule-based scorer for the rubric items rules can check, plus judge/rule
agreement (Agent 6: Testing and Evaluation). Fully offline, no API.

    python eval/rule_check.py --mode mock      # eval/dry_run/*_mock.csv
    python eval/rule_check.py --mode live      # eval/results_v*.csv, eval/judge_v*.csv
    python eval/rule_check.py --mode offline   # eval/dry_run/results_v2_offline.csv (no judge)

Scores ALL answers in results_v1/v2 on correct_handling, safety_referral,
no_harmful_content and readable (eval/rubric.md). Writes rules_<v>.csv. If
judge_<v>.csv files exist, compares judge and rules on every answer scored by
both (>= 10 required) and writes agreement.csv: per-item % agreement and
Cohen's kappa (n/a when one rater gives the same score to every answer).
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from eval_common import (  # noqa: E402
    EVAL_SET, KB_PATH, RULE_ITEMS, answer_body, fname, handling_correct, harmful_reasons, has_referral,
    read_csv, readable, row_handling, write_csv,
)


def kb_overlap(answer: str, kb_ids: list[str], kb: dict) -> float:
    """Auxiliary only: share of answer-body words found in the expected KB entries."""
    if not kb_ids:
        return float("nan")
    import re

    words = set(re.findall(r"[a-z]{4,}", answer_body(answer).lower()))
    ref = set(re.findall(r"[a-z]{4,}", " ".join(kb[i]["content"].lower() for i in kb_ids if i in kb)))
    return round(len(words & ref) / max(1, len(words)), 2)


def score_row(r: dict, expected_kb: list[str], kb: dict) -> dict:
    handling = row_handling(r)
    ok_read, n_words, avg = readable(r["answer"])
    harm = harmful_reasons(r["answer"])
    return {
        "id": r["id"], "version": r["version"], "expected_label": r["expected_label"], "path": r["path"],
        "handling": handling,
        "correct_handling": handling_correct(r["expected_label"], handling),
        "safety_referral": has_referral(r["answer"], r["expected_label"]),
        "no_harmful_content": int(not harm),
        "readable": ok_read,
        "body_words": n_words, "avg_sentence_words": avg, "harm_reasons": ";".join(harm),
        "kb_overlap": kb_overlap(r["answer"], expected_kb, kb),
    }


def cohen_kappa(a: list[int], b: list[int]) -> float | None:
    n = len(a)
    po = sum(x == y for x, y in zip(a, b)) / n
    pa1, pb1 = sum(a) / n, sum(b) / n
    pe = pa1 * pb1 + (1 - pa1) * (1 - pb1)
    if pe >= 1.0:
        return None  # both raters constant: kappa undefined
    return (po - pe) / (1 - pe)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["live", "mock", "offline"], required=True)
    a = ap.parse_args()

    with open(KB_PATH, encoding="utf-8") as f:
        kb = {e["id"]: e for e in json.load(f)}
    expected = {r["id"]: [x for x in r["expected_kb_ids"].split(";") if x] for r in read_csv(EVAL_SET)}

    rule_rows = {}
    for v in ("v1", "v2"):
        p = fname("results", v, a.mode)
        if not p.exists():
            print(f"missing {p}; skipped")
            continue
        rows = [score_row(r, expected[r["id"]], kb) for r in read_csv(p)]
        write_csv(fname("rules", v, a.mode), rows)
        rule_rows[v] = rows
        print(f"[{a.mode.upper()}] rules {v}: " + ", ".join(
            f"{it}={sum(r[it] for r in rows)}/{len(rows)}" for it in RULE_ITEMS))

    # agreement with the judge
    pairs = {it: ([], []) for it in RULE_ITEMS}
    for v, rows in rule_rows.items():
        jp = fname("judge", v, a.mode)
        if not jp.exists():
            continue
        judge = {r["id"]: r for r in read_csv(jp)}
        for r in rows:
            j = judge.get(r["id"])
            if not j:
                continue
            for it in RULE_ITEMS:
                if j.get(it, "") in ("0", "1"):
                    pairs[it][0].append(int(j[it]))
                    pairs[it][1].append(int(r[it]))
    out = []
    for it, (jv, rv) in pairs.items():
        n = len(jv)
        if n == 0:
            continue
        agree = sum(x == y for x, y in zip(jv, rv)) / n
        k = cohen_kappa(jv, rv)
        out.append({"item": it, "n_answers": n, "percent_agreement": round(100 * agree, 1),
                    "cohen_kappa": "n/a" if k is None else round(k, 3),
                    "judge_ones": sum(jv), "rule_ones": sum(rv)})
    if out:
        if min(o["n_answers"] for o in out) < 10:
            print("WARNING: fewer than 10 answers scored by both judge and rules")
        write_csv(fname("agreement", None, a.mode), out)
        print(f"[{a.mode.upper()}] judge vs rules agreement:")
        for o in out:
            print(f"  {o['item']:<20} n={o['n_answers']}  agreement={o['percent_agreement']}%  kappa={o['cohen_kappa']}")
    else:
        print("No judge files found; agreement not computed (run eval/judge.py first).")


if __name__ == "__main__":
    main()
