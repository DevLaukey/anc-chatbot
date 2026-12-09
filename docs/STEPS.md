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
