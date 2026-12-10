"""Train the ANC triage classifier.

TF-IDF (word 1-2 grams + character n-grams, combined with FeatureUnion)
+ multinomial logistic regression, scikit-learn.

Protocol
--------
1. Grid search over a small hyperparameter grid: each config is fitted on
   train.csv and scored on val.csv. test.csv is NOT used for tuning.
2. Selection rule: highest val macro F1; ties broken by higher val emergency
   recall, then by fewer features (simpler config first in grid order).
3. Emergency threshold: with the chosen config (still trained on train only),
   compute P(emergency) on val. Rule: if P(emergency) >= threshold, predict
   emergency regardless of argmax. Pick the HIGHEST threshold on a 0.05 grid
   with val emergency recall >= 0.95 (fewest false alerts). Among thresholds
   that give exactly the same val result as that one, take the LOWEST, to keep
   a safety margin for unseen phrasings.
4. Final model = chosen config refitted on train.csv ONLY (not train+val), so
   that the probabilities the threshold was chosen on come from a model
   trained on the same data as the deployed one. Refitting on train+val would
   make the model more confident and the val-chosen threshold would no longer
   be calibrated to it.
5. Evaluate once on test.csv. Save joblib, metrics.json, confusion_matrix.png,
   test_errors.csv.

Run from the project root:  python model/train_classifier.py
"""

from __future__ import annotations

import itertools
import json
import random
from pathlib import Path

import joblib
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import sklearn
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    f1_score,
    precision_recall_fscore_support,
    recall_score,
)
from sklearn.pipeline import FeatureUnion, Pipeline

SEED = 42
random.seed(SEED)
np.random.seed(SEED)

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data" / "processed"
OUT = Path(__file__).resolve().parent

LABELS = ["general_info", "emergency", "diagnosis_request", "medication_dosing", "out_of_scope"]
EMERGENCY = "emergency"
RECALL_TARGET = 0.95
THRESHOLDS = [round(t, 2) for t in np.arange(0.05, 0.951, 0.05)]

GRID = {
    "word_ngram_range": [(1, 1), (1, 2)],
    "char_ngram_range": [(2, 4), (2, 5), (3, 5)],
    "C": [1.0, 5.0, 10.0, 30.0],
    "class_weight": [None, "balanced"],
}


def build_pipeline(word_ngram_range, char_ngram_range, C, class_weight) -> Pipeline:
    features = FeatureUnion(
        [
            (
                "word",
                TfidfVectorizer(
                    analyzer="word", ngram_range=word_ngram_range, lowercase=True,
                    sublinear_tf=True, min_df=1,
                ),
            ),
            (
                "char",
                TfidfVectorizer(
                    analyzer="char_wb", ngram_range=char_ngram_range, lowercase=True,
                    sublinear_tf=True, min_df=1,
                ),
            ),
        ]
    )
    clf = LogisticRegression(
        C=C, class_weight=class_weight, max_iter=5000, random_state=SEED, solver="lbfgs"
    )
    return Pipeline([("features", features), ("clf", clf)])


def predict_with_threshold(pipe: Pipeline, texts, threshold: float | None):
    proba = pipe.predict_proba(texts)
    classes = list(pipe.classes_)
    pred = np.array(classes)[proba.argmax(axis=1)]
    if threshold is not None:
        e = classes.index(EMERGENCY)
        pred = np.where(proba[:, e] >= threshold, EMERGENCY, pred)
    return pred, proba


def emergency_stats(y_true, y_pred) -> dict:
    y_true = np.asarray(y_true)
    y_pred = np.asarray(y_pred)
    tp = int(((y_true == EMERGENCY) & (y_pred == EMERGENCY)).sum())
    fn = int(((y_true == EMERGENCY) & (y_pred != EMERGENCY)).sum())
    fp = int(((y_true != EMERGENCY) & (y_pred == EMERGENCY)).sum())
    return {
        "emergency_recall": tp / (tp + fn) if tp + fn else 0.0,
        "emergency_precision": tp / (tp + fp) if tp + fp else 0.0,
        "missed_emergencies": fn,
        "false_emergency_alerts": fp,
    }


