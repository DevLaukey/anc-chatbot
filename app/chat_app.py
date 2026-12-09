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
import time
from pathlib import Path

# Make the project root importable when Streamlit runs this file directly.
ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import streamlit as st  # noqa: E402

from app.language import detect_language  # noqa: E402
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
# Shown in the typing bubble while the answer is prepared.
THINKING = {"en": "Looking in the guidance", "sw": "Natafuta kwenye mwongozo", "sheng": "Nacheki kwa guidance"}
TYPE_DELAY = 0.025  # seconds per word when an answer types itself out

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
.anc-typing {display: inline-flex; align-items: center; gap: 0.45rem; color: #666;
             background: #f1f3f6; border-radius: 16px; padding: 0.45rem 0.9rem;}
.anc-dots span {display: inline-block; width: 7px; height: 7px; margin: 0 2px; border-radius: 50%;
                background: #8a94a6; animation: anc-bounce 1.2s infinite ease-in-out both;}
.anc-dots span:nth-child(1) {animation-delay: -0.32s;}
.anc-dots span:nth-child(2) {animation-delay: -0.16s;}
@keyframes anc-bounce {0%, 80%, 100% {transform: scale(0.5); opacity: 0.4;}
                       40% {transform: scale(1); opacity: 1;}}
</style>
"""


def as_markdown(text: str) -> str:
    """Keep single line breaks when Streamlit renders markdown."""
    return text.replace("\n", "  \n")


def typing_bubble(lang: str) -> str:
    text = THINKING.get(lang, THINKING["en"])
    return (f"<div class='anc-typing'>{text}<span class='anc-dots'>"
            "<span></span><span></span><span></span></span></div>")


def type_out(text: str) -> None:
    """Show the answer word by word, so the reply visibly arrives."""
    box, shown = st.empty(), ""
    for word in text.split(" "):
        shown = f"{shown} {word}" if shown else word
        box.markdown(as_markdown(shown) + " ▌")
        time.sleep(TYPE_DELAY)
    box.markdown(as_markdown(text))


def show_reply(result: dict, show_details: bool, animate: bool = False) -> None:
    lang = result.get("language") or "en"
    body = result.get("body") or result["answer"]
    path = result["path"]

    if path in {"rule_emergency", "classifier_emergency"}:
        st.error(as_markdown(body), icon="🚨")  # never delayed
    elif path in {"refusal", "no_info"}:
        st.info(as_markdown(body), icon="🩺")
    elif animate:
        type_out(body)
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
    # Show the question at once, then a moving "typing" bubble while the
    # pipeline (and Claude, if on) works, then let the answer type itself out.
    with st.chat_message("user", avatar="🙂"):
        st.write(q)
    with st.chat_message("assistant", avatar="🤰"):
        waiting = st.empty()
        waiting.markdown(typing_bubble(detect_language(q)), unsafe_allow_html=True)
        result = answer(q, offline=not use_ai, version=version)
        waiting.empty()
        show_reply(result, show_details, animate=True)
    st.session_state.history.append({"question": q, "result": result})
    st.rerun()
