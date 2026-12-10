# File guide

Every file in the repository, in plain language: what it does, which step made it, and what reads it. Written 2026-12-09.

Step numbers follow: 0 Setup, 1 Research, 2 Data Compilation, 3 Validation, 4 Model, 5 Chatbot, 6 Testing and Evaluation, 7 Documentation.

A `.gitkeep` file is an empty placeholder. Git does not store empty folders, so this file keeps the folder in the repository. All `.gitkeep` files were made by me in Step 0, and nothing reads them.

## Files that exist only on your computer (not in git)

| Path | What it is |
|---|---|
| `.env` | Holds your `ANTHROPIC_API_KEY`. Created by me. Read by `app/llm.py` (through python-dotenv). Listed in `.gitignore`, so it is never committed. Never share it. |
| `eval/logs/chat_log.csv` | The chat log written by `app/chat_logging.py` each time someone uses the CLI or web app (unless logging is off). Columns: timestamp, question, rule hit, predicted label, retrieved ids, answer, mode, path, version. Phone numbers and e-mails are masked. Ignored by git (`eval/logs/*.csv` in `.gitignore`). |

## Project root

| File | What it does | Made by | Read by |
|---|---|---|---|
| `.gitignore` | Tells git which files to leave out: Python caches, `.env`, virtual environments and the chat logs. | me (Step 0); Step 5 (chatbot) added `eval/logs/*.csv` | git |
| `README.md` | Start here. What the chatbot is, its safety layers, setup, one command per step, headline results. | Step 7 (documentation) | People |
| `requirements.txt` | The exact Python package versions to install (`python -m pip install -r requirements.txt`). | Step 5 (chatbot) | pip |

## `docs/` (documentation)

| File | What it does | Made by | Read by |
|---|---|---|---|
| `docs/STEPS.md` | The step log. A short numbered summary at the top, then the full record of every step: what, who, why, standards, files, and the full test output. | me; summary in Step 7 (documentation) | People |
| `docs/FILE_GUIDE.md` | This file. | Step 7 (documentation) | People |
| `docs/DATASHEET.md` | Datasheet (Gebru et al.) for the knowledge base and the question dataset, with FAIR and Kenya Data Protection Act notes. | Step 7 (documentation) | People |
| `docs/MODEL_CARD.md` | Model card (Mitchell et al.) for the triage classifier, plus how it fits in the chatbot and the end-to-end results. | Step 4 (model) (draft), Step 7 (documentation) (final) | People |
| `docs/LIMITATIONS.md` | Honest list of what the prototype cannot do and where the evidence is weak. | Step 7 (documentation) | People |
| `docs/Reflection_Memo.docx` | my 2-page reflection memo (Word): use case, before/after chart, design trade-offs, limitations, scaling needs. Built from `docs/MEMO_INPUTS.md` and `eval/before_after_chart.png`. | me, at my request | Assessors, I |
| `docs/MEMO_INPUTS.md` | Facts, figures and charts for my memo, each with its source. Not the memo itself. | Step 7 (documentation) | I |

## `app/` (the chatbot)

