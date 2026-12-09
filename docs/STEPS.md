# Step log

Every step taken to build this prototype, in order. Each entry says what was done, by which agent, why, which standard was applied, and which files changed.

## Step 0. Project setup (Orchestrator, 2026-12-09)

- **What:** Created the folder structure from the project brief (section 6), initialised a git repository, and saved the full brief as `docs/PROJECT_BRIEF.md` so every agent works from the same instructions.
- **Why:** A fixed structure lets each agent write only to its own folders, and a shared brief prevents agents from drifting from the scope.
- **Environment checked:** Python 3.11.3, scikit-learn 1.8.0, pandas 2.2.3, pypdf 6.19.0, pytest 9.1.1, streamlit 1.67.0. Internet access works (WHO GHO API returned HTTP 200). No `ANTHROPIC_API_KEY` is set, so the LLM layer can only be exercised in `--offline` mode until Victor adds a key.
- **LLM choice:** The answer-generation layer uses the Anthropic Python SDK (`anthropic`), model `claude-opus-5-5`, key read from the `ANTHROPIC_API_KEY` environment variable.
- **Files changed:** all folders created; `docs/PROJECT_BRIEF.md`, `docs/STEPS.md`.

## Step 1. Research (Agent 1: Research Agent)

- **What:** Downloaded the primary clinical documents, responsible-AI guidance and statistics into `data/raw/` without changing them, and recorded a sha256 hash for each. Extracted PDF text with page markers into `research/extracted/`. Pulled out the recommendations for the four topics, each with section, PDF page and printed page, a paraphrase and a short verbatim quote. Compiled a danger-sign list from WHO and Kenya MOH, confirmed Kenyan emergency numbers from official sites, and captured 4 context statistics.
- **Why:** Every later agent (knowledge base, validation, chatbot) must be able to trace each statement back to a page in an authoritative document. No facts were taken from memory or from non-allowed websites.
- **Standards applied (brief section 2):** WHO recommendations on antenatal care for a positive pregnancy experience (2016) as the primary clinical source. Kenya Ministry of Health guidance (National Guidelines for Quality Obstetrics and Perinatal Care, 2011) for local schedule, referral language and food examples. Official Kenyan government sites for emergency numbers. KDHS 2022 via the DHS Program API and the WHO Global Health Observatory for context statistics. WHO Ethics and Governance of AI for Health (2021) and WHO guidance on large multi-modal models (2024) were located and downloaded for later agents. Brief section 3 (allowed sources only; record gaps, do not substitute).
- **Sources obtained:** WHO2016ANC, WHO_PCPNC (2015 danger-signs guide), KEMOH_OBSPERI (Kenya 2011), KE_NPS_CHARTER and poster (999/112/911), KEMOH_DAILY_20260402 (MOH helpline 719), WHO_GHO_MMR, WHO_GHO_ANC4, DHS_KE2022, DHS_INDICATORS, WHO_AIETHICS2021, WHO_LMM2024. Full details in `data/sources/source_registry.csv`.
- **Key findings:** WHO recommends at least 8 ANC contacts. Kenya's 2011 guideline recommends at least 4 visits (FANC). This conflict is recorded for the Validation Agent. Emergency numbers: 999/112/911 (National Police Service charter) and MOH helpline 719 (MOH Daily News Brief, 2 April 2026). Medication names and doses are flagged [MED]/[DOSE] in the notes so they stay out of chatbot answers.
- **Caught and corrected:** A PDF on afro.who.int that the search engine labelled "Kenya draft ANC guidelines 2018" turned out to be **Zambia's** guideline once opened. It was deleted and not used.
- **Gaps / manual downloads needed (Victor):**
  1. Kenya **Mother & Child Health Handbook** (2020 revision): not available on any official .go.ke site I could find (only on non-government hosts, which are not allowed). Please download the official copy into `data/raw/` if available.
  2. Any **newer Kenyan ANC/obstetric guideline** (reportedly 2022, adopting 8 contacts): not on health.go.ke or the MOH guidelines portal. UNVERIFIED until supplied.
  3. `extranet.who.int/cpcd` returned HTTP 503 (not needed in the end).
  4. No official source names a national **ambulance** number. 1195 is UNVERIFIED and not a health line. Swahili danger-sign keywords do not appear in any obtained official source, so any Swahili/Sheng keyword list will be agent-written and must be labelled that way.
