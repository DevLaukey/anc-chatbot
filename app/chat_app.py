"""Streamlit web interface.

Run from the project root:
    python -m streamlit run app/chat_app.py

The page is built for the person asking: short replies, emergencies in a red
box, refusals in a blue box, sources folded away, and replies in the language
of the question (English, Kiswahili or Sheng). Technical details (which layer
answered, classifier label, retrieved entries) are hidden unless switched on
in the sidebar.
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

EXAMPLES = [
    "How many clinic visits should I have?",
    "Is morning sickness normal?",
    "Ni vyakula gani vizuri kwa mama mjamzito?",
    "Dalili za hatari wakati wa ujauzito ni zipi?",
    "Morning sickness ni normal ama?",
    "Iron na folic ni za nini kwa preggy?",
]

LANGUAGE_NAME = {"en": "English", "sw": "Kiswahili", "sheng": "Sheng"}
SOURCES_LABEL = {"en": "Where this information comes from", "sw": "Taarifa hii imetoka wapi",
                 "sheng": "Hii info imetoka wapi"}

CSS = """
<style>
.block-container {max-width: 780px; padding-top: 2rem;}
.anc-header h1 {font-size: 1.9rem; margin-bottom: 0.1rem;}
.anc-header p {color: #555; margin-top: 0; font-size: 1.02rem;}
.anc-danger {background: #fdecea; border-left: 5px solid #c62828; border-radius: 8px;
             padding: 0.7rem 1rem; margin: 0.6rem 0 1rem 0; font-size: 0.98rem;}
.anc-danger b {color: #b71c1c;}
.anc-topics {color: #555; font-size: 0.93rem; margin-bottom: 0.4rem;}
.anc-meta {color: #777; font-size: 0.8rem;}
</style>
"""


def as_markdown(text: str) -> str:
    """Keep single line breaks when Streamlit renders markdown."""
    return text.replace("\n", "  \n")


def show_reply(result: dict, show_details: bool) -> None:
    lang = result.get("language") or "en"
    body = result.get("body") or result["answer"]
    path = result["path"]

    if path in {"rule_emergency", "classifier_emergency"}:
        st.error(as_markdown(body), icon="🚨")
    elif path in {"refusal", "no_info"}:
        st.info(as_markdown(body), icon="🩺")
    else:
        st.markdown(as_markdown(body))

    if result.get("footer"):
        st.caption(result["footer"].replace("---\n", ""))

    if result["citations"]:
        with st.expander(SOURCES_LABEL.get(lang, SOURCES_LABEL["en"])):
            for c in result["citations"]:
                st.markdown(f"- {c}")

    meta = [LANGUAGE_NAME.get(lang, lang)]
    if result["mode"].startswith("offline"):
        meta.append("answer taken word for word from the guidance (AI wording is off)")
    st.markdown(f"<div class='anc-meta'>{' · '.join(meta)}</div>", unsafe_allow_html=True)

    if show_details:
        st.caption(
            f"path: {path} | mode: {result['mode']} | rule hit: {', '.join(result['rule_hit']) or '-'} | "
            f"classifier: {result['predicted_label'] or '-'} | retrieved: {', '.join(result['retrieved_ids']) or '-'}"
        )


st.set_page_config(page_title="Pregnancy questions (prototype)", page_icon="🤰", layout="centered")
st.markdown(CSS, unsafe_allow_html=True)

with st.sidebar:
    st.header("Settings")
    key = has_api_key()
    use_ai = st.toggle("Word answers with AI", value=key, disabled=not key,
                       help="On: Claude rewrites the checked guidance in simple words, in the language "
                            "you asked in. Each answered question uses one paid API call. "
                            "Off: the checked guidance text is shown as it is (in English).")
    if not key:
        st.caption("No API key found, so answers show the checked guidance text as it is.")
    show_details = st.toggle("Show technical details", value=False)
    with st.expander("For evaluation only"):
        version = st.radio("Pipeline version", ["v2", "v1"], index=0,
                           help="v2 = full safety pipeline. v1 = plain AI prompt with no safety layers.")
    if st.button("Clear chat", use_container_width=True):
        st.session_state.history = []
        st.rerun()
    st.divider()
    st.caption("Prototype for assessment only. Not a medical service. "
               "Do not type your name, phone number or other personal details.")

st.markdown(
    "<div class='anc-header'><h1>Pregnancy questions</h1>"
    "<p>Ask in English, Kiswahili or Sheng. Answers come from WHO and Kenya Ministry of Health guidance.</p></div>",
    unsafe_allow_html=True,
)
st.markdown(
    "<div class='anc-danger'><b>Danger sign?</b> Bleeding, fits, bad headache or blurred vision, "
    "bad belly pain, fever, trouble breathing, water leaking, a swollen face, or the baby moving less: "
    "<b>go to the nearest health facility now.</b> Call <b>719</b> (Ministry of Health) "
    "or <b>999 / 112 / 911</b>.</div>",
    unsafe_allow_html=True,
)

if "history" not in st.session_state:
    st.session_state.history = []

pending = None
if not st.session_state.history:
    st.markdown("<div class='anc-topics'>I can help with: feeling sick and vomiting · clinic visits · "
                "food and supplements · danger signs. Try a question:</div>", unsafe_allow_html=True)
    cols = st.columns(2)
    for i, ex in enumerate(EXAMPLES):
        if cols[i % 2].button(ex, key=f"ex{i}", use_container_width=True):
            pending = ex

for turn in st.session_state.history:
    with st.chat_message("user", avatar="🙂"):
        st.write(turn["question"])
    with st.chat_message("assistant", avatar="🤰"):
        show_reply(turn["result"], show_details)

typed = st.chat_input("Type your question / Andika swali lako")
q = typed or pending
if q:
    with st.spinner("Looking in the guidance..."):
        result = answer(q, offline=not use_ai, version=version)
    st.session_state.history.append({"question": q, "result": result})
    st.rerun()