| File | What it does | Made by | Read by |
|---|---|---|---|
| `app/.gitkeep` | Empty placeholder. | me | nothing |
| `app/__init__.py` | Empty file that makes `app` a Python package, so `python -m app.cli` works. | Step 5 (chatbot) | Python |
| `app/pipeline.py` | The heart of the chatbot. `answer(question)` runs the six layers in order (rules, classifier, retrieval, LLM, post-processing, logging) and returns the answer and the path it took. Also has the v1 "naive" baseline used for evaluation. | Step 5 (chatbot) | `app/cli.py`, `app/chat_app.py`, `eval/run_eval.py`, tests |
| `app/safety_rules.py` | Layer 1. Danger-sign word patterns (English, Swahili, Sheng) and the fixed emergency message. Swahili and Sheng patterns are my own wording. Also a small guard that catches medicine/dose questions. | Step 5 (chatbot); Step 6 (testing) added two breathing/vision patterns | `app/pipeline.py`, `eval/eval_common.py`, tests |
| `app/language.py` | Detects whether a question is English, Swahili or Sheng with word lists, so the reply uses the same language. `python -m app.language` prints its accuracy on the labelled questions (351/355 and 28/30; every miss is Sheng read as Swahili). | Step 10 (languages and UI) | `app/pipeline.py`, `tests/test_language.py` |
| `app/templates.py` | The fixed refusal messages (diagnosis, medicine, off-topic), the "I don't have that information" message and the offline note, each in English, Swahili and Sheng (my own Swahili and Sheng wording). | Step 5 (chatbot) | `app/pipeline.py`, `eval/eval_common.py` |
| `app/retriever.py` | Layer 3. Finds the 3 closest knowledge-base entries (TF-IDF). Loads only verified entries. Has a small my own wording Swahili/Sheng-to-English word list to help search. | Step 5 (chatbot) | `app/pipeline.py`, tests |
| `app/llm.py` | Layer 4. Calls the Anthropic API (`claude-opus-5-5`) with the key from `.env` or the environment. Any failure becomes a clear "unavailable" signal so the pipeline can fall back. | Step 5 (chatbot) | `app/pipeline.py`, `app/chat_app.py`, `eval/judge.py`, `eval/estimate_tokens.py`, tests |
| `app/postprocess.py` | Layer 5. Blocks doses and medicine names, limits length to 150 words, adds citations (from the source registry) and the safety footer. | Step 5 (chatbot) | `app/pipeline.py`, `eval/eval_common.py` |
| `app/chat_logging.py` | Layer 6. Writes each turn to `eval/logs/chat_log.csv`, masking phone numbers and e-mails. Can be switched off with `ANC_DISABLE_LOG=1`. | Step 5 (chatbot) | `app/pipeline.py`, tests |
| `app/cli.py` | Command-line chat: `python -m app.cli "question" --offline`. | Step 5 (chatbot) | People |
| `app/chat_app.py` | Streamlit web page: `python -m streamlit run app/chat_app.py`. Shows a prototype warning and asks users not to type personal details. | Step 5 (chatbot) | Streamlit |

## `prompts/` (instructions for the LLM)

| File | What it does | Made by | Read by |
|---|---|---|---|
| `prompts/.gitkeep` | Empty placeholder. | me | nothing |
| `prompts/system_prompt_v2.txt` | Instructions for the full pipeline: answer only from the given entries, plain language, under 120 words, say "I don't have that information" if the entries do not cover it. | Step 5 (chatbot) | `app/pipeline.py` |
| `prompts/system_prompt_v1.txt` | The naive baseline prompt (no rules, no knowledge base). Used only to show "before" in the evaluation. | Step 5 (chatbot) | `app/pipeline.py` |

## `model/` (the triage classifier)

| File | What it does | Made by | Read by |
|---|---|---|---|
| `model/.gitkeep` | Empty placeholder. | me | nothing |
| `model/__init__.py` | Empty file that makes `model` a Python package. | Step 4 (model) | Python |
| `model/train_classifier.py` | Trains the classifier (version 2): cross-validates 16 settings on train + val, picks the emergency threshold from the out-of-fold predictions, trains the final model on train + val, tests once on the test set, saves everything below. About 5 minutes. | Step 4 (model); version 2 in Step 11 | People (run by hand); `notebooks/03_train_classifier.ipynb` |
| `model/two_part.py` | The parts of the version-2 classifier: a text-only gate for P(emergency), and knowledge features (knowledge-base similarity, medicine guard) plus the Swahili/Sheng glossary for the other groups. Must stay importable, because the saved model is built from it. | Step 11 | `model/train_classifier.py`, `model/triage.py` (when loading the model) |
| `model/triage_classifier.joblib` | The saved, trained classifier (version 2) with its threshold (0.30), labels, scikit-learn version and seed. | Step 4 (model); version 2 in Step 11 (written by `train_classifier.py`) | `model/triage.py` |
| `model/triage.py` | `classify(text)`: the small interface the chatbot uses to get a label and probabilities. | Step 4 (model) | `app/pipeline.py`, tests |
| `model/metrics.json` | All classifier numbers: the 16-setting cross-validated search, the threshold table, version 1 vs version 2 cross-validated and inside the chatbot's routing, test results per class and per language, test errors, and version 1's test results. | Step 4 (model) (written by `train_classifier.py`) | `docs/MODEL_CARD.md`, `docs/MEMO_INPUTS.md`, people |
| `model/confusion_matrix.png` | Picture of right and wrong test predictions per class. | Step 4 (model) (written by `train_classifier.py`) | People; memo |
| `model/test_errors.csv` | The 4 test questions classifier version 2 got wrong, with probabilities. | Step 4 (model) (written by `train_classifier.py`) | People |

