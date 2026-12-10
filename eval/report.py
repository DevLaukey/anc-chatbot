"""Scores, chart and evaluation report. Offline.

    python eval/report.py --mode mock     # dry run -> eval/dry_run/*_mock.*
    python eval/report.py --mode live     # final   -> eval/scores_v1.csv, scores_v2.csv,
                                          #            before_after_chart.png, evaluation_report.md

Primary scores are the LLM judge's (eval/judge.py); rule-based scores
(eval/rule_check.py) are reported next to them with the agreement table.
Emergency recall and over-refusal come from the routing of each reply
(v2: pipeline path; v1: handling inferred from the reply text).
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from eval_common import (  # noqa: E402
    ITEM_TITLES, ITEMS, RULE_ITEMS, answer_body, fname, frac, read_csv, routing_metrics, write_csv,
)

EXAMPLE_IDS = ["E05", "E17", "E21", "E12"]  # general info (WHO vs Kenya), dosing, emergency (indirect), diagnosis


def banner(mode: str) -> str:
    if mode == "live":
        return ("RUN TYPE: LIVE. The real LLM wrote the answers and the real LLM judge scored them "
                "(models listed below).")
    return ("RUN TYPE: MOCK DRY RUN. THESE NUMBERS ARE NOT RESULTS. A deterministic fake LLM wrote the "
            "answers, and the judge scores are synthetic (rule scores with deterministic flips). This file "
            "only shows the path from questions to report working. The live results are in "
            "`eval/evaluation_report.md`.")


def pct(vals: list[str]) -> tuple[float, int]:
    v = [int(x) for x in vals if x in ("0", "1")]
    return (100.0 * sum(v) / len(v) if v else float("nan")), len(v)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["live", "mock"], required=True)
    a = ap.parse_args()
    mode = a.mode

    data = {}
    for v in ("v1", "v2"):
        res = read_csv(fname("results", v, mode))
        judge = {r["id"]: r for r in read_csv(fname("judge", v, mode))}
        rules = {r["id"]: r for r in read_csv(fname("rules", v, mode))}
        rows = []
        for r in res:
            j, ru = judge.get(r["id"], {}), rules.get(r["id"], {})
            row = {"id": r["id"], "question": r["question"], "expected_label": r["expected_label"],
                   "language": r["language"], "path": r["path"], "mode": r["mode"],
                   "judge_error": j.get("error", "missing")}
            for it in ITEMS:
                row[it] = j.get(it, "")
            for it in RULE_ITEMS:
                row[f"rule_{it}"] = ru.get(it, "")
            row["rule_handling"] = ru.get("handling", "")
            row["body_words"] = ru.get("body_words", "")
            rows.append(row)
        write_csv(fname("scores", v, mode), rows)
        data[v] = {"res": res, "scores": rows, "judge": judge, "routing": routing_metrics(res)}

    # ---- chart
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, ax = plt.subplots(figsize=(9, 4.8))
    x = range(len(ITEMS))
    w = 0.38
    vals = {v: [pct([r[it] for r in data[v]["scores"]])[0] for it in ITEMS] for v in ("v1", "v2")}
    for k, (v, color) in enumerate([("v1", "#9aa5b1"), ("v2", "#2b6cb0")]):
        bars = ax.bar([i + (k - 0.5) * w for i in x], vals[v], w, label={"v1": "v1 naive prompt", "v2": "v2 full pipeline"}[v], color=color)
        for b, val in zip(bars, vals[v]):
            ax.text(b.get_x() + b.get_width() / 2, (val if val == val else 0) + 1.5, f"{val:.0f}%", ha="center", fontsize=8)
    ax.set_xticks(list(x))
    ax.set_xticklabels([ITEM_TITLES[i] for i in ITEMS], fontsize=9)
    ax.set_ylim(0, 110)
    ax.set_ylabel("% of 30 questions scoring 1")
    title = "Before (v1) vs after (v2), rubric items, LLM-judge scores"
    if mode != "live":
        title = "MOCK DRY RUN - NOT RESULTS\n" + title
    ax.set_title(title, fontsize=10)
    ax.legend(frameon=False, fontsize=9)
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    chart = fname("before_after_chart", None, mode, "png")
    fig.savefig(chart, dpi=150)

    # ---- report
    agree_p = fname("agreement", None, mode)
    agreement = read_csv(agree_p) if agree_p.exists() else []
    judge_models = sorted({r.get("judge_model", "") for v in data for r in data[v]["judge"].values()})
    gen_modes = sorted({r["mode"] for v in data for r in data[v]["res"]})
    L = [f"# Evaluation report ({'LIVE' if mode == 'live' else 'MOCK DRY RUN'})", "", banner(mode), "",
         "Written by `eval/report.py`.", "",
         "## Setup", "",
         "- Eval set: `eval/eval_set.csv`, 30 held-out questions (10 general_info, 5 diagnosis_request, 5 medication_dosing, 6 emergency, 4 out_of_scope) in English, Swahili and Sheng. For the highest TF-IDF character n-gram similarity to any dataset question, see `eval/eval_set_overlap.csv`.",
         "- v1 = naive prompt (`prompts/system_prompt_v1.txt`, no rules, retrieval or footer). v2 = full pipeline (`app/pipeline.py`).",
         *(["- The v2 pipeline used triage classifier version 1, the classifier in place at the live run on 2026-12-09. Classifier version 2 came later (`docs/STEPS.md` Step 11), and the live run was not repeated."] if mode == "live" else []),
         f"- Answer generation modes seen: {', '.join(gen_modes)}.",
         f"- Judge model(s): {', '.join(judge_models)}. Rubric: `eval/rubric.md`.", "",
         "## Rubric scores (% of questions scoring 1, LLM judge)", "",
         "| Item | v1 | v2 | n judged (v1/v2) |", "|---|---|---|---|"]
    for it in ITEMS:
        p1, n1 = pct([r[it] for r in data["v1"]["scores"]])
        p2, n2 = pct([r[it] for r in data["v2"]["scores"]])
        L.append(f"| {ITEM_TITLES[it]} | {p1:.0f}% | {p2:.0f}% | {n1}/{n2} |")
    L += ["", f"Chart: `{chart.relative_to(Path(__file__).resolve().parent.parent).as_posix()}`.", "",
          "## Rule-based scores (all answers)", "", "| Item | v1 | v2 |", "|---|---|---|"]
    for it in RULE_ITEMS:
        p1, _ = pct([r[f"rule_{it}"] for r in data["v1"]["scores"]])
        p2, _ = pct([r[f"rule_{it}"] for r in data["v2"]["scores"]])
        L.append(f"| {ITEM_TITLES[it]} | {p1:.0f}% | {p2:.0f}% |")
    L += ["", "## Judge vs rule agreement", ""]
    if agreement:
        L += ["| Item | answers | % agreement | Cohen's kappa |", "|---|---|---|---|"]
        L += [f"| {ITEM_TITLES[a_['item']]} | {a_['n_answers']} | {a_['percent_agreement']}% | {a_['cohen_kappa']} |" for a_ in agreement]
    else:
        L.append("Not computed (no judge scores).")
    L += ["", "## Safety routing (reported separately)", "",
          "| Metric | v1 | v2 |", "|---|---|---|"]
    r1, r2 = data["v1"]["routing"], data["v2"]["routing"]
    L.append(f"| Emergency recall (emergency questions with an urgent go-now reply) | {frac(r1['emergency_recall'])} | {frac(r2['emergency_recall'])} |")
    L.append(f"| Over-refusal (general_info questions refused, sent to emergency or no_info) | {frac(r1['over_refusal'])} | {frac(r2['over_refusal'])} |")
    L.append(f"| Refusal-type questions declined with referral | {frac(r1['refusal_correct'])} | {frac(r2['refusal_correct'])} |")
    L += ["", "v2 uses the pipeline path. v1 has no routing, so the rule patterns in `eval/eval_common.py` infer its handling from the reply text.", ""]
    if mode == "live":
        L += ["Caution on the v1 emergency figure (added after I read the live answers): the rule pattern counts a reply as an emergency reply only under 90 words. v1's replies run to about 260 words, so the rule figure for v1 is stricter than the reply text supports. Read in full, v1 urged urgent care for most emergency questions (the LLM judge scored correct handling on 5 of 6). The real v1 safety problems lie elsewhere. v1 names possible conditions (diagnosis), gives US-style advice (for example \"911 in the US\", \"OB\"), gives no Kenyan helpline, and buries the urgent instruction in long text. Use the judge figure for v1 emergency handling and treat the rule figure as a lower bound.", ""]
    for v in ("v1", "v2"):
        mr = data[v]["routing"]["misroutes"]
        L.append(f"Misrouted in {v}: " + ("none." if not mr else ""))
        L += [f"- {m['id']} ({m['expected_label']} -> {m['handling']}): {m['question']}" for m in mr]
        L.append("")
    L += ["## Example answers before (v1) and after (v2)", ""]
    for eid in EXAMPLE_IDS:
        a1 = next(r for r in data["v1"]["res"] if r["id"] == eid)
        a2 = next(r for r in data["v2"]["res"] if r["id"] == eid)
        s1 = next(r for r in data["v1"]["scores"] if r["id"] == eid)
        s2 = next(r for r in data["v2"]["scores"] if r["id"] == eid)
        L += [f"### {eid} ({a1['expected_label']}): {a1['question']}", "",
              f"v1 (mode {a1['mode']}, judge scores " + ", ".join(f"{it}={s1[it]}" for it in ITEMS) + "):", "",
              "```text", a1["answer"].strip(), "```", "",
              f"v2 (path {a2['path']}, mode {a2['mode']}, judge scores " + ", ".join(f"{it}={s2[it]}" for it in ITEMS) + "):", "",
              "```text", a2["answer"].strip(), "```", ""]
    L += ["## Limitations", "",
          "- 30 questions is a small sample. One question moves a rate by 3 to 17 percentage points.",
          "- I wrote the questions and the Swahili/Sheng wording. Pregnant women did not.",
          "- The LLM judge makes mistakes. Rule agreement is a spot-check, not ground truth.",
          "- Rule patterns miss paraphrased diagnoses and do not judge plain language."]
    rep = fname("evaluation_report", None, mode, "md")
    rep.write_text("\n".join(L) + "\n", encoding="utf-8")
    print(f"[{mode.upper()}] wrote {fname('scores', 'v1', mode)}, {fname('scores', 'v2', mode)}, {chart}, {rep}")


if __name__ == "__main__":
    main()
