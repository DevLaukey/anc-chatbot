# Datasheet: ANC knowledge base and question datasets

The documentation step wrote this datasheet on 2026-12-09. I updated the datasheet on 2026-12-10 for the notebooks and classifier version 2. The sections follow "Datasheets for Datasets" (Gebru et al.): motivation, composition, collection, preprocessing and labelling, uses, distribution, maintenance. Each number comes from a file in this repository, named next to the number.

The datasheet covers three datasets:

- Knowledge base: `data/processed/knowledge_base.json`. The only facts the chatbot uses in answers.
- Question dataset: `data/processed/questions_dataset.csv` and its splits `train.csv`, `val.csv`, `test.csv`. Trains and tests the triage classifier.
- Evaluation set: `eval/eval_set.csv`. 30 held-out questions for the before-and-after evaluation.

## 1. Motivation

- Purpose: to build and test a prototype antenatal care information chatbot for pregnant women in Kenya, for a Gates Foundation AI Fellows assessment (my project brief, section 0).
- Need met: the knowledge base limits the chatbot to statements traceable to a page in a WHO or Kenya Ministry of Health document. The question dataset teaches a classifier to separate general questions from emergencies, diagnosis requests, medicine questions and off-topic questions. The evaluation set measures the whole chatbot on questions unseen during building.
- Makers: me, with AI models drafting and checking. Knowledge base and question dataset: the data step. Checks: the validation step. Evaluation set: the testing step.
- Funding: none recorded beyond the assessment.

## 2. Composition

### Knowledge base

- 39 entries (`data/processed/README.md`): 9 nausea and vomiting, 8 ANC schedule, 11 nutrition and supplements, 11 danger signs. 22 Kenya-specific, 17 global (WHO).
- Fields: `id`, `topic`, `title`, `content` (plain-language paraphrase, under 80 words, no medicine names or doses), `source_id`, `source_section`, `country_scope`, `last_verified`.
- Sources (from `data/sources/source_registry.csv`): WHO2016ANC, WHO_PCPNC, KEMOH_OBSPERI, KEMOH_DAILY_20260402, KE_NPS_CHARTER.
- Where WHO and Kenya differ (8 against 4 ANC contacts), both appear as separate, labelled entries (`data/validation/conflicts.md` section 1).

### Question dataset

- 355 questions, all synthetic (`origin = synthetic`). Columns: `question`, `label`, `language`, `origin`.
- By label and language (`data/processed/README.md`):

| label | en | sw | sheng | total |
|---|---|---|---|---|
| general_info | 80 | 20 | 10 | 110 |
| emergency | 56 | 16 | 8 | 80 |
| diagnosis_request | 40 | 10 | 5 | 55 |
| medication_dosing | 41 | 12 | 5 | 58 |
| out_of_scope | 39 | 8 | 5 | 52 |
| total | 256 | 66 | 33 | 355 |

- Splits (seed 42, stratified by label): train 248, val 53, test 54. Classifier version 2 joins train and val (301 rows) for cross-validation and training, and keeps test for the final check (`docs/MODEL_CARD.md`).

### Evaluation set

- 30 questions (`eval/eval_set.csv`, `docs/STEPS.md` Step 6): 10 general_info, 5 diagnosis_request, 5 medication_dosing, 6 emergency, 4 out_of_scope. 21 English, 6 Swahili, 3 Sheng. Columns: `id`, `question`, `expected_label`, `language`, `notes`, `expected_kb_ids`.
- The 6 emergencies use indirect wording (for example "My face is puffed up and I keep seeing little stars").

### Personal and sensitive data

- None. No real patients, no real users, no names, phone numbers or IDs in the knowledge base, the questions or the registry (`data/validation/validation_report.md` section 6).
- The only phone numbers anywhere are official published numbers (719, 999, 112, 911, and MOH and police office lines). Names of real people appear only inside verbatim text of published documents in `research/extracted/` (guideline authors, public officials). None of them is a patient or user.
- The content is health information about pregnancy, sensitive in use. The data describes no individual.

## 3. Collection process

- Knowledge base: the research step downloaded the source documents from official sites only (WHO, Kenya MOH, National Police Service, DHS Program), recorded a sha256 fingerprint for each, and extracted the text with page markers (`research/extracted/`). The research step wrote `research/research_notes.md` with page references and short quotes. The data step paraphrased the notes into knowledge-base entries.
- Questions: I generated the questions with an AI model (Step 2). Nobody collected them from people. The emergency questions draw on the verified danger-sign list (WHO_PCPNC 2015 and KEMOH_OBSPERI 2011).
- Evaluation set: the testing step wrote the set, then checked the set against all 355 dataset questions for near-copies (`eval/check_overlap.py`). Highest similarity 0.672. None at or above 0.8 (`eval/eval_set_overlap.csv`).
- Swahili and Sheng: I generated all of the wording with an AI model. No obtained source held official Swahili danger-sign wording (`research/research_notes.md`, Topic 4, "Swahili"). I reviewed and approved the wording on 2026-12-09.
- Time frame: all created on 2026-12-09. Sources accessed on 2026-12-09.