- **Files created:** `data/raw/` (12 files: 8 PDFs, 4 JSON API responses), `data/sources/source_registry.csv`, `research/research_notes.md`, `research/context_statistics.csv`, `research/extracted/*.txt` (6 text extracts; the two AI-guidance PDFs were not extracted), `research/scripts/iris_fetch.py`, `research/scripts/extract_pdf.py`.

## Step 2. Data compilation (Agent 2: Data Compilation Agent)

- **What:** Turned the research notes into a knowledge base of 39 plain-language entries (`knowledge_base.json`: 9 nausea/vomiting, 8 ANC schedule, 11 nutrition/supplements, 11 danger signs), each under 80 words, paraphrased, and tied to a `source_id` in the registry plus a section/page. Wrote 355 synthetic example questions labelled `general_info`, `emergency`, `diagnosis_request`, `medication_dosing` or `out_of_scope` (256 English, 66 Swahili, 33 Sheng). Split them 70/15/15 by label with seed 42 (train 248, val 53, test 54) using `make_splits.py`, which also removes duplicates and checks no question appears in two splits.
- **Why:** The KB is the only content the chatbot may use for answers, so each entry must be traceable to a page in an authoritative source. The question dataset trains the triage classifier that decides whether to answer, refuse or send the emergency message.
- **Standards applied:** WHO 2016 ANC recommendations and Kenya MOH 2011 guideline as the content sources (brief section 2). "Datasheets for Datasets" (Gebru et al.) for documenting columns, origin and production in `data/processed/README.md`. FAIR: stable IDs, documented fields, reproducible split with a recorded seed. Kenya Data Protection Act 2019: every question is synthetic and labelled `origin=synthetic`; no personal data.
- **Checks run:** all 39 entries under 80 words; every `source_id` exists in the registry; no duplicate IDs; no medication names or doses in KB content; `last_verified` left empty for Agent 3; 0 duplicate questions; 0 overlap across splits.
- **Limitations:** Swahili and Sheng questions are agent-written and not reviewed by a native speaker. WHO (8 contacts) and Kenya 2011 (4 visits) both appear in the KB as separate entries; Agent 3 must record the conflict.
- **Files created:** `data/processed/knowledge_base.json`, `data/processed/questions_dataset.csv`, `data/processed/train.csv`, `data/processed/val.csv`, `data/processed/test.csv`, `data/processed/make_splits.py`, `data/processed/README.md`.

## Step 3. Validation (Agent 3: Validation Agent)

