# data/processed

Made by Agent 2 (Data Compilation) on 2026-12-09 from `research/research_notes.md`. Nothing here is real patient data. No personal data is collected or stored (Kenya Data Protection Act, 2019).

## knowledge_base.json

The facts the chatbot is allowed to use. A JSON list of 39 entries: 9 on nausea and vomiting, 8 on the ANC contact schedule, 11 on nutrition and supplements, 11 on danger signs. 22 entries are Kenya-specific and 17 are global (WHO).

| Field | Meaning |
|---|---|
| `id` | Entry ID, `KB001` to `KB039`. |
| `topic` | One of `nausea_vomiting`, `anc_schedule`, `nutrition_supplements`, `danger_signs`. |
| `title` | Short heading. |
| `content` | Plain-language paraphrase of the source, under 80 words. No medication names or doses. |
| `source_id` | Matches a row in `data/sources/source_registry.csv`. |
| `source_section` | Section and page in the source, so anyone can check it. |
| `country_scope` | `global` (WHO) or `Kenya` (Kenya MOH or other Kenyan government source). |
| `last_verified` | Empty here. Agent 3 (Validation) fills in the date for entries that PASS; only those enter the final KB. |

**How it was produced:** Each entry paraphrases one recommendation from the research notes. Where WHO and Kenya differ (8 contacts vs 4 visits), both are recorded as separate entries and the conflict is left for Agent 3 to log in `data/validation/conflicts.md`.

## questions_dataset.csv

355 example questions used to train and test the triage classifier.

| Column | Meaning |
|---|---|
| `question` | The question text. |
| `label` | What the chatbot should do: `general_info` (answer from the KB), `emergency` (urgent-care message), `diagnosis_request`, `medication_dosing`, `out_of_scope` (all three: refuse and refer to a health worker). |
| `language` | `en` English, `sw` Swahili, `sheng` Sheng. |
| `origin` | `synthetic` for every row. All questions were written by the agent; none come from real users. |

Counts by label and language:

| label | en | sw | sheng | total |
|---|---|---|---|---|
| general_info | 80 | 20 | 10 | 110 |
| emergency | 56 | 16 | 8 | 80 |
| diagnosis_request | 40 | 10 | 5 | 55 |
| medication_dosing | 41 | 12 | 5 | 58 |
| out_of_scope | 39 | 8 | 5 | 52 |
| **total** | 256 | 66 | 33 | 355 |

Emergency questions are based only on the danger-sign list in the research notes (WHO PCPNC 2015 and Kenya MOH 2011). The Swahili and Sheng wording is written by the agent, not taken from an official source, and was reviewed and approved by Victor (project owner) on 2026-12-09.

**Correction after validation (2026-12-09):** rows 328, 345 and 349 were relabelled from `out_of_scope` to `medication_dosing` because each asks about a medicine (Agent 3 found row 349; 328 and 345 were changed for consistency).

## train.csv, val.csv, test.csv

Same columns as `questions_dataset.csv`. Produced by `make_splits.py`:

1. Removes duplicate questions (compared after lowercasing and removing punctuation). Stops if the same question has two different labels.
2. Splits 70 / 15 / 15, stratified by label, **random seed 42**.
3. Checks that no question appears in more than one split.

| File | Rows | general_info | emergency | diagnosis_request | medication_dosing | out_of_scope |
|---|---|---|---|---|---|---|
| train.csv | 248 | 77 | 56 | 38 | 41 | 36 |
| val.csv | 53 | 16 | 12 | 8 | 9 | 8 |
| test.csv | 54 | 17 | 12 | 9 | 8 | 8 |

To rebuild the splits: `python data/processed/make_splits.py` (from the project root).

## make_splits.py

The script described above. It rewrites `questions_dataset.csv` only if it finds duplicates.
