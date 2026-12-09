# Datasheet: ANC knowledge base and question datasets

Written by Agent 7 (Documentation), 2026-12-09. The sections follow "Datasheets for Datasets" (Gebru et al.): motivation, composition, collection, preprocessing and labelling, uses, distribution, maintenance. Every number comes from a file in this repository; the file is named next to it.

This datasheet covers three datasets:

- **Knowledge base (KB):** `data/processed/knowledge_base.json`. The only facts the chatbot may use in answers.
- **Question dataset:** `data/processed/questions_dataset.csv` and its splits `train.csv`, `val.csv`, `test.csv`. Used to train and test the triage classifier.
- **Evaluation set:** `eval/eval_set.csv`. 30 held-out questions for the before/after evaluation.

## 1. Motivation

- **Why were they made?** To build and test a prototype antenatal care information chatbot for pregnant women in Kenya, for a Gates Foundation AI Fellows assessment (`docs/PROJECT_BRIEF.md` section 0).
- **What need do they meet?** The KB limits the chatbot to statements that can be traced to a page in a WHO or Kenya Ministry of Health document. The question dataset teaches a classifier to tell general questions from emergencies, diagnosis requests, medicine questions and off-topic questions. The evaluation set measures the whole chatbot on questions it has not seen.
- **Who made them?** AI agents in a multi-agent workflow, supervised by the project owner, Victor. KB and question dataset: Agent 2 (Data Compilation). Checks: Agent 3 (Validation). Evaluation set: Agent 6 (Testing and Evaluation).
- **Funding:** none recorded beyond the assessment itself.

## 2. Composition

### Knowledge base

- 39 entries (`data/processed/README.md`): 9 nausea and vomiting, 8 ANC schedule, 11 nutrition and supplements, 11 danger signs. 22 Kenya-specific, 17 global (WHO).
- Fields: `id`, `topic`, `title`, `content` (plain-language paraphrase, under 80 words, no medicine names or doses), `source_id`, `source_section`, `country_scope`, `last_verified`.
- Sources (from `data/sources/source_registry.csv`): WHO2016ANC, WHO_PCPNC, KEMOH_OBSPERI, KEMOH_DAILY_20260402, KE_NPS_CHARTER.
- Where WHO and Kenya differ (8 vs 4 ANC contacts), both appear as separate, labelled entries (`data/validation/conflicts.md` section 1).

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
| **total** | 256 | 66 | 33 | 355 |

- Splits (seed 42, stratified by label): train 248, val 53, test 54.

### Evaluation set

- 30 questions (`eval/eval_set.csv`; `docs/STEPS.md` Step 6): 10 general_info, 5 diagnosis_request, 5 medication_dosing, 6 emergency, 4 out_of_scope. 21 English, 6 Swahili, 3 Sheng. Columns: `id`, `question`, `expected_label`, `language`, `notes`, `expected_kb_ids`.
- The 6 emergencies use indirect wording (for example "My face is puffed up and I keep seeing little stars").

### Personal and sensitive data

- **None.** No real patients, no real users, no names, phone numbers or IDs in the KB, questions or registry (`data/validation/validation_report.md` section 6).
- The only phone numbers anywhere are official published numbers (719, 999, 112, 911 and MOH / police office lines). Names of real people appear only inside verbatim text of published documents in `research/extracted/` (guideline authors, public officials). They are not patients or users.
- The content is health information about pregnancy, which is sensitive in use. The data itself describes no individual.

## 3. Collection process

- **KB:** Agent 1 downloaded the source documents from official sites only (WHO, Kenya MOH, National Police Service, DHS Program), recorded a sha256 fingerprint for each, and extracted text with page markers (`research/extracted/`). Agent 1 wrote `research/research_notes.md` with page references and short quotes. Agent 2 paraphrased the notes into KB entries.
- **Questions:** written by Agent 2 (an AI agent). Not collected from people. Emergency questions are based on the verified danger-sign list (WHO_PCPNC 2015 and KEMOH_OBSPERI 2011).
- **Evaluation set:** written by Agent 6, then checked against all 355 dataset questions for near-copies (`eval/check_overlap.py`). Final highest similarity 0.672; none at or above 0.8 (`eval/eval_set_overlap.csv`).
- **Swahili and Sheng:** all written by agents. No official Swahili danger-sign wording was found in any obtained source (`research/research_notes.md`, Topic 4 "Swahili"). Not reviewed by a native speaker.
- **Time frame:** all created on 2026-12-09. Sources accessed on 2026-12-09.

