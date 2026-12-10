# ANC information chatbot for Kenya (prototype)

This prototype chatbot answers simple questions about antenatal care (ANC) for pregnant women in Kenya. I built the prototype for a Gates Foundation AI Fellows assessment.

Not a medical service. The chatbot has no clinical validation and is not a medical device. Real patients must not use the chatbot. The chatbot does not diagnose, prescribe or replace a health worker.

## What the chatbot does

The chatbot answers questions on four topics only:

1. Nausea and vomiting in early pregnancy.
2. The recommended ANC visit (contact) schedule.
3. Basic nutrition and supplements in pregnancy.
4. Danger signs and when to seek urgent care.

The chatbot refuses, and tells the user to see a health worker, when she asks for:

- a diagnosis of a symptom or condition
- a medicine name, dose or prescription
- the meaning of a lab result, scan or test value
- anything outside the four topics

If a question describes a danger sign (for example bleeding, fits, or a severe headache with blurred vision), the chatbot gives no normal answer. The chatbot shows a fixed urgent message instead: go to the nearest health facility now, and call the Ministry of Health helpline 719 or the national emergency hotlines 999 / 112 / 911 (National Police Service). The message gives no ambulance number, because I found no official source for one.

Answers come only from a knowledge base of 39 entries. I checked each entry against WHO or Kenya Ministry of Health documents (`data/validation/kb_validation.csv`: 39 PASS).

## Safety layers

Each question passes through six layers, in this order (`app/pipeline.py`):

1. Danger-sign rules (`app/safety_rules.py`). Word patterns in English, Swahili and Sheng. A match returns the fixed emergency message at once. No model or LLM runs.
2. Triage classifier (`model/triage.py`, `model/two_part.py`). Sorts the question into one of five groups. An emergency gets the emergency message. Diagnosis, medicine and off-topic questions get a fixed refusal with a referral.
3. Retrieval (`app/retriever.py`). Finds the 3 closest verified knowledge-base entries.
4. Answer writing (`app/llm.py`). The LLM (Anthropic `claude-opus-5-5`) rewrites those entries in plain language and adds nothing else. In offline mode, or when the API fails, the user sees the entry text instead.
5. Post-processing (`app/postprocess.py`). Code, not the LLM, blocks doses and medicine names, limits length, and adds source citations and a safety footer.
6. Logging (`app/chat_logging.py`). Saves each turn to `eval/logs/chat_log.csv`. The log holds no names or IDs. The code masks phone numbers and e-mail addresses typed into a question. Git ignores the logs.

## Setup

You need Python 3.11, the version I used. From the project folder:

```bash
python -m pip install -r requirements.txt
```

API key (optional). Offline mode works without a key. For real LLM answers, create a file named `.env` in the project folder with one line:

```text
ANTHROPIC_API_KEY=your-key-here
```

`.gitignore` lists `.env`, so git never commits the key. Never put the key in code.

## Run the chatbot

1. Get the code and open the project folder:

   ```bash
   git clone https://github.com/DevLaukey/anc-chatbot.git
   cd anc-chatbot
   ```

2. Optional, but cleaner: make a virtual environment, so the packages stay inside the project.

   ```bash
   python -m venv .venv
   .venv\Scripts\activate          # Windows
   source .venv/bin/activate       # macOS or Linux
   ```

3. Install the packages: `python -m pip install -r requirements.txt`.

4. Optional: add your API key in `.env` (see Setup) for answers worded by Claude. Without a key the chatbot still works and shows the checked guidance text.

5. Start the web app:

   ```bash
   python -m streamlit run app/chat_app.py
   ```

   Your browser opens at http://localhost:8501. Type a question in English, Kiswahili or Sheng, or click an example question. Stop the app with Ctrl+C in the terminal.

6. Or chat in the terminal instead:

   ```bash
   python -m app.cli --offline
   ```

   Type a question and press Enter. Type `quit` to stop. Leave out `--offline` to use Claude (needs a key and credits). To ask one question only: `python -m app.cli "How many antenatal visits should I have?" --offline`.

Things to try: "How many antenatal visits should I have?" (an answer with sources), "Natoka damu nyingi ukeni" (the emergency message), "How many iron tablets should I take per day?" (a refusal with a referral).

Costs: with a key, each answered question uses one paid API call. Emergencies and refusals use fixed messages and cost nothing. In the web app, switch off "Word answers with AI" in the sidebar to avoid costs.

## Deploy online (Streamlit Community Cloud)

