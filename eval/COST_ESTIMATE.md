# Cost estimate for the live evaluation run (Agent 6: Testing and Evaluation)

**Status: the live run has NOT been made.** No Anthropic API call was made while preparing the evaluation.
Prices are not given here because they were not verified; multiply the token counts below by the current
per-token prices for each model.

## Decisions

- **Judge model: `claude-sonnet-5-5`** (Victor, 2026-12-09, to save credits). This is the default of
  `eval/judge.py --judge-model`.
- **Answer model (v1 and v2): `claude-opus-5-5`**, unchanged (`app/llm.py`, `MODEL`).

## Number of API calls

| Step | Model | Calls | How the count was found |
|---|---|---|---|
| v1 answers (`run_eval.py --live`) | claude-opus-5-5 | **30** | v1 sends every question straight to the LLM. |
| v2 answers (`run_eval.py --live`) | claude-opus-5-5 | **10** | Only questions on the `answered` path reach the LLM. In the offline run (`eval/dry_run/results_v2_offline.csv`) these are E01-E10, the 10 general_info questions. The 6 emergencies and 12 refusals use fixed messages and the 2 `no_info` replies (E28, E30) had no KB entry above the similarity floor, so none of those call the LLM. Retrieval and routing do not depend on the LLM, so the live count is the same. |
| Judge (`judge.py --live`) | claude-sonnet-5-5 | **60** | One call per answer per version (30 v1 + 30 v2). Not batched. |
| `rule_check.py`, `report.py` | none | 0 | Offline. |
| **Total** | | **100** | 40 Opus calls + 60 Sonnet calls. |

Possible extra usage: the SDK retries a failed request up to 2 times (`max_retries=2`), and the
server-side refusal fallback (`fallbacks="default"`) re-runs a refused request on a fallback model inside
the same call. Neither is expected on this question set, but each would add tokens.

## Tokens per call (ROUGH: characters / 4, from `python eval/estimate_tokens.py`)

The prompts were built exactly as the live run builds them, offline. Characters / 4 is a rough rule of
thumb, not the real tokenizer.

| Step | Input tokens per call (min / mean / max) | Total input | Output tokens per call |
|---|---|---|---|
| v1 answers | 31 / 36 / 41 | ~1,100 | visible reply: unknown, assumed ~300-500 (the v1 prompt sets no length limit); cap `max_tokens=4000` incl. thinking |
| v2 answers | 586 / 747 / 831 | ~7,500 | visible reply: ~150-200 (prompt asks for < 120 words); cap 4000 incl. thinking |
| Judge, v1 replies | 1,718 / 1,766 / 2,001 | ~53,000 | visible JSON: ~150-250; cap 4000 incl. thinking |
| Judge, v2 replies | 1,482 / 1,690 / 2,136 | ~50,700 | visible JSON: ~150-250; cap 4000 incl. thinking |

Notes:
- The judge's system prompt (rubric included) is about 1,270 tokens of each judge call. Prompt caching is not used.
- The judge-v1 input assumes a v1 reply of ~1,600 characters (about 400 tokens); a longer real reply adds to it.
- The judge-v2 input uses the offline v2 replies as a stand-in; live v2 replies should be shorter (the LLM body is limited to 120 words).
- Both models run with adaptive thinking at `effort: "low"` (answers: `app/llm.py`; judge: `--effort low`
  default). Thinking tokens are billed as output and cannot be estimated offline. The upper bound is the
  `max_tokens` cap: 40 x 4,000 Opus output tokens and 60 x 4,000 Sonnet output tokens.

Rough totals: Opus about 8,600 input tokens and, for visible text, about 10,000-17,000 output tokens
(plus thinking); Sonnet about 104,000 input tokens and about 9,000-15,000 visible output tokens (plus thinking).

## Exact commands for the live run (run from the project root, only after Victor approves)

```bash
# 0. optional, no API: check the offline routing and see one judge prompt
python eval/run_eval.py --offline
python eval/judge.py --print-prompt E05 --mode offline --versions v2

# 1. answers: 30 v1 calls + 10 v2 calls to claude-opus-5-5 -> eval/results_v1.csv, eval/results_v2.csv
python eval/run_eval.py --live

# 2. judge: 60 calls to claude-sonnet-5-5 -> eval/judge_v1.csv, eval/judge_v2.csv (+ .jsonl raw replies)
python eval/judge.py --live --judge-model claude-sonnet-5-5

# 3. offline: rule scores and judge/rule agreement -> eval/rules_v*.csv, eval/agreement.csv
python eval/rule_check.py --mode live

# 4. offline: eval/scores_v1.csv, eval/scores_v2.csv, eval/before_after_chart.png, eval/evaluation_report.md
python eval/report.py --mode live
```

To test the judge on a few answers first, `python eval/judge.py --live --limit 2 --versions v2` makes 2 calls.
The full judge run afterwards rewrites the judge files.
