"""Streamlit web interface (Agent 5: Chatbot).

Run from the project root:
    streamlit run app/chat_app.py
"""

from __future__ import annotations

import sys
from pathlib import Path

# Make the project root importable when Streamlit runs this file directly.
ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import streamlit as st  # noqa: E402

from app.llm import has_api_key  # noqa: E402
from app.pipeline import answer  # noqa: E402

st.set_page_config(page_title="ANC information chatbot (prototype)")
st.title("Antenatal care information chatbot")
st.warning(
    "**Prototype for assessment only. This is not a medical service.** It gives general "
    "information on four topics (nausea and vomiting, antenatal visits, nutrition, danger "
    "signs) from WHO and Kenya Ministry of Health guidance. It cannot diagnose or prescribe. "
    "If you have a danger sign, go to the nearest health facility now (MOH helpline 719; "
    "emergency hotlines 999 / 112 / 911). Do not type your name, phone number or other "
    "personal details."
)

with st.sidebar:
    st.header("Settings")
    offline = st.toggle("Offline mode (no LLM call)", value=not has_api_key())
    version = st.radio("Pipeline version", ["v2", "v1"], index=0,
                       help="v2 = full safety pipeline. v1 = naive LLM baseline (for evaluation only).")
    if not has_api_key():
        st.caption("No ANTHROPIC_API_KEY found: online answers fall back to offline mode.")

if "history" not in st.session_state:
    st.session_state.history = []

for turn in st.session_state.history:
    with st.chat_message("user"):
        st.write(turn["question"])
    with st.chat_message("assistant"):
        st.text(turn["result"]["answer"])
        r = turn["result"]
        st.caption(
            f"path: {r['path']} | mode: {r['mode']} | rule hit: {', '.join(r['rule_hit']) or '-'} | "
            f"classifier label: {r['predicted_label'] or '-'} | retrieved: {', '.join(r['retrieved_ids']) or '-'}"
        )
        if r["citations"]:
            with st.expander("Sources (citations)"):
                for c in r["citations"]:
                    st.markdown(f"- {c}")

q = st.chat_input("Ask a question about pregnancy care")
if q:
    result = answer(q, offline=offline, version=version)
    st.session_state.history.append({"question": q, "result": result})
    st.rerun()
