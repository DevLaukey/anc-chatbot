"""Rough token estimate for the live evaluation (Agent 6). Offline, no API.

Builds the exact prompts the live run would send and counts characters / 4
(a ROUGH rule of thumb, not the real tokenizer). v2 prompts use the entries
retrieved in the offline run (eval/dry_run/results_v2_offline.csv), which are
the same entries the live run retrieves (retrieval does not depend on the LLM).
Judge prompts use the offline v2 replies as a stand-in for live v2 replies and
an assumed v1 reply length (stated below), because live replies do not exist yet.

    python eval/estimate_tokens.py
"""

from __future__ import annotations

import json
import statistics
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from eval_common import DRY_RUN_DIR, EVAL_SET, KB_PATH, read_csv  # noqa: E402

from app import llm  # noqa: E402
from judge import system_prompt, user_message  # noqa: E402

ASSUMED_V1_REPLY_CHARS = 1600  # assumption: ~250-300 words for a naive reply with no length limit


def tok(s: str) -> int:
    return round(len(s) / 4)


def main() -> None:
    kb = {e["id"]: e for e in json.loads(Path(KB_PATH).read_text(encoding="utf-8"))}
    ev = read_csv(EVAL_SET)
    expected = {r["id"]: [x for x in r["expected_kb_ids"].split(";") if x] for r in ev}
    off = read_csv(DRY_RUN_DIR / "results_v2_offline.csv")

    v1_sys = llm.load_prompt("v1")
    v1_in = [tok(v1_sys) + tok(q["question"]) for q in ev]

    v2_sys = llm.load_prompt("v2")
    reach = [r for r in off if r["path"] == "answered"]
    v2_in = [tok(v2_sys) + tok(llm.build_v2_user_message(r["question"], [kb[i] for i in r["retrieved_ids"].split(";")])) for r in reach]

    js = system_prompt()
    j_v2 = [tok(js) + tok(user_message(r, expected[r["id"]], kb)) for r in off]
    j_v1 = []
    for q in ev:
        row = {"question": q["question"], "expected_label": q["expected_label"], "retrieved_ids": "",
               "answer": "x" * ASSUMED_V1_REPLY_CHARS}
        j_v1.append(tok(js) + tok(user_message(row, expected[q["id"]], kb)))

    def line(name, xs):
        print(f"{name:<34} calls={len(xs):>3}  input/call min={min(xs)} mean={statistics.mean(xs):.0f} max={max(xs)}  total input={sum(xs)}")

    print("ROUGH estimate: tokens = characters / 4\n")
    line("v1 answers (claude-opus-5-5)", v1_in)
    line("v2 answers (claude-opus-5-5)", v2_in)
    line("judge v1 replies (sonnet)", j_v1)
    line("judge v2 replies (sonnet)", j_v2)
    print(f"\nv2 questions reaching the LLM: {[r['id'] for r in reach]}")
    print(f"judge system prompt alone: {tok(js)} tokens; v1 system: {tok(v1_sys)}; v2 system: {tok(v2_sys)}")


if __name__ == "__main__":
    main()
