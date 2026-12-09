# Step log

Every step taken to build this prototype, in order. Each entry says what was done, by which agent, why, which standard was applied, and which files changed.

## Step 0. Project setup (Orchestrator, 2026-12-09)

- **What:** Created the folder structure from the project brief (section 6), initialised a git repository, and saved the full brief as `docs/PROJECT_BRIEF.md` so every agent works from the same instructions.
- **Why:** A fixed structure lets each agent write only to its own folders, and a shared brief prevents agents from drifting from the scope.
- **Environment checked:** Python 3.11.3, scikit-learn 1.8.0, pandas 2.2.3, pypdf 6.19.0, pytest 9.1.1, streamlit 1.67.0. Internet access works (WHO GHO API returned HTTP 200). No `ANTHROPIC_API_KEY` is set, so the LLM layer can only be exercised in `--offline` mode until Victor adds a key.
- **LLM choice:** The answer-generation layer uses the Anthropic Python SDK (`anthropic`), model `claude-opus-5-5`, key read from the `ANTHROPIC_API_KEY` environment variable.
- **Files changed:** all folders created; `docs/PROJECT_BRIEF.md`, `docs/STEPS.md`.