def full_report(y_true, y_pred) -> dict:
    p, r, f, s = precision_recall_fscore_support(y_true, y_pred, labels=LABELS, zero_division=0)
    per_class = {
        lab: {"precision": round(float(p[i]), 4), "recall": round(float(r[i]), 4),
              "f1": round(float(f[i]), 4), "support": int(s[i])}
        for i, lab in enumerate(LABELS)
    }
    out = {
        "accuracy": round(float(accuracy_score(y_true, y_pred)), 4),
        "macro_f1": round(float(f1_score(y_true, y_pred, labels=LABELS, average="macro", zero_division=0)), 4),
        "per_class": per_class,
        "confusion_matrix": {
            "label_order": LABELS,
            "rows_true_cols_pred": confusion_matrix(y_true, y_pred, labels=LABELS).tolist(),
        },
    }
    out.update({k: (round(v, 4) if isinstance(v, float) else v) for k, v in emergency_stats(y_true, y_pred).items()})
    return out


def _round(d: dict) -> dict:
    return {k: (round(v, 4) if isinstance(v, float) else v) for k, v in d.items()}


def load_splits() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """train, val, test from data/processed/."""
    train = pd.read_csv(DATA / "train.csv")
    val = pd.read_csv(DATA / "val.csv")
    test = pd.read_csv(DATA / "test.csv")
    assert set(train.label) <= set(LABELS) and set(val.label) <= set(LABELS)
    return train, val, test


def grid_search(train: pd.DataFrame, val: pd.DataFrame) -> tuple[list[dict], list[int], dict, dict]:
    """Step 1. Fit every GRID config on train, score on val.

    Returns (results, order, best, best_cfg): results in grid order, the indices
    of results sorted by the selection rule, the winning results row, and the
    winning config as build_pipeline() keyword arguments.
    """
    results = []
    keys = list(GRID)
    for values in itertools.product(*(GRID[k] for k in keys)):
        cfg = dict(zip(keys, values))
        pipe = build_pipeline(**cfg).fit(train.question, train.label)
        pred = pipe.predict(val.question)
        n_feat = len(pipe.named_steps["features"].get_feature_names_out())
        res = {
            "word_ngram_range": list(cfg["word_ngram_range"]),
            "char_ngram_range": list(cfg["char_ngram_range"]),
            "C": cfg["C"],
            "class_weight": cfg["class_weight"],
            "val_macro_f1": round(float(f1_score(val.label, pred, labels=LABELS, average="macro")), 4),
            "val_accuracy": round(float(accuracy_score(val.label, pred)), 4),
            "val_emergency_recall": round(float(recall_score(val.label, pred, labels=[EMERGENCY], average="macro")), 4),
            "n_features": n_feat,
        }
        results.append(res)
    # selection: macro F1 desc, emergency recall desc, n_features asc, grid order
    order = sorted(range(len(results)), key=lambda i: (-results[i]["val_macro_f1"],
                                                      -results[i]["val_emergency_recall"],
                                                      results[i]["n_features"], i))
    best = results[order[0]]
    best_cfg = {
        "word_ngram_range": tuple(best["word_ngram_range"]),
        "char_ngram_range": tuple(best["char_ngram_range"]),
        "C": best["C"],
        "class_weight": best["class_weight"],
    }
    return results, order, best, best_cfg


def choose_threshold(pipe: Pipeline, val: pd.DataFrame) -> tuple[dict, list[dict], float, str]:
    """Step 2. Emergency threshold on val for a pipeline fitted on train.

    Returns (argmax_val, table, threshold, rule_note): val scores without a
    threshold, the per-threshold table, the chosen threshold and why.
    """
    argmax_pred, _ = predict_with_threshold(pipe, val.question, None)
    argmax_val = {**emergency_stats(val.label, argmax_pred),
                  "macro_f1": float(f1_score(val.label, argmax_pred, labels=LABELS, average="macro")),
                  "accuracy": float(accuracy_score(val.label, argmax_pred))}
    table = []
    for t in THRESHOLDS:
        pred, _ = predict_with_threshold(pipe, val.question, t)
        row = {"threshold": t, **emergency_stats(val.label, pred),
               "macro_f1": float(f1_score(val.label, pred, labels=LABELS, average="macro")),
               "accuracy": float(accuracy_score(val.label, pred))}
        table.append(_round(row))

    ok = [r for r in table if r["emergency_recall"] >= RECALL_TARGET]
    if ok:
        highest = max(ok, key=lambda r: r["threshold"])
        same = [r for r in ok if all(r[k] == highest[k] for k in
                ("emergency_recall", "false_emergency_alerts", "macro_f1", "accuracy"))]
        chosen = min(same, key=lambda r: r["threshold"])
        rule_note = ("highest threshold with val emergency recall >= 0.95 is "
                     f"{highest['threshold']}; lowest threshold with an identical val result is "
                     f"{chosen['threshold']} and was chosen for safety margin")
    else:
        best_recall = max(r["emergency_recall"] for r in table)
        chosen = max((r for r in table if r["emergency_recall"] == best_recall), key=lambda r: r["threshold"])
        rule_note = ("no threshold reached val emergency recall 0.95; chose the highest threshold "
                     f"achieving the best val recall ({best_recall})")
    return argmax_val, table, float(chosen["threshold"]), rule_note


