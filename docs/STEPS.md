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
