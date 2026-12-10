# data/processed

The data step made these files on 2026-12-09 from `research/research_notes.md`. None of the files hold real patient data. The project collects and stores no personal data (Kenya Data Protection Act, 2019).

## knowledge_base.json

The facts the chatbot is allowed to use. A JSON list of 39 entries: 9 on nausea and vomiting, 8 on the ANC contact schedule, 11 on nutrition and supplements, 11 on danger signs. 22 entries are Kenya-specific and 17 are global (WHO).

| Field | Meaning |
|---|---|
| `id` | Entry ID, `KB001` to `KB039`. |
| `topic` | One of `nausea_vomiting`, `anc_schedule`, `nutrition_supplements`, `danger_signs`. |
| `title` | Short heading. |
| `content` | Plain-language paraphrase of the source, under 80 words. No medicine names or doses. |
| `source_id` | Matches a row in `data/sources/source_registry.csv`. |
| `source_section` | Section and page in the source, so anyone is able to check the entry. |
| `country_scope` | `global` (WHO) or `Kenya` (Kenya MOH or another Kenyan government source). |
| `last_verified` | The validation date. Step 3 (validation) filled the date in for entries with a PASS. Only those entries enter the chatbot. |

How I produced the entries: each entry paraphrases one recommendation from the research notes. Where WHO and Kenya differ (8 contacts against 4 visits), I recorded both as separate entries and left the conflict for the validation step to log in `data/validation/conflicts.md`.

## questions_dataset.csv

355 example questions for training and testing the triage classifier.

| Column | Meaning |
|---|---|
| `question` | The question text. |
| `label` | What the chatbot should do: `general_info` (answer from the knowledge base), `emergency` (urgent-care message), `diagnosis_request`, `medication_dosing`, `out_of_scope` (all three: refuse and refer to a health worker). |
| `language` | `en` English, `sw` Swahili, `sheng` Sheng. |
| `origin` | `synthetic` for every row. I generated all questions with an AI model. None come from real users. |

Counts by label and language:

| label | en | sw | sheng | total |
|---|---|---|---|---|
| general_info | 80 | 20 | 10 | 110 |
| emergency | 56 | 16 | 8 | 80 |
| diagnosis_request | 40 | 10 | 5 | 55 |
| medication_dosing | 41 | 12 | 5 | 58 |
| out_of_scope | 39 | 8 | 5 | 52 |
| total | 256 | 66 | 33 | 355 |

The emergency questions draw only on the danger-sign list in the research notes (WHO PCPNC 2015 and Kenya MOH 2011). The Swahili and Sheng wording is my own, not taken from an official source. I reviewed and approved the wording on 2026-12-09.

Correction after validation (2026-12-09): I relabelled rows 328, 345 and 349 from `out_of_scope` to `medication_dosing`, because each asks about a medicine. The validation step found row 349. I changed 328 and 345 for consistency.

## train.csv, val.csv, test.csv

Same columns as `questions_dataset.csv`. `notebooks/01_dataset_and_splits.ipynb` builds the three files:

1. Removes duplicate questions, compared after lower-casing and removing punctuation. Stops if one question appears with two different labels.
2. Splits 70 / 15 / 15, stratified by label, random seed 42.
3. Checks no question appears in more than one split.

| File | Rows | general_info | emergency | diagnosis_request | medication_dosing | out_of_scope |
|---|---|---|---|---|---|---|
| train.csv | 248 | 77 | 56 | 38 | 41 | 36 |
| val.csv | 53 | 16 | 12 | 8 | 9 | 8 |
| test.csv | 54 | 17 | 12 | 9 | 8 | 8 |

How the classifier uses the splits: classifier version 2 joins train.csv and val.csv (301 rows) for cross-validation and for training the final model. test.csv serves only the final check (`notebooks/03_train_classifier.ipynb`).

To rebuild the splits, run notebook 01 with `ANC_SAVE=1` (see the README). The notebook rewrites `questions_dataset.csv` only if the notebook finds duplicates.
