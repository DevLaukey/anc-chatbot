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


DATASET = HERE / "questions_dataset.csv"


def load_dataset() -> pd.DataFrame:
    """questions_dataset.csv as strings, with a `_norm` column (normalised question)."""
    df = pd.read_csv(DATASET, dtype=str, keep_default_na=False)
    assert list(df.columns) == COLUMNS, df.columns
    df["_norm"] = df["question"].map(normalise)
    return df


def label_conflicts(df: pd.DataFrame) -> list[str]:
    """Normalised questions that appear with more than one label."""
    conflicts = df.groupby("_norm")["label"].nunique()
    return list(conflicts[conflicts > 1].index)


def deduplicate(df: pd.DataFrame) -> pd.DataFrame:
    """Keep the first row of each normalised question."""
    return df.drop_duplicates("_norm").reset_index(drop=True)


def split(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Two-stage stratified split: 70% train, then the 30% rest halved into val and test."""
    train, rest = train_test_split(df, test_size=0.30, stratify=df["label"], random_state=SEED)
    val, test = train_test_split(rest, test_size=0.50, stratify=rest["label"], random_state=SEED)
    return train, val, test


def check_no_leakage(train: pd.DataFrame, val: pd.DataFrame, test: pd.DataFrame) -> None:
    """No normalised question may appear in more than one split."""
    sets = {name: set(part["_norm"]) for name, part in [("train", train), ("val", val), ("test", test)]}
    assert not (sets["train"] & sets["val"]), "train/val overlap"
    assert not (sets["train"] & sets["test"]), "train/test overlap"
    assert not (sets["val"] & sets["test"]), "val/test overlap"


def main() -> None:
    df = load_dataset()

    # 1. Deduplicate the full dataset before splitting.
    conflicts = label_conflicts(df)
    if conflicts:
        raise SystemExit(f"Same question with different labels: {conflicts}")
    n_before = len(df)
    df = deduplicate(df)
    print(f"Rows before dedup: {n_before}; after dedup: {len(df)}")
    if len(df) != n_before:
        df[COLUMNS].to_csv(DATASET, index=False, encoding="utf-8")
        print("questions_dataset.csv rewritten without duplicates")

    # 2. Two-stage stratified split.
    train, val, test = split(df)

    # 3. Leakage check.
    check_no_leakage(train, val, test)
    print("Leakage check passed: no exact (normalised) duplicates across splits")

    for name, part in [("train", train), ("val", val), ("test", test)]:
        part[COLUMNS].to_csv(HERE / f"{name}.csv", index=False, encoding="utf-8")
        print(f"\n{name}.csv: {len(part)} rows")
        print(pd.crosstab(part["label"], part["language"], margins=True).to_string())


if __name__ == "__main__":
    main()