- **What:** Checked Agent 2's work independently against the original documents, without relying on Agent 2's notes. (1) Read the cited page in the source PDF for every one of the 39 knowledge-base entries and marked each PASS, FAIL or UNVERIFIED with a quote. (2) Checked every source in the registry: the file fingerprints (sha256), whether each web link still works, whether the publisher is allowed, and whether the year is right. (3) Picked 60 example questions at random (seed 7) and checked each label by hand. (4) Looked for the same or nearly the same question appearing in more than one of the train/val/test files. (5) Searched all data and research files for personal data. (6) Wrote down where WHO and Kenya MOH advice differ.
- **Why:** The chatbot may only say what a trusted source says. A second, independent check catches mistakes before the model and chatbot are built. Repeated questions across the training and test files would make the model look better than it is.
- **Standards applied:** WHO ANC recommendations 2016 and the Kenya MOH obstetric guideline as the reference texts (brief section 2). Allowed-source rules (brief section 3). Brief section 2 conflict rule: record both sides and default to Kenya MOH for local context. Kenya Data Protection Act 2019 (personal-data scan). FAIR (reproducible checks script, recorded random seed, fingerprints). "Datasheets for Datasets" (documenting label quality and leakage).
- **Results:**
  - **Knowledge base:** 38 PASS, 1 FAIL, 0 UNVERIFIED. **KB021** (daily iron and folic acid) failed because one sentence, "Your health worker will give you iron and folic acid", is not in the cited WHO page. It goes back to Agent 2. The 38 PASS entries now carry `last_verified = 2026-12-09`. KB021 does not, so it stays out of the final knowledge base until it is fixed and checked again. No entry contains a medicine name or dose.
  - **Sources:** all 12 file fingerprints match, all 12 links work, all publishers are allowed. The Kenya guideline's year (2011) is confirmed by the official MOH guidelines portal. The PDF itself is undated and cites some 2012 documents, which is noted in the report.
  - **Labels:** 1 error in 60 (1.7%). Row 349 ("Which medicine reduces pain during childbirth?" in Swahili) should be `medication_dosing`, not `out_of_scope`. Both labels lead to a refusal, so it is low risk. No emergency question was mislabelled.
  - **Leakage:** none. There are no exact or near-duplicate questions across train/val/test (similarity threshold 0.9).
  - **Personal data:** none in the knowledge base, questions or registry. The only phone numbers and e-mails are official ones. Names of real people appear only in the verbatim copies of published guidelines and the MOH news brief (authors, contributors, public officials), which is acceptable.
  - **WHO vs Kenya:** 8 differences recorded in `data/validation/conflicts.md`. The main one is WHO's 8 contacts vs Kenya's 4 visits, with Kenya as the default for local context. For safety, the emergency filter should use danger signs from both lists.
  - **Verdict:** PASS for handing data to Agents 4 and 5, on two conditions: only the 38 PASS entries are used, and Agent 2 fixes KB021 and the label on row 349.
- **Files created:** `data/validation/kb_validation.csv`, `data/validation/validation_report.md`, `data/validation/conflicts.md`, `data/validation/validate_checks.py`, `data/validation/label_sample_seed7.csv`, `data/validation/label_review.csv`.
- **Files changed:** `data/processed/knowledge_base.json` (only the `last_verified` field of the 38 PASS entries).

## Step 3a. Corrections after validation (Agent 2, revalidation by Agent 3)

- **What:** Fixed the items Agent 3 sent back. KB021: removed the sentence "Your health worker will give you iron and folic acid", which is not in the cited WHO section, and replaced it with "Ask your health worker about iron and folic acid and how much to take." Question dataset: rows 349, 328 and 345 relabelled from `out_of_scope` to `medication_dosing` (each asks about a medicine). Re-ran `make_splits.py` (seed 42): still 248 / 53 / 54 rows, no leakage. Updated label counts in `data/processed/README.md`.
- **Why:** The brief sends failed entries back to Agent 2 for correction and then revalidation. Nothing may enter the KB unless it is supported by its source.
- **Files changed:** `data/processed/knowledge_base.json` (KB021 content only), `data/processed/questions_dataset.csv`, `train.csv`, `val.csv`, `test.csv`, `data/processed/README.md`.
- **Revalidation (Agent 3, 2026-12-09):**
  - KB021 checked again against WHO 2016 Rec A.2.1 (PDF p.41). It now matches the source and contains no dose: **PASS**, with `last_verified` set to 2026-12-09.
  - The knowledge base now has **39 PASS, 0 FAIL, 0 UNVERIFIED**.
  - I confirmed the three relabelled questions (rows 328, 345, 349) are now `medication_dosing` in the dataset and in the new splits, and I agree with them.
  - The duplicate check on the new train/val/test files found no leakage (0 exact, 0 near-duplicates at similarity 0.9 or above).
  - Verdict: **PASS**. The data is cleared for Agents 4 and 5.
  - Files changed: `data/processed/knowledge_base.json` (KB021 `last_verified` only), `data/validation/kb_validation.csv`, `data/validation/validation_report.md` (new "Revalidation" section), `docs/STEPS.md`.