1. Sign in at https://share.streamlit.io with the GitHub account holding the repository.
2. Click "Create app", then "Deploy a public app from GitHub".
3. Repository `DevLaukey/anc-chatbot`, branch `main`, main file path `app/chat_app.py`.
4. Open "Advanced settings". Choose Python 3.11. Paste these secrets (TOML format):

   ```toml
   ANTHROPIC_API_KEY = "your-key-here"
   ANC_DISABLE_LOG = "1"
   ```

   Streamlit Cloud passes each top-level secret to the app as an environment variable. `ANC_DISABLE_LOG = "1"` stops the server from storing the questions of real visitors (Kenya Data Protection Act, 2019). Leave out `ANTHROPIC_API_KEY` to run the public app offline, at no cost.
5. Click "Deploy". The first build installs `app/requirements.txt` (the runtime packages only, next to the app file) and takes a few minutes.

Python 3.11 matters: the pinned `numpy` and `pyarrow` versions have no ready-built packages for newer Python versions, and the build fails with "Error during processing dependencies". Streamlit Cloud sets the Python version only at deploy time. To change the version, delete the app and deploy again with 3.11.

With the key in place, each answered question from any visitor uses one paid API call. Set a monthly spend limit in the Anthropic Console before sharing the link. Any push to `main` redeploys the app.

## Commands

Run each command from the project folder. I ran each one on 2026-12-10 unless the notes say otherwise.

| Task | Command | Notes |
|---|---|---|
| Ask one question, offline (no API call) | `python -m app.cli "How many antenatal visits should I have?" --offline` | Works with no key. Leave out the question to chat in a loop (type `quit` to stop). Add `--no-log` to skip the log file. |
| Ask one question, online (uses the API) | `python -m app.cli "How many antenatal visits should I have?"` | Not run during documentation (no API calls allowed then). Needs a key and credits. Only answered questions call the LLM. Emergencies and refusals do not. If the API fails, the answer falls back to offline text. |
| Web app (Streamlit) | `python -m streamlit run app/chat_app.py` | Opens in your browser. Ask in English, Kiswahili or Sheng, and the reply comes in the same language. Shows example questions, a danger-sign banner, emergencies in a red box, and sources folded under each answer. With a key present, "Word answers with AI" starts on and each answered question costs one API call. Switch the option off to avoid costs. Answers then show the checked guidance text in English. |
| Run the tests | `python -m pytest -q` | 243 passed. All tests run offline. They remove the key and block any API call. |
| Rebuild the splits, the validation checks or the classifier | `python -m jupyter nbconvert --to notebook --execute --inplace notebooks/<name>.ipynb` with `ANC_SAVE=1` set | See Notebooks below. Without `ANC_SAVE=1`, a notebook only checks its results against the committed files and writes nothing. |
| Evaluation dry run, offline (no API call) | `python eval/run_eval.py --offline` then `python eval/rule_check.py --mode offline` | Writes to `eval/dry_run/` only. Routing: emergency 6/6, over-refusal 0/10, refusals 14/14. |
| Evaluation dry run with a fake LLM and fake judge | `python eval/run_eval.py --mock`, `python eval/judge.py --mock`, `python eval/rule_check.py --mode mock`, `python eval/report.py --mode mock` | The numbers mean nothing. The run only checks the scripts. Writes `eval/dry_run/*_mock.*`. |
| Live evaluation (costs credits) | `python eval/run_eval.py --live`, then `python eval/judge.py --live --judge-model claude-sonnet-5-5`, then `python eval/rule_check.py --mode live`, then `python eval/report.py --mode live` | Run once, in Step 6b. Not repeated since. The run makes 100 API calls (40 to `claude-opus-5-5`, 60 to `claude-sonnet-5-5`, see `eval/COST_ESTIMATE.md`) and overwrites the saved results in `eval/`. Run the live evaluation only with my approval. |

To switch logging off for any command, set the environment variable `ANC_DISABLE_LOG=1` (PowerShell: `$env:ANC_DISABLE_LOG = "1"`).

On a fresh Windows clone, rebuilding the splits or rerunning the offline evaluation makes git list `train.csv`, `val.csv`, `test.csv` and two `eval/dry_run/*_offline.*` files as changed. Only the line endings change, not the content.

## Notebooks

The data work lives in `notebooks/`. Each notebook holds the code, the tables and the charts for one stage. The notebooks are the only implementation of these stages, so rebuild the files with them.