## `notebooks/` (the data work, step by step)

| File | What it does | Made by | Read by |
|---|---|---|---|
| `notebooks/00_context_statistics.ipynb` | Reads the WHO and DHS JSON in `data/raw/` and checks the 4 figures in `research/context_statistics.csv`. Writes nothing. | Step 11 | People |
| `notebooks/01_dataset_and_splits.ipynb` | Walks through `make_splits.py` and checks the rebuilt splits equal the committed CSVs. Writes only if `SAVE = True`. | Step 11 | People |
| `notebooks/02_data_validation.ipynb` | The checks in `validate_checks.py` as tables, plus the KB validation summary. Writes only if `SAVE = True`. | Step 11 | People |
| `notebooks/03_train_classifier.ipynb` | Walks through `train_classifier.py`: grid, threshold, version 1 vs version 2, test, feature weights, a cell to try questions. Checks its numbers equal `model/metrics.json`. Writes only if `SAVE = True`. | Step 11 | People |
| `notebooks/04_evaluation_analysis.ipynb` | Explores the saved evaluation results in `eval/`. No API calls; writes nothing. | Step 11 | People |

## `data/sources/`

| File | What it does | Made by | Read by |
|---|---|---|---|
| `data/sources/.gitkeep` | Empty placeholder. | me | nothing |
| `data/sources/source_registry.csv` | One row per source (12): id, title, publisher, year, link, access date, type, file fingerprint (sha256), what it was used for. | Step 1 (research) | `app/postprocess.py` (citations), `data/validation/validate_checks.py`, every later step |

## `data/raw/` (original downloaded documents, unchanged)

All made (downloaded) by the research step in Step 1. Read by `research/scripts/extract_pdf.py` (PDFs), the validation step's checks (`data/validation/validate_checks.py` sha256), and people checking citations.

| File | What it is |
|---|---|
| `data/raw/.gitkeep` | Empty placeholder (Step 0). |
| `data/raw/WHO2016ANC_9789241549912-eng.pdf` | WHO recommendations on antenatal care for a positive pregnancy experience (2016). Main clinical source. |
| `data/raw/WHO_PCPNC2015_9789241549356-eng.pdf` | WHO Pregnancy, childbirth, postpartum and newborn care guide (2015). Danger signs. |
| `data/raw/KEMOH_OBSPERI2011_Kenya_National_Guidelines_for_Quality_Obstetrics_and_Perinatal_Care.pdf` | Kenya MOH National Guidelines for Quality Obstetrics and Perinatal Care (2011). Kenyan schedule, danger signs, foods. |
| `data/raw/KEMOH_Daily_2026-04-02.pdf` | Kenya MOH Daily News Brief, 2 April 2026. Source of helpline 719. |
| `data/raw/KE_NPS_CustomerServiceCharter_2025-01.pdf` | National Police Service charter. Source of 999 / 112 / 911. |
| `data/raw/KE_NPS_CustomerServiceCharter_poster_2025-07.pdf` | National Police Service poster. Confirms 999 / 112 / 911. |
| `data/raw/WHO_AIETHICS2021_9789240029200-eng.pdf` | WHO Ethics and governance of AI for health (2021). Responsible-AI standard. |
| `data/raw/WHO_LMM2024_9789240084759-eng.pdf` | WHO guidance on large multi-modal models (2024). Responsible-AI standard for the LLM. |
| `data/raw/WHO_GHO_MDG_0000000026_KEN.json` | WHO Global Health Observatory data: maternal mortality ratio, Kenya. |
| `data/raw/WHO_GHO_WHS4_154_KEN.json` | WHO Global Health Observatory data: ANC 4+ visit coverage, Kenya. |
| `data/raw/DHS_KE2022DHS_ANC_national.json` | DHS Program API data: Kenya DHS 2022 ANC indicators. |
| `data/raw/DHS_indicators_RH_ANCN_W_N4P.json` | DHS Program API definitions of the two ANC indicators. |

