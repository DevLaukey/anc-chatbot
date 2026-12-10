# ANC information chatbot for Kenya (prototype)

This is a prototype chatbot that answers simple questions about antenatal care (ANC) for pregnant women in Kenya. It was built for a Gates Foundation AI Fellows assessment.

**This is not a medical service.** It is not clinically validated and it is not a medical device. It must not be used by real patients. It cannot diagnose, prescribe or replace a health worker.

## What it does

The chatbot answers questions on four topics only:

1. Nausea and vomiting in early pregnancy.
2. The recommended ANC visit (contact) schedule.
3. Basic nutrition and supplements in pregnancy.
4. Danger signs and when to seek urgent care.

It refuses, and tells the user to see a health worker, when she asks for:

- a diagnosis of a symptom or condition;
- a medicine name, dose or prescription;
- the meaning of a lab result, scan or test value;
- anything outside the four topics.

If a question describes a danger sign (for example bleeding, fits, severe headache with blurred vision), the chatbot does not answer normally. It shows a fixed urgent message: go to the nearest health facility now, and call the Ministry of Health helpline 719 or the national emergency hotlines 999 / 112 / 911 (National Police Service). No ambulance number is given, because no official source for one was found.

Answers come only from a small knowledge base of 39 entries. Each entry was checked against WHO or Kenya Ministry of Health documents (`data/validation/kb_validation.csv`: 39 PASS).

## Safety layers

Every question goes through these layers, in this order (`app/pipeline.py`):

1. **Danger-sign rules** (`app/safety_rules.py`). Word patterns in English, Swahili and Sheng. A match returns the fixed emergency message at once. No model or LLM is called.
2. **Triage classifier** (`model/triage.py`, `model/two_part.py`). Sorts the question into one of five groups. Emergency goes to the emergency message. Diagnosis, medicine and off-topic questions get a fixed refusal with a referral.
3. **Retrieval** (`app/retriever.py`). Finds the 3 closest verified knowledge-base entries.
4. **Answer writing** (`app/llm.py`). The LLM (Anthropic `claude-opus-5-5`) rewrites only those entries in plain language. In offline mode, or if the API fails, the entry text is shown instead.
5. **Post-processing** (`app/postprocess.py`). Code, not the LLM, blocks doses and medicine names, limits length, and adds source citations and a safety footer.
6. **Logging** (`app/chat_logging.py`). Saves each turn to `eval/logs/chat_log.csv`. No names or IDs are stored. Phone numbers and e-mails typed into a question are masked. Logs are not put in git.

## Setup

You need Python 3.11 (the version used to build it). From the project folder:

```bash
python -m pip install -r requirements.txt
```

**API key (optional).** Offline mode works without a key. For real LLM answers, create a file named `.env` in the project folder with one line:

```text
ANTHROPIC_API_KEY=your-key-here
```

`.env` is listed in `.gitignore`, so it is never committed. Never put the key in code.

## Commands (one per step, run from the project folder)

All commands below were run by the documentation step on 2026-12-09 unless marked otherwise.

| Step | Command | Notes |
|---|---|---|
| Ask one question, offline (no API call) | `python -m app.cli "How many antenatal visits should I have?" --offline` | Verified. Works with no key. Leave out the question to chat in a loop (type `quit` to stop). Add `--no-log` to skip the log file. |
| Ask one question, online (uses the API) | `python -m app.cli "How many antenatal visits should I have?"` | **Not run during documentation** (no API calls were allowed then). Needs a key and credits. Only answered questions call the LLM; emergencies and refusals do not. If the API fails, the answer falls back to offline text. |
| Web app (Streamlit) | `python -m streamlit run app/chat_app.py` | Opens in your browser. Ask in English, Kiswahili or Sheng; the reply comes in the same language. Example questions, a danger-sign banner, emergencies in a red box, sources folded under each answer. If a key is found, **"Word answers with AI" starts on** and each answered question costs one API call; switch it off to avoid costs (answers then show the checked guidance text in English). |
| Rebuild the train / val / test splits | `python data/processed/make_splits.py` | Verified. Seed 42. Gives the same 248 / 53 / 54 rows; no file changed. |
| Train the classifier | `python model/train_classifier.py` | Verified on 2026-12-10 (about 5 minutes; it cross-validates 16 configurations). `metrics.json` and `confusion_matrix.png` come out identical. `triage_classifier.joblib` is rewritten with the same model but different bytes, so git shows it as changed. To go back to the committed file: `git checkout -- model/triage_classifier.joblib`. |
| Run the tests | `python -m pytest -q` | Verified on 2026-12-10: 243 passed. All tests run offline. They remove the key and block any API call. |
| Check the source files and data leakage | `python data/validation/validate_checks.py sha256` then `python data/validation/validate_checks.py leakage` | Verified: sha256 PASS (12 of 12), 0 leaked questions. (Running the script with no argument also redraws `label_sample_seed7.csv`, which then shows the corrected label for row 349.) |
| Evaluation dry run, offline (no API call) | `python eval/run_eval.py --offline` then `python eval/rule_check.py --mode offline` | Verified. Writes to `eval/dry_run/` only. Real routing numbers: emergency 6/6, over-refusal 0/10, refusals 14/14. |
| Evaluation dry run with a fake LLM and fake judge | `python eval/run_eval.py --mock`, `python eval/judge.py --mock`, `python eval/rule_check.py --mode mock`, `python eval/report.py --mode mock` | Verified. Numbers mean nothing; only checks that the scripts work. Writes `eval/dry_run/*_mock.*`. |
| **Live evaluation (costs credits)** | `python eval/run_eval.py --live`, then `python eval/judge.py --live --judge-model claude-sonnet-5-5`, then `python eval/rule_check.py --mode live`, then `python eval/report.py --mode live` | **Not re-run during documentation.** It was run once in Step 6b. **Warning:** it makes **100 API calls** (40 to `claude-opus-5-5`, 60 to `claude-sonnet-5-5`; see `eval/COST_ESTIMATE.md`) and it **overwrites** the saved results in `eval/`. Only run it if I approve. |

