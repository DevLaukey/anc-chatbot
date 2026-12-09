"""Mechanical validation checks for Step 3 (Agent 3: Validation).

Run from the project root:
    python data/validation/validate_checks.py            # all checks
    python data/validation/validate_checks.py sha256     # one check (sha256 | leakage | personal | sample)

Checks:
  sha256   - recompute sha256 of every file in data/raw/ and compare with
             data/sources/source_registry.csv (column sha256_of_downloaded_file).
  leakage  - exact (normalised) and near-duplicate questions across
             train.csv / val.csv / test.csv. Near-duplicate = TF-IDF character
             n-gram (char_wb, 2-5) cosine similarity >= 0.9 on normalised text.
             Also confirms the three splits together equal questions_dataset.csv.
  personal - regex scan of all .txt/.csv/.json/.md files in data/ and research/
             for e-mail addresses, phone numbers, national-ID-like numbers and
             titled personal names (Dr/Prof/Mr/Mrs/Ms + Name). Official numbers
             and addresses listed in ALLOWED_* are reported separately.
  sample   - draws the label-check sample: 60 rows of questions_dataset.csv with
             pandas .sample(n=60, random_state=7), written to
             data/validation/label_sample_seed7.csv (the human/agent judgement
             is recorded in data/validation/label_review.csv).

Only reads project files; writes only label_sample_seed7.csv.
"""
import csv
import hashlib
import re
import sys
from pathlib import Path

import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "data" / "raw"
PROC = ROOT / "data" / "processed"
VAL = ROOT / "data" / "validation"

SAMPLE_SEED = 7
SAMPLE_N = 60
NEAR_DUP_THRESHOLD = 0.9

# Official numbers/addresses published in the sources (not personal data).
ALLOWED_PHONES = {"999", "112", "911", "719", "0729471414", "0732353535",
                  "+2540202221969", "2540202221969", "0202221969"}
ALLOWED_EMAILS = {"nps@nationalpolice.go.ke", "drh-head@africaonline.go.ke",
                  "bookorders@who.int", "mncah@who.int"}  # institutional addresses


def norm(s: str) -> str:
    s = str(s).lower()
    s = re.sub(r"[^\w\s]", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def check_sha256():
    print("== sha256 check ==")
    reg = list(csv.DictReader(open(ROOT / "data/sources/source_registry.csv", encoding="utf-8")))
    actual = {}
    for f in sorted(RAW.iterdir()):
        if f.is_file() and not f.name.startswith("."):
            actual[hashlib.sha256(f.read_bytes()).hexdigest()] = f.name
    ok = True
    for r in reg:
        h = r["sha256_of_downloaded_file"].strip()
        fname = actual.get(h)
        status = "MATCH" if fname else "NO MATCHING FILE"
        ok &= bool(fname)
        print(f"{r['source_id']:<24} {status:<16} {fname or ''}")
    registered = {r["sha256_of_downloaded_file"].strip() for r in reg}
    for h, fname in actual.items():
        if h not in registered:
            ok = False
            print(f"UNREGISTERED FILE in data/raw: {fname}")
    print("sha256 result:", "PASS" if ok else "FAIL")
    return ok


def check_leakage():
    print("== leakage check ==")
    splits = {n: pd.read_csv(PROC / f"{n}.csv") for n in ("train", "val", "test")}
    full = pd.read_csv(PROC / "questions_dataset.csv")
    rows = []
    for n, df in splits.items():
        for q, lab in zip(df["question"], df["label"]):
            rows.append((n, q, lab, norm(q)))
    # completeness
    union = sorted(norm(q) for _, q, _, _ in rows)
    full_n = sorted(norm(q) for q in full["question"])
    print(f"rows: train={len(splits['train'])} val={len(splits['val'])} test={len(splits['test'])} "
          f"total={len(rows)}; questions_dataset={len(full)}; splits == dataset: {union == full_n}")
    # within-dataset exact dups
    dups = full["question"].map(norm).duplicated(keep=False)
    print(f"exact duplicates inside questions_dataset (normalised): {int(dups.sum())}")
    # exact cross-split
    exact = []
    for i in range(len(rows)):
        for j in range(i + 1, len(rows)):
            if rows[i][0] != rows[j][0] and rows[i][3] == rows[j][3]:
                exact.append((rows[i], rows[j]))
    print(f"exact cross-split duplicates: {len(exact)}")
    # near-duplicates
    texts = [r[3] for r in rows]
    vec = TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 5)).fit(texts)
    sim = cosine_similarity(vec.transform(texts))
    near = []
    for i in range(len(rows)):
        for j in range(i + 1, len(rows)):
            if rows[i][0] != rows[j][0] and sim[i, j] >= NEAR_DUP_THRESHOLD:
                near.append((round(float(sim[i, j]), 3), rows[i], rows[j]))
    near.sort(key=lambda x: -x[0])
    print(f"near-duplicate cross-split pairs (cosine >= {NEAR_DUP_THRESHOLD}): {len(near)}")
    for s, a, b in near:
        print(f"  {s}  [{a[0]}|{a[2]}] {a[1]!r}  <->  [{b[0]}|{b[2]}] {b[1]!r}")
    # report closest pairs below threshold, for context
    best = []
    for i in range(len(rows)):
        for j in range(i + 1, len(rows)):
            if rows[i][0] != rows[j][0] and 0.8 <= sim[i, j] < NEAR_DUP_THRESHOLD:
                best.append((round(float(sim[i, j]), 3), rows[i], rows[j]))
    best.sort(key=lambda x: -x[0])
    print(f"cross-split pairs with 0.8 <= cosine < {NEAR_DUP_THRESHOLD} (for information): {len(best)}")
    for s, a, b in best:
        print(f"  {s}  [{a[0]}|{a[2]}] {a[1]!r}  <->  [{b[0]}|{b[2]}] {b[1]!r}")
    return len(exact) == 0 and len(near) == 0