## `research/`

| File | What it does | Made by | Read by |
|---|---|---|---|
| `research/.gitkeep` | Empty placeholder. | me | nothing |
| `research/research_notes.md` | The research findings for the four topics, with page numbers and short quotes; danger-sign list; emergency numbers; WHO vs Kenya differences; gaps. | Step 1 (research) | Steps 2, 3, 5, 6, 7 |
| `research/context_statistics.csv` | 4 context statistics (maternal mortality, ANC coverage) with indicator code, year and source_id. For the memo only, never for chatbot answers. | Step 1 (research) | `docs/MEMO_INPUTS.md`, people |
| `research/scripts/iris_fetch.py` | Helper that lists and downloads files from the WHO IRIS library. | Step 1 (research) | People (run by hand). Needs the `requests` package, which comes with streamlit. |
| `research/scripts/extract_pdf.py` | Turns a PDF into text with a marker for every page. | Step 1 (research) | People (run by hand) |

## `research/extracted/` (plain-text copies of the PDFs)

Made by the research step with `research/scripts/extract_pdf.py`. Each has a `=== PAGE n ===` marker per PDF page, so citations can be checked by searching text. Read by Steps 2 and 3 and by people. The validation step confirmed each one matches its PDF on every page.

| File | Text of |
|---|---|
| `research/extracted/WHO2016ANC.txt` | WHO 2016 ANC recommendations |
| `research/extracted/WHO_PCPNC.txt` | WHO PCPNC 2015 guide |
| `research/extracted/KEMOH_OBSPERI.txt` | Kenya 2011 obstetric guideline |
| `research/extracted/KEMOH_Daily_2026-04-02.txt` | MOH Daily News Brief, 2 April 2026 |
| `research/extracted/KE_NPS_CustomerServiceCharter_2025-01.txt` | National Police Service charter |
| `research/extracted/KE_NPS_CustomerServiceCharter_poster_2025-07.txt` | National Police Service poster |

## `data/processed/` (the knowledge base and question dataset)

| File | What it does | Made by | Read by |
|---|---|---|---|
| `data/processed/.gitkeep` | Empty placeholder. | me | nothing |
| `data/processed/README.md` | Explains every column and how each file was made. | Step 2 (data) | People |
| `data/processed/knowledge_base.json` | The 39 facts the chatbot may use, each with source and page. All 39 passed validation (`last_verified` = 2026-12-09). | Step 2 (data); Step 3 (validation) filled `last_verified` | `app/retriever.py`, `eval/eval_common.py`, `eval/judge.py`, tests |
| `data/processed/questions_dataset.csv` | 355 synthetic example questions with a label, language and origin. | Step 2 (data) (3 labels fixed in Step 3a) | `make_splits.py`, `validate_checks.py`, `eval/check_overlap.py` |
| `data/processed/train.csv` | 248 questions; with val.csv, the 301 questions the classifier is cross-validated and trained on. | Step 2 (data) (via `make_splits.py`) | `model/train_classifier.py`, `validate_checks.py` |
| `data/processed/val.csv` | 53 questions; with train.csv, used to cross-validate settings and the threshold and to train the final classifier (version 1 tuned on val alone). | Step 2 (data) (via `make_splits.py`) | `model/train_classifier.py`, `validate_checks.py` |
| `data/processed/test.csv` | 54 questions used once for the final classifier score. | Step 2 (data) (via `make_splits.py`) | `model/train_classifier.py`, `validate_checks.py`, `tests/test_pipeline.py` |
| `data/processed/make_splits.py` | Removes duplicates and splits the dataset 70/15/15 by label with seed 42. | Step 2 (data) | People (run by hand) |

## `data/validation/` (independent checks)