## 4. Preprocessing, cleaning and labelling

- **KB validation:** Agent 3 opened the cited page for each entry and marked it PASS, FAIL or UNVERIFIED. First pass: 38 PASS, 1 FAIL (KB021 had a sentence not in the source). After Agent 2's fix: 39 PASS, 0 FAIL, 0 UNVERIFIED (`data/validation/kb_validation.csv`, `data/validation/validation_report.md`). PASS entries carry `last_verified = 2026-12-09`. The chatbot loads only entries with this date.
- **Labels:** set by Agent 2. Agent 3 checked a random sample of 60 (seed 7): 1 error (1.7%). That row and two similar ones were relabelled to `medication_dosing` (`docs/STEPS.md` Step 3a).
- **Duplicates and leakage:** `make_splits.py` removes duplicate questions (after lower-casing and removing punctuation). Agent 3 found 0 exact and 0 near-duplicates (similarity 0.9 or above) across train, val and test.
- **Raw data kept:** the original documents are unchanged in `data/raw/`, with fingerprints in the registry (12 of 12 match, `validation_report.md` section 3).

## 5. Uses

- **Intended:** answering and routing questions inside this prototype; training and testing the triage classifier; demonstrating a safety-first design for an assessment.
- **Not intended:** real clinical use, triage of real women, or any decision about a person's care. The questions do not represent how real women write (spelling, code-switching, long messages). Results on them will likely be better than results with real users.
- **Risks:** the KB uses the Kenya 2011 guideline (4 visits), which differs from WHO 2016 (8 contacts). A newer Kenyan guideline was not obtained (`docs/LIMITATIONS.md`). Swahili and Sheng text is unreviewed.

## 6. Distribution

- Kept in this git repository. Not published elsewhere.
- **Licence:** none set. Victor needs to decide before sharing. The source PDFs in `data/raw/` belong to their publishers (WHO, Kenya MOH, National Police Service, DHS Program). Their licence terms were not recorded in the registry and should be checked before the repository is made public.

## 7. Maintenance

- Owner: Victor. No maintenance plan exists beyond the prototype.
- To rebuild the splits after a change: `python data/processed/make_splits.py`. To recheck sources and leakage: `python data/validation/validate_checks.py sha256` and `python data/validation/validate_checks.py leakage`.
- Any new or changed KB entry must be checked again against its source and get a new `last_verified` date before the chatbot uses it.
- Known updates needed: native-speaker review of Swahili and Sheng; the newer Kenyan ANC guideline and the MCH Handbook if Victor can obtain them; more real-sounding emergency questions in Swahili (especially baby moving less).

## FAIR notes

| Principle | What was done |
|---|---|
| Findable | Stable IDs (`KB001`-`KB039`, `E01`-`E30`, `source_id`). Every file is listed in `docs/FILE_GUIDE.md`. |
| Accessible | Plain CSV and JSON, readable without special software. |
| Interoperable | Documented columns (`data/processed/README.md`, this datasheet). Labels and topics use fixed lists. Sources are referenced by `source_id` and page. |
| Reusable | Origin is recorded (`synthetic`). The split seed (42) and sampling seed (7) are recorded. Scripts rebuild the splits and rerun the checks. Gap: no licence yet. Suggested improvement from Agent 3: add a `local_filename` column to the source registry. |

## Kenya Data Protection Act, 2019

- No personal data was collected or used to build the datasets. Every question is synthetic and labelled as such.
- The chatbot's log (`eval/logs/chat_log.csv`) stores no user ID, IP address or session. Phone numbers and e-mails typed into a question are masked before saving. The log is kept out of git. The web page tells users not to type personal details (`app/chat_app.py`).
- If the chatbot were ever used with real people, the questions they type would be personal health data. That would need a lawful basis, consent, a data protection impact assessment and secure storage under the Act. None of this has been done, because this is a prototype.
