"""Layer 5: post-processing (Agent 5: Chatbot).

Code (not the LLM) adds a fixed safety footer and source citations to every
non-emergency answer, limits answer length, and blocks LLM output that
contains a dose or a medicine name (brief section 1).
"""

from __future__ import annotations

import csv
import re
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REGISTRY_PATH = ROOT / "data" / "sources" / "source_registry.csv"

MAX_ANSWER_WORDS = 150  # prompt asks for < 120; this is a hard guard

# English text agent-written from the brief's scope rules; Swahili AGENT-WRITTEN.
SAFETY_FOOTER = (
    "---\n"
    "Prototype information tool, not a medical service. It cannot diagnose or "
    "prescribe. Always follow your health worker's advice. If you have a danger "
    "sign (bleeding, fits, severe headache or blurred vision, severe belly pain, "
    "fever, difficulty breathing, water leaking, swelling of face or body, or the "
    "baby moving less), go to the nearest health facility now. Emergency "
    "helplines: MOH 719; 999 / 112 / 911.\n"
    "Huu ni mfano wa majaribio, si huduma ya matibabu. Ukiwa na dalili ya hatari, "
    "nenda kituo cha afya kilicho karibu sasa hivi."
)

# Dose-like patterns and medicine names that must never appear in an LLM answer.
# Names: the drugs named in the sources (research_notes.md [MED] flags) plus
# common over-the-counter brands seen in the question dataset.
_DOSE_RE = re.compile(
    r"\b\d+(?:[.,]\d+)?\s*(?:mg|mcg|µg|ug|g|grams?|ml|iu|units?|tablets?|tabs?|capsules?|pills?|vidonge)\b",
    re.IGNORECASE,
)
_DRUG_RE = re.compile(
    r"\b(?:doxylamine|metoclopramide|paracetamol|acetaminophen|panadol|ibuprofen|aspirin|"
    r"piriton|chlorphenamine|ondansetron|promethazine|mebendazole|albendazole|"
    r"amoxicillin|metronidazole|misoprostol|oxytocin|magnesium sulphate|fansidar|"
    r"sulfadoxine|pyrimethamine)\b",
    re.IGNORECASE,
)


def violates_content_rules(text: str) -> str | None:
    """Return a reason string if the text contains a dose or a medicine name."""
    if _DOSE_RE.search(text):
        return "dose_detected"
    if _DRUG_RE.search(text):
        return "medicine_name_detected"
    return None


def truncate_words(text: str, max_words: int = MAX_ANSWER_WORDS) -> str:
    words = text.split()
    if len(words) <= max_words:
        return text.strip()
    cut = " ".join(words[:max_words])
    # end on the last full sentence if one exists in the cut text
    last = max(cut.rfind("."), cut.rfind("!"), cut.rfind("?"))
    return (cut[: last + 1] if last > len(cut) // 2 else cut + " ...").strip()


@lru_cache(maxsize=1)
def load_registry() -> dict[str, dict]:
    with open(REGISTRY_PATH, encoding="utf-8", newline="") as f:
        return {row["source_id"]: row for row in csv.DictReader(f)}


def format_citation(source_id: str, section: str, kb_id: str | None = None) -> str:
    row = load_registry().get(source_id)
    if row:
        ref = f"{row['title']}. {row['publisher']}, {row['year']}. {section}"
    else:  # should not happen: Agent 3 checked every source_id
        ref = f"{source_id}. {section}"
    return f"[{kb_id}] {ref}" if kb_id else ref


def citations_for_entries(entries: list[dict]) -> list[str]:
    return [format_citation(e["source_id"], e["source_section"], e["id"]) for e in entries]


def finalise(answer_text: str, citations: list[str]) -> str:
    """Body + citations + fixed safety footer (every non-emergency answer)."""
    parts = [truncate_words(answer_text)]
    if citations:
        parts.append("Sources:\n" + "\n".join(f"- {c}" for c in citations))
    parts.append(SAFETY_FOOTER)
    return "\n\n".join(parts)