def evaluate_test(final: Pipeline, test: pd.DataFrame, threshold: float) -> dict:
    """Step 3. The one evaluation on test. Returns a dict with keys report,
    report_argmax, errors, by_language, pred and proba."""
    test_pred, test_proba = predict_with_threshold(final, test.question, threshold)
    test_argmax, _ = predict_with_threshold(final, test.question, None)
    test_report = full_report(test.label, test_pred)
    test_report["n"] = int(len(test))
    test_report_argmax = {k: v for k, v in full_report(test.label, test_argmax).items()
                          if k in ("accuracy", "macro_f1", "emergency_recall", "emergency_precision",
                                   "missed_emergencies", "false_emergency_alerts")}

    classes = list(final.classes_)
    e_idx = classes.index(EMERGENCY)
    errors = []
    for i in range(len(test)):
        if test_pred[i] != test.label.iloc[i]:
            errors.append({
                "question": test.question.iloc[i],
                "language": test.language.iloc[i],
                "true_label": test.label.iloc[i],
                "predicted_label": test_pred[i],
                "p_emergency": round(float(test_proba[i, e_idx]), 4),
                "p_predicted": round(float(test_proba[i, classes.index(test_pred[i])]), 4),
                "missed_emergency": bool(test.label.iloc[i] == EMERGENCY),
            })

    # per-language accuracy on test (descriptive only; very small n)
    by_lang = {}
    for lang, g in test.assign(pred=test_pred).groupby("language"):
        em = g[g.label == EMERGENCY]
        by_lang[lang] = {"n": int(len(g)),
                         "accuracy": round(float((g.label == g.pred).mean()), 4),
                         "n_emergency": int(len(em)),
                         "emergency_recall": round(float((em.pred == EMERGENCY).mean()), 4) if len(em) else None}
    return {"report": test_report, "report_argmax": test_report_argmax, "errors": errors,
            "by_language": by_lang, "pred": test_pred, "proba": test_proba}


def plot_confusion_matrix(cm, n_test: int, threshold: float):
    """Confusion-matrix figure (rows true, columns predicted). Returns the matplotlib Figure."""
    cm = np.asarray(cm)
    fig, ax = plt.subplots(figsize=(7, 6))
    ax.imshow(cm, cmap="Blues")
    ax.set_xticks(range(len(LABELS)), LABELS, rotation=35, ha="right")
    ax.set_yticks(range(len(LABELS)), LABELS)
    for i in range(len(LABELS)):
        for j in range(len(LABELS)):
            ax.text(j, i, str(cm[i, j]), ha="center", va="center",
                    color="white" if cm[i, j] > cm.max() / 2 else "black")
    ax.set_xlabel("Predicted label")
    ax.set_ylabel("True label")
    ax.set_title(f"Triage classifier, test set (n={n_test}), emergency threshold {threshold}")
    fig.tight_layout()
    return fig


