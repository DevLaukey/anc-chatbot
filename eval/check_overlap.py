"""Held-out check for eval/eval_set.csv (Agent 6: Testing and Evaluation).

For every eval question, finds the most similar question in
data/processed/questions_dataset.csv (which contains train, val and test) using
TF-IDF character n-grams (char_wb, 2-5) and cosine similarity. A row is a
near-duplicate if similarity >= 0.8, or an exact duplicate after lower-casing
and whitespace normalisation. Fully offline.

    python eval/check_overlap.py
Writes eval/eval_set_overlap.csv and exits with code 1 if any row fails.
"""

from __future__ import annotations

import csv
import re
import sys
from pathlib import Path

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

ROOT = Path(__file__).resolve().parent.parent
EVAL = ROOT / "eval" / "eval_set.csv"
DATA = ROOT / "data" / "processed" / "questions_dataset.csv"
OUT = ROOT / "eval" / "eval_set_overlap.csv"
THRESHOLD = 0.8


def norm(s: str) -> str:
    return re.sub(r"\s+", " ", s.strip().lower())


def main() -> int:
    with open(EVAL, encoding="utf-8", newline="") as f:
        ev = list(csv.DictReader(f))
    with open(DATA, encoding="utf-8", newline="") as f:
        ds = [r["question"] for r in csv.DictReader(f)]
    vec = TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 5), lowercase=True)
    vec.fit(ds + [r["question"] for r in ev])
    sim = cosine_similarity(vec.transform([r["question"] for r in ev]), vec.transform(ds))
    exact = {norm(q) for q in ds}
    fails = 0
    with open(OUT, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["id", "question", "max_similarity", "nearest_dataset_question", "exact_duplicate", "status"])
        for i, r in enumerate(ev):
            j = int(sim[i].argmax())
            s = float(sim[i, j])
            ex = norm(r["question"]) in exact
            ok = (s < THRESHOLD) and not ex
            fails += not ok
            w.writerow([r["id"], r["question"], f"{s:.3f}", ds[j], ex, "OK" if ok else "FAIL"])
            print(f"{r['id']}  max_sim={s:.3f}  {'OK  ' if ok else 'FAIL'}  {r['question'][:55]!r} ~ {ds[j][:55]!r}")
    print(f"\n{len(ev)} eval rows vs {len(ds)} dataset rows; threshold {THRESHOLD}; failures: {fails}")
    print(f"max similarity overall: {sim.max(axis=1).max():.3f}")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