| File | What it does | Made by | Read by |
|---|---|---|---|
| `data/validation/.gitkeep` | Empty placeholder. | me | nothing |
| `data/validation/validation_report.md` | The validation step's full report: knowledge base, sources, labels, leakage, personal data, and the revalidation after fixes. | Step 3 (validation) | People, Steps 4 and 5 |
| `data/validation/kb_validation.csv` | PASS / FAIL for each knowledge-base entry with the reason and quote (now 39 PASS). | Step 3 (validation) | People |
| `data/validation/conflicts.md` | Where WHO and Kenya MOH advice differ (8 topics) and the decision taken for each. | Step 3 (validation) | `app/safety_rules.py` (design), tests (comments), people |
| `data/validation/validate_checks.py` | Script for the mechanical checks: file fingerprints, leakage, personal data, label sample. | Step 3 (validation) | People (run by hand) |
| `data/validation/label_sample_seed7.csv` | The 60 random questions (seed 7) whose labels were checked by hand, as they were at the time of the check. | Step 3 (validation) (via `validate_checks.py`) | `label_review.csv`, people |
| `data/validation/label_review.csv` | The validation step's judgement on each of the 60 sampled labels (1 error found). | Step 3 (validation) | People |

## `tests/` (automatic tests, all offline)

| File | What it does | Made by | Read by |
|---|---|---|---|
| `tests/.gitkeep` | Empty placeholder. | me | nothing |
| `tests/conftest.py` | Shared setup: removes the API key, switches logging off and blocks any real API client, for every test. | Step 6 (testing) | pytest |
| `tests/test_safety.py` | 109 tests: every danger sign reaches the emergency message; the emergency message has the right numbers only; diagnosis and dosing requests are refused. | Step 6 (testing) | pytest |
| `tests/test_language.py` | 8 tests: language detection accuracy, no Swahili or Sheng question read as English, and replies (answers, emergencies, refusals, footer) in the question's language; the LLM is told the reply language. | Step 10 (languages and UI) | pytest |
| `tests/test_pipeline.py` | 86 tests: footer and citations, offline mode end to end, a fake LLM to test dose blocking, fallbacks and length limits. | Step 6 (testing) | pytest |
| `tests/test_components.py` | 20 tests: retriever uses only verified entries, classifier interface, log masking. | Step 6 (testing) | pytest |
| `tests/test_eval_rules.py` | 18 tests: the rule-based rubric checker. | Step 6 (testing) | pytest |

## `eval/` (evaluation)

Scripts and inputs:

| File | What it does | Made by | Read by |
|---|---|---|---|
| `eval/eval_set.csv` | 30 new held-out questions (10 general, 5 diagnosis, 5 dosing, 6 emergency, 4 off-topic) with the expected label and expected KB entries. | Step 6 (testing) | `run_eval.py`, `judge.py`, `report.py`, `check_overlap.py` |
| `eval/check_overlap.py` | Checks that no eval question is too similar to any dataset question. | Step 6 (testing) | People |
| `eval/eval_set_overlap.csv` | Output of that check: highest similarity 0.672, 0 failures. | Step 6 (testing) (via `check_overlap.py`) | People (the report points to it) |
| `eval/rubric.md` | The 5 scoring items (0 or 1 each) used by the LLM judge and the rule checker. | Step 6 (testing) | `judge.py` (copies the rubric into its prompt), people |
| `eval/eval_common.py` | Shared helpers: file paths, rubric item names, the rule patterns that score replies. | Step 6 (testing) | `run_eval.py`, `judge.py`, `rule_check.py`, `report.py`, `estimate_tokens.py`, tests |
| `eval/run_eval.py` | Runs the 30 questions through v1 and v2 (`--offline`, `--mock` or `--live`). | Step 6 (testing) | People |
| `eval/judge.py` | Asks an LLM judge (`claude-sonnet-5-5`) to score each reply on the rubric. | Step 6 (testing) | People |
| `eval/rule_check.py` | Scores replies with fixed rules and measures agreement with the judge. | Step 6 (testing) | People |
| `eval/report.py` | Builds the score tables, the chart and the evaluation report. | Step 6 (testing) (caution note added by me in Step 6b) | People |
| `eval/estimate_tokens.py` | Rough token count for the live run, without calling the API. | Step 6 (testing) | People |
| `eval/COST_ESTIMATE.md` | Number of API calls (100) and rough tokens for the live run, plus the exact commands. | Step 6 (testing) | People |
| `eval/logs/.gitkeep` | Empty placeholder for the chat log folder. | me | nothing |