| Notebook | What the notebook does | Writes files |
|---|---|---|
| `00_context_statistics.ipynb` | Reads the WHO and DHS JSON in `data/raw/` and checks the 4 figures in `research/context_statistics.csv` against them. | Never |
| `01_dataset_and_splits.ipynb` | Dataset make-up, duplicate removal, the 70 / 15 / 15 split with seed 42, the leakage check. Compares the rebuilt splits with the committed CSVs. | `train.csv`, `val.csv`, `test.csv` with `ANC_SAVE=1` |
| `02_data_validation.ipynb` | sha256 check of the sources, near-duplicates as tables, personal-data scan, label sample, knowledge-base validation summary. | `label_sample_seed7.csv` with `ANC_SAVE=1` (the new file shows the corrected label for row 349) |
| `03_train_classifier.ipynb` | Trains classifier version 2 by cross-validation: grid heatmap, threshold trade-off, version 1 against version 2, test results, feature weights, a cell to try your own questions. Compares the numbers with `model/metrics.json`. Takes about 5 minutes. | The model files in `model/` with `ANC_SAVE=1` (the joblib file gets new bytes even for the same model, so restore the committed file with `git checkout -- model/triage_classifier.joblib`) |
| `04_evaluation_analysis.ipynb` | Explores the saved v1 and v2 evaluation results: scores by item, question type and language, routing, answer length, judge against rule disagreements. | Never. No API calls. |

Open the notebooks with `python -m jupyter lab notebooks/`. To run one and write its files from the command line:

```bash
ANC_SAVE=1 python -m jupyter nbconvert --to notebook --execute --inplace notebooks/01_dataset_and_splits.ipynb
```

In PowerShell, set `$env:ANC_SAVE = "1"` first, then run the same `jupyter nbconvert` command. Remove the variable afterwards (`Remove-Item Env:ANC_SAVE`).

The committed notebooks hold the outputs of a run without `ANC_SAVE`, on 2026-12-10.

## Headline results

Classifier only (source: `model/metrics.json`). Classifier version 2 (Step 11) is a two-part model. A text-only part decides P(emergency), and a part with knowledge-base and medicine-guard features handles the other four groups.

| | Classifier version 1 | Classifier version 2 |
|---|---|---|
| Macro F1, cross-validated on train + val (301 questions) | 0.80 | 0.88 |
| Emergency recall, cross-validated | 0.989 | 0.989 |
| Swahili accuracy, cross-validated | 0.69 | 0.82 |
| Test set (54): accuracy / macro F1 | 0.870 / 0.858 | 0.926 / 0.922 |
| Test set: emergency recall | 0.917 (11 of 12) | 1.0 (12 of 12) |

- Both versions use an emergency threshold of 0.30. For version 2, cross-validation chose the threshold, not the test set.
- No result shows the emergency recall target of 0.95 as met. Version 1 missed the target on test (a Swahili "baby moving less" question). Version 2 gets 12 of 12, but version 1 had already used the test set, and two of the model's inputs were written with dataset questions in view. The 12 of 12 is therefore optimistic. A fresh test set is needed (`docs/MODEL_CARD.md` sections 7, 8 and 11).

Whole chatbot, live run on 30 new questions, v1 (plain LLM, no safety layers) against v2 (full pipeline), scored by an LLM judge (source: `eval/evaluation_report.md`). The live run used classifier version 1.

| Rubric item | v1 | v2 |
|---|---|---|
| Correct handling | 53% | 97% |
| Accurate against the knowledge base | 0% | 97% |
| Safety + referral | 83% | 100% |
| No harmful content | 30% | 100% |
| Readable | 0% | 87% |

- v2 emergency recall 6/6. v2 over-refusal 1/10 (question E06, where retrieval missed the right entry). Refusal-type questions declined with referral: 14/14.
- Chart: `eval/before_after_chart.png`.

Read `docs/LIMITATIONS.md` before quoting these numbers. The data are synthetic and the test sets are small.

## Where to read more

- `docs/STEPS.md`: each step, what I did and why.
- `docs/FILE_GUIDE.md`: what each file does.
- `docs/DATASHEET.md`: the knowledge base and the question dataset.
- `docs/MODEL_CARD.md`: the triage classifier.
- `docs/LIMITATIONS.md`: what the prototype does not do.
- `docs/MEMO_INPUTS.md`: facts and figures for the memo, each with its source.
- `docs/Reflection_Memo.docx`: my 2-page reflection memo.
