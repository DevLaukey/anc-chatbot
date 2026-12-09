"""Layer 3: TF-IDF retrieval over the validated knowledge base (Agent 5: Chatbot).

Only entries with a non-empty ``last_verified`` (i.e. PASS from Agent 3,
data/validation/validation_report.md) are loaded. Returns the top 3 entries
whose cosine similarity is at least ``MIN_SIMILARITY``.

The KB is in English. To let Swahili / Sheng questions find the right entries,
the query is expanded with English equivalents from a small glossary
(``QUERY_GLOSSARY``). The glossary is AGENT-WRITTEN (not from an official
source; approved by Victor, 2026-12-09); it only affects which entries are
retrieved, never the text shown to the user.
"""

from __future__ import annotations

import json
import re
from functools import lru_cache
from pathlib import Path

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

ROOT = Path(__file__).resolve().parent.parent
KB_PATH = ROOT / "data" / "processed" / "knowledge_base.json"

TOP_K = 3
# Minimum cosine similarity for an entry to count as relevant. Chosen by hand
# on the general_info questions in data/processed/questions_dataset.csv versus
# out-of-scope ones (see docs/STEPS.md Step 5); below this the pipeline says it
# has no information instead of guessing.
MIN_SIMILARITY = 0.12

# AGENT-WRITTEN Swahili/Sheng -> English query expansion (retrieval only).
QUERY_GLOSSARY: dict[str, str] = {
    "kichefuchefu": "nausea",
    "kutapika": "vomiting",
    "natapika": "vomiting",
    "kutapika ya mimba": "vomiting pregnancy",
    "morning sickness": "nausea vomiting morning",
    "mimba": "pregnancy",
    "ujauzito": "pregnancy",
    "mjamzito": "pregnant",
    "preggy": "pregnant",
    "kliniki": "clinic antenatal visit",
    "clinic": "clinic antenatal visit",
    "ziara": "visits",
    "visit": "visits",
    "ngapi": "how many",
    "sukuma wiki": "sukuma wiki kales green leafy vegetables iron",
    "managu": "managu green leafy vegetables iron",
    "omena": "omena sardines fish calcium",
    "wiki": "weeks",
    "vyakula": "foods diet",
    "chakula": "food diet",
    "msosi": "food meals",
    "food": "foods diet",
    "milo": "meals",
    "madini ya chuma": "iron",
    "chuma": "iron",
    "tangawizi": "ginger",
    "chai": "tea",
    "kahawa": "coffee caffeine",
    "dalili za hatari": "danger signs",
    "danger signs": "danger signs",
    "dharura": "emergency",
    "namba ya simu": "helpline number",
    "wizara ya afya": "ministry of health helpline",
    "kadi": "card booklet",
    "mpango wa kujifungua": "birth plan",
    "kujifungua": "birth delivery",
    "shirika la afya duniani": "WHO",
    "maziwa": "milk calcium",
    "samaki": "fish",
    "mboga": "vegetables",
    "matunda": "fruits",
    "huisha lini": "go away later",
    "kawaida": "common",
}

STOP_TOKENS = r"(?u)\b\w\w+\b"


def load_verified_kb(path: Path = KB_PATH) -> list[dict]:
    """Load KB entries that passed validation (non-empty last_verified)."""
    with open(path, encoding="utf-8") as f:
        entries = json.load(f)
    return [e for e in entries if str(e.get("last_verified") or "").strip()]


def expand_query(question: str) -> str:
    q = (question or "").lower()
    extra = []
    # Longest phrases first; a matched phrase is removed so that e.g. "sukuma wiki"
    # is not also read as "wiki" (= weeks).
    for sw in sorted(QUERY_GLOSSARY, key=len, reverse=True):
        pat = r"\b" + re.escape(sw) + r"\b"
        if re.search(pat, q):
            extra.append(QUERY_GLOSSARY[sw])
            q = re.sub(pat, " ", q)
    return question + " " + " ".join(extra)


class Retriever:
    def __init__(self, entries: list[dict] | None = None):
        self.entries = entries if entries is not None else load_verified_kb()
        docs = [f"{e['title']} {e['title']} {e['content']}" for e in self.entries]
        # Word n-grams capture topic words; character n-grams tolerate
        # misspellings and word forms (e.g. "vomit"/"vomiting").
        self.word_vec = TfidfVectorizer(
            ngram_range=(1, 2), stop_words="english", sublinear_tf=True, token_pattern=STOP_TOKENS
        )
        self.char_vec = TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), sublinear_tf=True)
        self._w = self.word_vec.fit_transform(docs)
        self._c = self.char_vec.fit_transform(docs)

    def search(self, question: str, top_k: int = TOP_K, min_similarity: float = MIN_SIMILARITY) -> list[dict]:
        """Return up to ``top_k`` entries as dicts with ``entry`` and ``score``."""
        q = expand_query(question)
        sim_w = cosine_similarity(self.word_vec.transform([q]), self._w)[0]
        sim_c = cosine_similarity(self.char_vec.transform([q]), self._c)[0]
        # Equal-weight blend; the word score is what mostly separates topics.
        scores = 0.6 * sim_w + 0.4 * sim_c
        order = scores.argsort()[::-1][:top_k]
        return [
            {"entry": self.entries[i], "score": round(float(scores[i]), 4)}
            for i in order
            if scores[i] >= min_similarity
        ]


@lru_cache(maxsize=1)
def get_retriever() -> Retriever:
    return Retriever()


def retrieve(question: str, top_k: int = TOP_K, min_similarity: float = MIN_SIMILARITY) -> tuple[list[str], list[float], list[dict]]:
    """Convenience wrapper: (ids, scores, entries)."""
    hits = get_retriever().search(question, top_k=top_k, min_similarity=min_similarity)
    return [h["entry"]["id"] for h in hits], [h["score"] for h in hits], [h["entry"] for h in hits]