EMAIL_RE = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)*\.[a-z]{2,}", re.I)
PHONE_RE = re.compile(r"(?<![\w.])(?:\+?254[\s-]?|0)(?:\d[\s-]?){8,10}\d(?![\w.])")
SHORT_RE = re.compile(r"(?<![\w.,])(?:999|112|911|719|1195|1190|1192|1199)(?![\w.,%])")
ID_RE = re.compile(r"\b(?:ID|id no|national id|passport)[\s:#.]*\d{6,9}\b", re.I)
NAME_RE = re.compile(r"\b(?:Dr|Prof|Professor|Mr|Mrs|Ms|CS|PS)\.?\s+[A-Z][a-z]+(?:\s+[A-Z][a-z]+){0,2}")


def check_personal():
    print("== personal data scan ==")
    files = [p for d in ("data", "research") for p in (ROOT / d).rglob("*")
             if p.is_file() and p.suffix.lower() in {".txt", ".csv", ".json", ".md"}]
    total_flag = 0
    for p in sorted(files):
        text = p.read_text(encoding="utf-8", errors="replace")
        rel = p.relative_to(ROOT).as_posix()
        emails = sorted(set(EMAIL_RE.findall(text)))
        phones = sorted(set(re.sub(r"[\s-]", "", m) for m in PHONE_RE.findall(text)))
        ids = sorted(set(ID_RE.findall(text)))
        names = sorted(set(NAME_RE.findall(text)))
        shorts = sorted(set(SHORT_RE.findall(text)))
        bad_emails = [e for e in emails if e.lower() not in ALLOWED_EMAILS]
        bad_phones = [ph for ph in phones if ph not in ALLOWED_PHONES]
        if emails or phones or ids or names or shorts:
            print(f"-- {rel}")
            if emails:
                print(f"   emails: {emails}  (not on allow-list: {bad_emails})")
            if phones:
                print(f"   phone-like: {phones}  (not on allow-list: {bad_phones})")
            if shorts:
                print(f"   short codes: {shorts}")
            if ids:
                print(f"   ID-like: {ids}")
            if names:
                print(f"   titled names ({len(names)}): {names[:15]}{' ...' if len(names) > 15 else ''}")
            total_flag += len(bad_emails) + len(bad_phones) + len(ids)
    print(f"items not on allow-list (emails+phones+IDs): {total_flag}; names need manual review (see report)")
    return total_flag


def draw_sample():
    print("== label sample ==")
    df = pd.read_csv(PROC / "questions_dataset.csv")
    s = df.sample(n=SAMPLE_N, random_state=SAMPLE_SEED)
    s.insert(0, "row_index", s.index)
    out = VAL / f"label_sample_seed{SAMPLE_SEED}.csv"
    s.to_csv(out, index=False, encoding="utf-8")
    print(f"wrote {out.relative_to(ROOT).as_posix()} ({len(s)} rows, seed {SAMPLE_SEED})")
    print(s["label"].value_counts().to_string())
    return s


if __name__ == "__main__":
    which = sys.argv[1:] or ["sha256", "leakage", "personal", "sample"]
    for w in which:
        {"sha256": check_sha256, "leakage": check_leakage,
         "personal": check_personal, "sample": draw_sample}[w]()
        print()