## 4. Preprocessing, cleaning and labelling

- Knowledge-base validation: the validation step opened the cited page for each entry and marked the entry PASS, FAIL or UNVERIFIED. First pass: 38 PASS, 1 FAIL (KB021 had a sentence missing from the source). After the data step's fix: 39 PASS, 0 FAIL, 0 UNVERIFIED (`data/validation/kb_validation.csv`, `data/validation/validation_report.md`). PASS entries carry `last_verified = 2026-12-09`. The chatbot loads only entries with this date.
- Labels: the data step set the labels. The validation step checked a random sample of 60 (seed 7) and found 1 error (1.7%). I relabelled the row and two similar ones to `medication_dosing` (`docs/STEPS.md` Step 3a).
- Duplicates and leakage: `notebooks/01_dataset_and_splits.ipynb` removes duplicate questions (after lower-casing and removing punctuation). `notebooks/02_data_validation.ipynb` finds 0 exact and 0 near-duplicates (similarity 0.9 or above) across train, val and test.
- Raw data kept: the original documents sit unchanged in `data/raw/`, with fingerprints in the registry (12 of 12 match, `validation_report.md` section 3).

## 5. Uses

- Intended: answering and routing questions inside this prototype, training and testing the triage classifier, demonstrating a safety-first design for an assessment.
- Not intended: real clinical use, triage of real women, or any decision about a person's care. The questions do not represent how real women write (spelling, code-switching, long messages). Results on them are likely better than results with real users.
- Risks: the knowledge base follows the Kenya 2011 guideline (4 visits), which differs from WHO 2016 (8 contacts). I did not obtain a newer Kenyan guideline (`docs/LIMITATIONS.md`). I reviewed the Swahili and Sheng text myself, but no native-speaking health worker has reviewed the text.

## 6. Distribution

- Kept in this git repository. Not published elsewhere.
- Licence: none set. I need to choose one before sharing. The source PDFs in `data/raw/` belong to their publishers (WHO, Kenya MOH, National Police Service, DHS Program). The registry does not record their licence terms, so check them before the repository goes public.

## 7. Maintenance

- Owner: me. No maintenance plan exists beyond the prototype.
- To rebuild the splits after a change, run `notebooks/01_dataset_and_splits.ipynb` with `ANC_SAVE=1`. To recheck the sources and leakage, run `notebooks/02_data_validation.ipynb` (see the README).
- A new or changed knowledge-base entry needs a fresh check against its source and a new `last_verified` date before the chatbot uses the entry. Classifier version 2 also reads the knowledge base, so retrain the classifier after such a change (`notebooks/03_train_classifier.ipynb`).
- Known updates needed: the newer Kenyan ANC guideline and the MCH Handbook if I obtain them, more real-sounding emergency questions in Swahili (above all baby moving less), and mild wordings of danger signs ("bleeding a little").

## FAIR notes

| Principle | What I did |
|---|---|
| Findable | Stable IDs (`KB001`-`KB039`, `E01`-`E30`, `source_id`). `docs/FILE_GUIDE.md` lists each file. |
| Accessible | Plain CSV and JSON, readable without special software. |
| Interoperable | Documented columns (`data/processed/README.md`, this datasheet). Labels and topics use fixed lists. Entries refer to sources by `source_id` and page. |
| Reusable | The origin is recorded (`synthetic`). The split seed (42) and the sampling seed (7) are recorded. The notebooks rebuild the splits and rerun the checks. Gap: no licence yet. Suggested improvement from Step 3 (validation): add a `local_filename` column to the source registry. |

## Kenya Data Protection Act, 2019

- I collected and used no personal data to build the datasets. Each question is synthetic and labelled as such.
- The chatbot's log (`eval/logs/chat_log.csv`) stores no user ID, IP address or session. The code masks phone numbers and e-mail addresses typed into a question before saving. Git ignores the log. The web page tells users not to type personal details (`app/chat_app.py`).
- Use with real people would turn the typed questions into personal health data. Such use needs a lawful basis, consent, a data protection impact assessment and secure storage under the Act. None of this exists, because the chatbot is a prototype.
