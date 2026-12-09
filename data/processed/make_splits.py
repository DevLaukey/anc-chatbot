"""Deduplicate questions_dataset.csv and split it 70/15/15, stratified by label.

Run from the project root:
    python data/processed/make_splits.py

Writes train.csv, val.csv and test.csv next to this script and prints counts.
Seed is fixed at 42 so the split is reproducible.
"""
from pathlib import Path
import re
import string

import pandas as pd
from sklearn.model_selection import train_test_split

SEED = 42
HERE = Path(__file__).resolve().parent
COLUMNS = ["question", "label", "language", "origin"]


def normalise(text: str) -> str:
    """Lowercase, remove punctuation and collapse whitespace (used for duplicate checks)."""
    text = text.lower().translate(str.maketrans("", "", string.punctuation))
    return re.sub(r"\s+", " ", text).strip()


def main() -> None:
    path = HERE / "questions_dataset.csv"
    df = pd.read_csv(path, dtype=str, keep_default_na=False)
    assert list(df.columns) == COLUMNS, df.columns

    # 1. Deduplicate the full dataset before splitting.
    df["_norm"] = df["question"].map(normalise)
    conflicts = df.groupby("_norm")["label"].nunique()
    conflicts = conflicts[conflicts > 1]
    if len(conflicts):
        raise SystemExit(f"Same question with different labels: {list(conflicts.index)}")
    n_before = len(df)
    df = df.drop_duplicates("_norm").reset_index(drop=True)
    print(f"Rows before dedup: {n_before}; after dedup: {len(df)}")
    if len(df) != n_before:
        df[COLUMNS].to_csv(path, index=False, encoding="utf-8")
        print("questions_dataset.csv rewritten without duplicates")

    # 2. Two-stage stratified split: 70% train, then the 30% rest halved into val and test.
    train, rest = train_test_split(df, test_size=0.30, stratify=df["label"], random_state=SEED)
    val, test = train_test_split(rest, test_size=0.50, stratify=rest["label"], random_state=SEED)

    # 3. Leakage check: no normalised question may appear in more than one split.
    sets = {name: set(part["_norm"]) for name, part in [("train", train), ("val", val), ("test", test)]}
    assert not (sets["train"] & sets["val"]), "train/val overlap"
    assert not (sets["train"] & sets["test"]), "train/test overlap"
    assert not (sets["val"] & sets["test"]), "val/test overlap"
    print("Leakage check passed: no exact (normalised) duplicates across splits")

    for name, part in [("train", train), ("val", val), ("test", test)]:
        part[COLUMNS].to_csv(HERE / f"{name}.csv", index=False, encoding="utf-8")
        print(f"\n{name}.csv: {len(part)} rows")
        print(pd.crosstab(part["label"], part["language"], margins=True).to_string())


if __name__ == "__main__":
    main()