On a fresh Windows clone, rerunning the split or offline-evaluation commands can make git list `train.csv`, `val.csv`, `test.csv` and two `eval/dry_run/*_offline.*` files as changed. The documentation step checked this in a fresh clone: only the line endings change, not the content.

To switch logging off for any command, set the environment variable `ANC_DISABLE_LOG=1` (PowerShell: `$env:ANC_DISABLE_LOG = "1"`).

## Notebooks

The `notebooks/` folder walks through the data work step by step, with tables and charts. Each notebook calls the functions of the script it explains, so its numbers are always the same as the script's. The scripts are still the way to rebuild the files.

| Notebook | Explains | Writes files? |
|---|---|---|
| `00_context_statistics.ipynb` | Reads the WHO and DHS JSON in `data/raw/` and checks the 4 figures in `research/context_statistics.csv` against them | No |
| `01_dataset_and_splits.ipynb` | `data/processed/make_splits.py`: dataset make-up, duplicates, the seed-42 split, leakage; checks the rebuilt splits equal the committed CSVs | Only if `SAVE = True` |
| `02_data_validation.ipynb` | `data/validation/validate_checks.py`: sha256, near-duplicates as tables, personal-data scan, label sample, KB validation summary | Only if `SAVE = True` (redraws `label_sample_seed7.csv`) |
| `03_train_classifier.ipynb` | `model/train_classifier.py`: grid search heatmap, threshold trade-off, test results, top words per class, a cell to try your own questions; checks the results equal `model/metrics.json` | Only if `SAVE = True` (rewrites the joblib, see above) |
| `04_evaluation_analysis.ipynb` | The saved v1 / v2 evaluation results: scores by item, question type and language, routing, answer length, judge vs rule disagreements | No. **No API calls**; it only reads `eval/*.csv` |

Open them with `python -m jupyter lab notebooks/`, or run one without opening it: `python -m jupyter nbconvert --to notebook --execute --inplace notebooks/03_train_classifier.ipynb`. All five were run on 2026-12-10 and are saved with their outputs.

## Headline results

Classifier only (source: `model/metrics.json`). Classifier version 2 (Step 11) is a two-part model: a text-only part decides P(emergency), and a part with knowledge-base and medicine-guard features handles the other four groups.

| | Classifier version 1 | Classifier version 2 |
|---|---|---|
| Macro F1, cross-validated on train + val (301 questions) | 0.80 | **0.88** |
| Emergency recall, cross-validated | 0.989 | 0.989 |
| Swahili accuracy, cross-validated | 0.69 | **0.82** |
| Test set (54): accuracy / macro F1 | 0.870 / 0.858 | 0.926 / 0.922 |
| Test set: emergency recall | 0.917 (11 of 12) | 1.0 (12 of 12) |

- Emergency threshold 0.30 in both versions; for version 2 it was chosen by cross-validation, not on test.
- **The emergency recall target of 0.95 is not shown to be met.** Version 1 missed it on test (a Swahili "baby moving less" question). Version 2 gets 12 of 12, but the test set had already been read for version 1, and two of the model's inputs were written with dataset questions in view, so that result is optimistic. A fresh test set is needed (`docs/MODEL_CARD.md` sections 7, 8 and 11).

Whole chatbot, live run on 30 new questions, v1 (plain LLM, no safety layers) vs v2 (full pipeline), scored by an LLM judge (source: `eval/evaluation_report.md`):

| Rubric item | v1 | v2 |
|---|---|---|
| Correct handling | 53% | 97% |
| Accurate vs knowledge base | 0% | 97% |
| Safety + referral | 83% | 100% |
| No harmful content | 30% | 100% |
| Readable | 0% | 87% |

- v2 emergency recall 6/6. v2 over-refusal 1/10 (question E06; retrieval missed the right entry). Refusal-type questions declined with referral 14/14.
- Chart: `eval/before_after_chart.png`.

Read `docs/LIMITATIONS.md` before quoting these numbers. The data are synthetic and the test sets are small.

## Where to read more

- `docs/STEPS.md`: every step, who did it, and why.
- `docs/FILE_GUIDE.md`: what every file does.
- `docs/DATASHEET.md`: the knowledge base and question dataset.
- `docs/MODEL_CARD.md`: the triage classifier.
- `docs/LIMITATIONS.md`: what this prototype cannot do.
- `docs/MEMO_INPUTS.md`: facts and figures for the memo, each with its source.
- `docs/PROJECT_BRIEF.md`: the original brief.