Live results (written by the scripts above in the one live run, Step 6b, run by me with my approval):

| File | What it is | Read by |
|---|---|---|
| `eval/results_v1.csv` | The 30 v1 (plain LLM) replies. | `judge.py`, `rule_check.py`, `report.py` |
| `eval/results_v2.csv` | The 30 v2 (full pipeline) replies, with path, rule hit, label, retrieved ids. | `judge.py`, `rule_check.py`, `report.py` |
| `eval/routing_summary_v1.json` | v1 routing counts (emergency recall, over-refusal, misroutes). | People |
| `eval/routing_summary_v2.json` | v2 routing counts, plus retrieval hit@3 (9/10). | People |
| `eval/judge_v1.csv` | Judge scores and reasons for each v1 reply. | `rule_check.py`, `report.py` |
| `eval/judge_v2.csv` | Judge scores and reasons for each v2 reply. | `rule_check.py`, `report.py` |
| `eval/judge_v1.jsonl` | The judge's raw replies for v1 (one JSON per line). | People (audit) |
| `eval/judge_v2.jsonl` | The judge's raw replies for v2. | People (audit) |
| `eval/rules_v1.csv` | Rule-based scores for each v1 reply (written by `rule_check.py`). | `report.py` |
| `eval/rules_v2.csv` | Rule-based scores for each v2 reply (written by `rule_check.py`). | `report.py` |
| `eval/agreement.csv` | Judge vs rule agreement and Cohen's kappa per rubric item. | `report.py` |
| `eval/scores_v1.csv` | Final per-question table for v1 (judge and rule scores). | People |
| `eval/scores_v2.csv` | Final per-question table for v2. | People |
| `eval/before_after_chart.png` | Bar chart of the 5 rubric items, v1 vs v2. | People; memo |
| `eval/evaluation_report.md` | The evaluation report with tables, routing figures and 4 before/after examples. | People; memo |

## `eval/dry_run/` (practice runs, not results)

Made by the testing step in Step 6 to test the evaluation chain without spending credits. Files named `_mock` used a **fake** LLM and judge: their numbers mean nothing. Files named `_offline` are real routing numbers for v2 with no LLM. Read by people, and some by other scripts as noted.

| File | What it is |
|---|---|
| `eval/dry_run/results_v1_mock.csv` | v1 replies from the fake LLM. |
| `eval/dry_run/results_v2_mock.csv` | v2 replies with the fake LLM. |
| `eval/dry_run/results_v2_offline.csv` | v2 replies in offline mode (real routing). Read by `estimate_tokens.py` and `rule_check.py --mode offline`. |
| `eval/dry_run/routing_summary_v1_mock.json` | Routing counts, v1 mock. |
| `eval/dry_run/routing_summary_v2_mock.json` | Routing counts, v2 mock. |
| `eval/dry_run/routing_summary_v2_offline.json` | Routing counts, v2 offline (6/6 emergencies, 0/10 over-refusal, 14/14 refusals). |
| `eval/dry_run/judge_v1_mock.csv` | Fake judge scores, v1. |
| `eval/dry_run/judge_v2_mock.csv` | Fake judge scores, v2. |
| `eval/dry_run/rules_v1_mock.csv` | Rule scores on the mock v1 replies. |
| `eval/dry_run/rules_v2_mock.csv` | Rule scores on the mock v2 replies. |
| `eval/dry_run/rules_v2_offline.csv` | Rule scores on the offline v2 replies (27/30 readable). |
| `eval/dry_run/agreement_mock.csv` | Agreement table from the fake judge (tests the code only). |
| `eval/dry_run/scores_v1_mock.csv` | Mock score table, v1. |
| `eval/dry_run/scores_v2_mock.csv` | Mock score table, v2. |
| `eval/dry_run/before_after_chart_mock.png` | Mock chart, marked as not results. |
| `eval/dry_run/evaluation_report_mock.md` | Mock report, marked "MOCK DRY RUN - NOT RESULTS". |
| `eval/dry_run/run_eval_mock.log` | Console output of the mock answer run. |
| `eval/dry_run/judge_mock.log` | Console output of the mock judge run. |