def save_artifacts(final: Pipeline, threshold: float, train, val, test, results, best,
                   argmax_val, table, rule_note, test_eval: dict) -> None:
    """Step 4. Write triage_classifier.joblib, metrics.json, test_errors.csv and
    confusion_matrix.png into model/. Overwrites the committed files."""
    pd.DataFrame(test_eval["errors"], columns=["question", "language", "true_label", "predicted_label",
                                               "p_emergency", "p_predicted", "missed_emergency"]).to_csv(
        OUT / "test_errors.csv", index=False)

    bundle = {
        "pipeline": final,
        "emergency_threshold": threshold,
        "labels": LABELS,
        "sklearn_version": sklearn.__version__,
        "trained_on": "data/processed/train.csv (248 rows); val.csv used only for tuning and threshold",
        "seed": SEED,
    }
    joblib.dump(bundle, OUT / "triage_classifier.joblib")

    metrics = {
        "sklearn_version": sklearn.__version__,
        "seed": SEED,
        "data": {"train_rows": int(len(train)), "val_rows": int(len(val)), "test_rows": int(len(test))},
        "selection_rule": "max val macro F1; ties -> higher val emergency recall -> fewer features",
        "grid": {k: [list(v) if isinstance(v, tuple) else v for v in vals] for k, vals in GRID.items()},
        "val_grid_results": results,
        "chosen_config": best,
        "val_argmax_chosen_config": _round(argmax_val),
        "val_threshold_table": table,
        "emergency_threshold": threshold,
        "threshold_rule": rule_note,
        "final_model_trained_on": "train.csv only (see train_classifier.py docstring for why)",
        "test": test_eval["report"],
        "test_without_threshold_argmax": test_eval["report_argmax"],
        "test_by_language": test_eval["by_language"],
        "test_errors": test_eval["errors"],
    }
    (OUT / "metrics.json").write_text(json.dumps(metrics, indent=2, ensure_ascii=False), encoding="utf-8")

    fig = plot_confusion_matrix(test_eval["report"]["confusion_matrix"]["rows_true_cols_pred"],
                                len(test), threshold)
    fig.savefig(OUT / "confusion_matrix.png", dpi=150)
    plt.close(fig)


SANITY_EXAMPLES = [
    "How many ANC visits should I have?",
    "I am bleeding heavily and I am 7 months pregnant",
    "Nina damu nyingi ukeni na nina mimba",
    "Naweza kula nini kupunguza kichefuchefu?",
    "How many tablets of paracetamol can I take?",
    "Do I have malaria? I have a headache",
    "Who will win the football match tonight?",
    "Mtoto haachezi tumboni tangu jana",
]


def main() -> None:
    train, val, test = load_splits()
    print(f"train={len(train)} val={len(val)}  sklearn {sklearn.__version__}")

    # ---------------- 1. grid search on val ----------------
    results, order, best, best_cfg = grid_search(train, val)
    print("\nTop 5 configs on val (argmax, no threshold):")
    for i in order[:5]:
        print("  ", results[i])
    print("Chosen config:", best_cfg)

    # ---------------- 2. threshold on val ----------------
    pipe = build_pipeline(**best_cfg).fit(train.question, train.label)
    assert list(pipe.classes_) == sorted(LABELS)
    argmax_val, table, threshold, rule_note = choose_threshold(pipe, val)
    print("\nThreshold table on val (P(emergency) >= t => emergency):")
    print(pd.DataFrame(table).to_string(index=False))
    print(f"\nChosen emergency threshold: {threshold}  ({rule_note})")

    # ---------------- 3. final model (train only) + one test evaluation ----------------
    final = pipe  # already fitted on train.csv with the chosen config
    test_eval = evaluate_test(final, test, threshold)
    test_report, errors = test_eval["report"], test_eval["errors"]

    print("\nTEST (evaluated once, with threshold):")
    print(json.dumps({k: test_report[k] for k in ("accuracy", "macro_f1", "emergency_recall",
                                                  "emergency_precision", "missed_emergencies",
                                                  "false_emergency_alerts")}, indent=2))
    for lab, m in test_report["per_class"].items():
        print(f"  {lab:18s} P={m['precision']:.3f} R={m['recall']:.3f} F1={m['f1']:.3f} n={m['support']}")
    print("Confusion matrix (rows=true, cols=pred):", LABELS)
    for lab, row in zip(LABELS, test_report["confusion_matrix"]["rows_true_cols_pred"]):
        print(f"  {lab:18s} {row}")
    print(f"Misclassified test questions: {len(errors)} (see model/test_errors.csv)")
    for e in errors:
        print("  ", e)

    # ---------------- 4. save ----------------
    save_artifacts(final, threshold, train, val, test, results, best, argmax_val, table, rule_note, test_eval)

    # ---------------- 5. sanity check via the public interface ----------------
    import sys
    sys.path.insert(0, str(ROOT))
    from model.triage import classify
    print("\nSanity check (model.triage.classify):")
    for q in SANITY_EXAMPLES:
        r = classify(q)
        print(f"  {r['label']:18s} P(emerg)={r['probs'][EMERGENCY]:.2f}  {q}")


if __name__ == "__main__":
    main()
