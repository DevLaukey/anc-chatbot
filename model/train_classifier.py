"""Train the ANC triage classifier (version 2: two-part model, cross-validated).

Model (model/two_part.py)
-------------------------
* gate: word 1-2 gram + char_wb 2-4 gram TF-IDF, logistic regression C=10. This is
  the version-1 classifier's configuration. It supplies P(emergency).
* rest: the same kind of text features, plus the Swahili/Sheng retrieval glossary
  and three knowledge features (best knowledge-base similarity, below the
  retrieval cutoff, medicine/dose guard match). It shares the remaining
  probability among the other four classes.

Protocol
--------
1. Development data = train.csv + val.csv (301 rows). Version 1 tuned on val.csv
   alone (53 rows); every val config scored macro F1 ~0.94 and emergency recall
   1.0 at every threshold, so val could not tell configurations or thresholds
   apart. Version 2 scores everything by repeated stratified 5-fold
   cross-validation on the development data (4 repeats, seed 42): each row gets
   an out-of-fold probability in every repeat, and metrics are averaged over
   the repeats. test.csv is NOT used for any choice.
2. Grid over the rest model (REST_GRID). The gate is fixed to the version-1
   configuration. Rule: highest CV macro F1 of the combined model (argmax);
   ties broken by higher CV emergency recall, then grid order.
3. Emergency threshold from the out-of-fold probabilities of the chosen model.
   Rule: if P(emergency) >= threshold, predict emergency whatever the argmax.
   Among thresholds on a 0.05 grid whose CV emergency recall is >= 0.95, pick
   the one with the highest CV F2 for emergency vs everything else (F2 counts
   recall four times as much as precision); ties go to the LOWER threshold.
4. Final model = chosen config refitted on all development data. The CV models
   were trained on 4/5 of it (about 241 rows), so the final model is a little
   more confident than the ones the threshold was chosen on; check the test
   emergency numbers with that in mind.
5. Evaluate once on test.csv. Caveat: test.csv was already read for version 1,
   and two of the knowledge sources were written partly with dataset questions
   in view (the medicine guard after a test-set miss; the retrieval cutoff on
   questions_dataset.csv, which includes test). Test numbers for version 2 are
   therefore somewhat optimistic; the CV numbers are the fairer comparison.
6. Save joblib, metrics.json, confusion_matrix.png, test_errors.csv.

Run from the project root:  python model/train_classifier.py
"""

from __future__ import annotations

import itertools
import json
import random
import sys
from pathlib import Path

import joblib
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import sklearn
from sklearn.base import clone
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    f1_score,
    fbeta_score,
    precision_recall_fscore_support,
)
from sklearn.model_selection import RepeatedStratifiedKFold
from sklearn.pipeline import FeatureUnion, Pipeline

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from model.two_part import GlossaryExpand, KnowledgeFeatures, TwoPartClassifier  # noqa: E402

SEED = 42
random.seed(SEED)
np.random.seed(SEED)

DATA = ROOT / "data" / "processed"
OUT = Path(__file__).resolve().parent

LABELS = ["general_info", "emergency", "diagnosis_request", "medication_dosing", "out_of_scope"]
EMERGENCY = "emergency"
RECALL_TARGET = 0.95
THRESHOLDS = [round(t, 2) for t in np.arange(0.05, 0.951, 0.05)]
CV_FOLDS, CV_REPEATS = 5, 4

# The version-1 classifier's configuration (chosen in Step 4), used as the gate.
GATE_CONFIG = {"word_ngram_range": (1, 2), "char_ngram_range": (2, 4), "C": 10.0, "class_weight": None}

REST_GRID = {
    "char_ngram_range": [(2, 4), (2, 5)],
    "C": [10.0, 30.0],
    "class_weight": [None, "balanced"],
    "knowledge_scale": [1.0, 3.0],
}

# Version-1 test results, from model/metrics.json at git commit 936b8ec.
PREVIOUS_MODEL_TEST = {"accuracy": 0.8704, "macro_f1": 0.8583, "emergency_recall": 0.9167,
                       "emergency_precision": 0.7857, "missed_emergencies": 1, "false_emergency_alerts": 3,
                       "source": "model/metrics.json at commit 936b8ec (version 1, single model, trained on train.csv)"}


def _text_features(word_ngram_range, char_ngram_range) -> FeatureUnion:
    return FeatureUnion([
        ("word", TfidfVectorizer(analyzer="word", ngram_range=word_ngram_range, lowercase=True,
                                 sublinear_tf=True, min_df=1)),
        ("char", TfidfVectorizer(analyzer="char_wb", ngram_range=char_ngram_range, lowercase=True,
                                 sublinear_tf=True, min_df=1)),
    ])


def _logreg(C, class_weight) -> LogisticRegression:
    return LogisticRegression(C=C, class_weight=class_weight, max_iter=5000, random_state=SEED, solver="lbfgs")


def build_pipeline(word_ngram_range, char_ngram_range, C, class_weight) -> Pipeline:
    """Text-only model (the version-1 classifier; used as the gate)."""
    return Pipeline([("features", _text_features(word_ngram_range, char_ngram_range)),
                     ("clf", _logreg(C, class_weight))])


def build_rest(char_ngram_range, C, class_weight, knowledge_scale) -> Pipeline:
    """Text + glossary expansion + knowledge features."""
    text = Pipeline([("glossary", GlossaryExpand()), ("tfidf", _text_features((1, 2), char_ngram_range))])
    features = FeatureUnion([("text", text), ("knowledge", KnowledgeFeatures(scale=knowledge_scale))])
    return Pipeline([("features", features), ("clf", _logreg(C, class_weight))])


def build_model(rest_cfg: dict) -> TwoPartClassifier:
    return TwoPartClassifier(gate=build_pipeline(**GATE_CONFIG), rest=build_rest(**rest_cfg))


def predict_with_threshold(pipe, texts, threshold: float | None):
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
    return {k: (round(float(v), 4) if isinstance(v, (float, np.floating)) else v) for k, v in d.items()}


# ---------------------------------------------------------------------------
# data and cross-validation
# ---------------------------------------------------------------------------
def load_splits() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """train, val, test from data/processed/."""
    train = pd.read_csv(DATA / "train.csv")
    val = pd.read_csv(DATA / "val.csv")
    test = pd.read_csv(DATA / "test.csv")
    assert set(train.label) <= set(LABELS) and set(val.label) <= set(LABELS)
    return train, val, test


def development_data(train: pd.DataFrame, val: pd.DataFrame) -> pd.DataFrame:
    return pd.concat([train, val], ignore_index=True)


def cv_splits(dev: pd.DataFrame) -> list:
    cv = RepeatedStratifiedKFold(n_splits=CV_FOLDS, n_repeats=CV_REPEATS, random_state=SEED)
    return list(cv.split(dev.question, dev.label))


def oof_proba(model, dev: pd.DataFrame, splits: list) -> np.ndarray:
    """Out-of-fold probabilities, shape (repeats, rows, classes); classes in sorted order."""
    X, y = dev.question.values, dev.label.values
    out = np.zeros((CV_REPEATS, len(dev), len(LABELS)))
    for k, (tr, te) in enumerate(splits):
        m = clone(model).fit(X[tr], y[tr])
        assert list(m.classes_) == sorted(LABELS)
        out[k // CV_FOLDS, te] = m.predict_proba(X[te])
    return out


def cv_scores(oof: np.ndarray, y, threshold: float | None = None, languages=None) -> dict:
    """Metrics per CV repeat, averaged (plus the spread of macro F1). With ``languages``,
    also accuracy per language."""
    classes = np.array(sorted(LABELS))
    e = list(classes).index(EMERGENCY)
    y = np.asarray(y)
    langs = np.asarray(languages) if languages is not None else None
    rows = []
    for p in oof:
        pred = classes[p.argmax(axis=1)]
        if threshold is not None:
            pred = np.where(p[:, e] >= threshold, EMERGENCY, pred)
        rows.append({
            "macro_f1": f1_score(y, pred, labels=LABELS, average="macro"),
            "accuracy": accuracy_score(y, pred),
            **emergency_stats(y, pred),
            "emergency_f2": fbeta_score(y == EMERGENCY, pred == EMERGENCY, beta=2),
            **{f"recall_{lab}": float((pred[y == lab] == lab).mean()) for lab in LABELS},
            **({f"accuracy_{lang}": float((pred[langs == lang] == y[langs == lang]).mean())
                for lang in sorted(set(langs))} if languages is not None else {}),
        })
    df = pd.DataFrame(rows)
    out = _round(df.mean().to_dict())
    out["macro_f1_sd"] = round(float(df.macro_f1.std()), 4)
    out["emergency_recall_min_repeat"] = round(float(df.emergency_recall.min()), 4)
    return out


def cv_pipeline_routing(oof: np.ndarray, dev: pd.DataFrame, threshold: float) -> dict:
    """What the chatbot would do with each out-of-fold label, in app/pipeline.py order:
    danger-sign rules, classifier, medicine guard, retrieval cutoff. Averaged over repeats."""
    from app.retriever import MIN_SIMILARITY, get_retriever
    from app.safety_rules import check_red_flags, is_medication_request

    r = get_retriever()
    qs, y = dev.question.values, dev.label.values
    rule = np.array([bool(check_red_flags(q)) for q in qs])
    med = np.array([is_medication_request(q) for q in qs])
    kb = np.array([(r.search(q, top_k=1, min_similarity=0.0) or [{"score": 0.0}])[0]["score"] for q in qs])
    classes = np.array(sorted(LABELS))
    e = list(classes).index(EMERGENCY)
    rows = []
    for p in oof:
        lab = np.where(p[:, e] >= threshold, EMERGENCY, classes[p.argmax(axis=1)])
        h = np.where(rule | (lab == EMERGENCY), "emergency",
                     np.where(lab != "general_info", "refusal",
                              np.where(med, "refusal", np.where(kb < MIN_SIMILARITY, "no_info", "answer"))))
        is_em, is_gi = y == EMERGENCY, y == "general_info"
        is_ref = ~is_em & ~is_gi
        correct = np.where(is_em, h == "emergency", np.where(is_gi, h == "answer", np.isin(h, ["refusal", "no_info"])))
        rows.append({"correctly_routed": correct.mean(),
                     "emergencies_missed": int((is_em & (h != "emergency")).sum()),
                     "general_info_not_answered": int((is_gi & (h != "answer")).sum()),
                     "refusal_type_answered": int((is_ref & (h == "answer")).sum())})
    return _round(pd.DataFrame(rows).mean().to_dict())


# ---------------------------------------------------------------------------
# protocol steps
# ---------------------------------------------------------------------------
def grid_search(dev: pd.DataFrame, splits: list, verbose: bool = False):
    """Step 2. CV every REST_GRID config (gate fixed).

    Returns (results, order, best, best_cfg, gate_oof, best_oof): results in grid
    order, indices sorted by the selection rule, the winning results row, its
    config as build_rest() keyword arguments, and the out-of-fold probabilities
    of the gate alone (= version-1 model) and of the chosen two-part model."""
    from model.two_part import combine_probabilities

    gate_oof = oof_proba(build_pipeline(**GATE_CONFIG), dev, splits)
    classes = sorted(LABELS)
    results, oofs = [], []
    keys = list(REST_GRID)
    for values in itertools.product(*(REST_GRID[k] for k in keys)):
        cfg = dict(zip(keys, values))
        rest_oof = oof_proba(build_rest(**cfg), dev, splits)
        combined = np.stack([combine_probabilities(g, r, classes) for g, r in zip(gate_oof, rest_oof)])
        s = cv_scores(combined, dev.label)
        res = {"char_ngram_range": list(cfg["char_ngram_range"]), "C": cfg["C"],
               "class_weight": cfg["class_weight"], "knowledge_scale": cfg["knowledge_scale"],
               "cv_macro_f1": s["macro_f1"], "cv_macro_f1_sd": s["macro_f1_sd"], "cv_accuracy": s["accuracy"],
               "cv_emergency_recall": s["emergency_recall"]}
        results.append(res)
        oofs.append(combined)
        if verbose:
            print("  ", res, flush=True)
    order = sorted(range(len(results)), key=lambda i: (-results[i]["cv_macro_f1"],
                                                      -results[i]["cv_emergency_recall"], i))
    best = results[order[0]]
    best_cfg = {"char_ngram_range": tuple(best["char_ngram_range"]), "C": best["C"],
                "class_weight": best["class_weight"], "knowledge_scale": best["knowledge_scale"]}
    return results, order, best, best_cfg, gate_oof, oofs[order[0]]


def choose_threshold(oof: np.ndarray, y) -> tuple[list[dict], float, str]:
    """Step 3. Threshold table from out-of-fold probabilities, and the chosen threshold."""
    table = []
    for t in THRESHOLDS:
        s = cv_scores(oof, y, t)
        table.append({"threshold": t, "emergency_recall": s["emergency_recall"],
                      "emergency_recall_min_repeat": s["emergency_recall_min_repeat"],
                      "false_emergency_alerts": s["false_emergency_alerts"],
                      "emergency_f2": s["emergency_f2"], "macro_f1": s["macro_f1"], "accuracy": s["accuracy"]})
    ok = [r for r in table if r["emergency_recall"] >= RECALL_TARGET]
    if ok:
        best_f2 = max(r["emergency_f2"] for r in ok)
        chosen = min((r for r in ok if r["emergency_f2"] == best_f2), key=lambda r: r["threshold"])
        rule_note = (f"highest CV emergency F2 ({best_f2}) among thresholds with CV emergency recall >= "
                     f"{RECALL_TARGET}; lowest such threshold on ties")
    else:
        best_recall = max(r["emergency_recall"] for r in table)
        chosen = max((r for r in table if r["emergency_recall"] == best_recall), key=lambda r: r["threshold"])
        rule_note = (f"no threshold reached CV emergency recall {RECALL_TARGET}; chose the highest threshold "
                     f"achieving the best CV recall ({best_recall})")
    return table, float(chosen["threshold"]), rule_note


def evaluate_test(final, test: pd.DataFrame, threshold: float) -> dict:
    """Step 5. The one evaluation on test. Returns a dict with keys report,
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
    ax.set_title(f"Triage classifier v2, test set (n={n_test}), emergency threshold {threshold}")
    fig.tight_layout()
    return fig


def save_artifacts(final, threshold: float, train, val, test, results, best, cv: dict,
                   table, rule_note, test_eval: dict) -> None:
    """Step 6. Write triage_classifier.joblib, metrics.json, test_errors.csv and
    confusion_matrix.png into model/. Overwrites the committed files.

    ``cv`` holds the cross-validation summaries: keys version1, version2 (cv_scores
    at the chosen threshold) and routing_version1, routing_version2 (cv_pipeline_routing)."""
    pd.DataFrame(test_eval["errors"], columns=["question", "language", "true_label", "predicted_label",
                                               "p_emergency", "p_predicted", "missed_emergency"]).to_csv(
        OUT / "test_errors.csv", index=False)

    n_dev = len(train) + len(val)
    bundle = {
        "pipeline": final,
        "emergency_threshold": threshold,
        "labels": LABELS,
        "sklearn_version": sklearn.__version__,
        "model_version": 2,
        "trained_on": f"data/processed/train.csv + val.csv ({n_dev} rows); test.csv only for the final check",
        "seed": SEED,
    }
    joblib.dump(bundle, OUT / "triage_classifier.joblib")

    metrics = {
        "model_version": 2,
        "model": "two-part: text-only gate gives P(emergency); text + glossary + knowledge features "
                 "share the rest (model/two_part.py)",
        "sklearn_version": sklearn.__version__,
        "seed": SEED,
        "data": {"train_rows": int(len(train)), "val_rows": int(len(val)), "development_rows": int(n_dev),
                 "test_rows": int(len(test))},
        "cv": {"folds": CV_FOLDS, "repeats": CV_REPEATS, "stratified": True, "on": "train.csv + val.csv"},
        "gate_config": {k: (list(v) if isinstance(v, tuple) else v) for k, v in GATE_CONFIG.items()},
        "selection_rule": "max CV macro F1 (argmax) of the combined model; ties -> higher CV emergency recall "
                          "-> grid order",
        "rest_grid": {k: [list(v) if isinstance(v, tuple) else v for v in vals] for k, vals in REST_GRID.items()},
        "cv_grid_results": results,
        "chosen_rest_config": best,
        "cv_threshold_table": table,
        "emergency_threshold": threshold,
        "threshold_rule": rule_note,
        "cv_at_threshold": {"version1_single_model": cv["version1"], "version2_two_part": cv["version2"]},
        "cv_pipeline_routing": {"note": "chatbot routing (rules, classifier, medicine guard, retrieval cutoff) "
                                        "applied to out-of-fold labels; averaged over CV repeats",
                                "version1_single_model": cv["routing_version1"],
                                "version2_two_part": cv["routing_version2"]},
        "final_model_trained_on": "train.csv + val.csv (see train_classifier.py docstring)",
        "test_caveat": "test.csv was read for version 1, and the medicine guard and retrieval cutoff were written "
                       "partly with dataset questions in view, so version-2 test numbers are somewhat optimistic",
        "test": test_eval["report"],
        "test_without_threshold_argmax": test_eval["report_argmax"],
        "test_by_language": test_eval["by_language"],
        "test_errors": test_eval["errors"],
        "previous_model_test": PREVIOUS_MODEL_TEST,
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
    dev = development_data(train, val)
    splits = cv_splits(dev)
    print(f"development (train+val)={len(dev)} test={len(test)}  CV {CV_FOLDS}-fold x {CV_REPEATS}  "
          f"sklearn {sklearn.__version__}")

    # ---------------- 2. grid search by CV ----------------
    print("\nGrid over the rest model (gate fixed to", GATE_CONFIG, "):")
    results, order, best, best_cfg, gate_oof, best_oof = grid_search(dev, splits, verbose=True)
    print("\nTop 5 configs (CV, argmax):")
    for i in order[:5]:
        print("  ", results[i])
    print("Chosen rest config:", best_cfg)

    # ---------------- 3. threshold from out-of-fold probabilities ----------------
    table, threshold, rule_note = choose_threshold(best_oof, dev.label)
    print("\nCV threshold table (P(emergency) >= t => emergency):")
    print(pd.DataFrame(table).to_string(index=False))
    print(f"\nChosen emergency threshold: {threshold}  ({rule_note})")

    cv = {"version1": cv_scores(gate_oof, dev.label, threshold, dev.language),
          "version2": cv_scores(best_oof, dev.label, threshold, dev.language),
          "routing_version1": cv_pipeline_routing(gate_oof, dev, threshold),
          "routing_version2": cv_pipeline_routing(best_oof, dev, threshold)}
    print(f"\nCV at threshold {threshold}: version 1 (single model) vs version 2 (two-part)")
    print(pd.DataFrame({"version 1": cv["version1"], "version 2": cv["version2"]}).to_string())
    print("\nCV chatbot routing (rules + classifier + medicine guard + retrieval cutoff):")
    print(pd.DataFrame({"version 1": cv["routing_version1"], "version 2": cv["routing_version2"]}).to_string())

    # ---------------- 4./5. final model on train+val, one test evaluation ----------------
    final = build_model(best_cfg).fit(dev.question, dev.label)
    assert list(final.classes_) == sorted(LABELS)
    test_eval = evaluate_test(final, test, threshold)
    test_report, errors = test_eval["report"], test_eval["errors"]

    print("\nTEST (evaluated once, with threshold; see the caveat in the docstring):")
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

    # ---------------- 6. save ----------------
    save_artifacts(final, threshold, train, val, test, results, best, cv, table, rule_note, test_eval)

    # ---------------- sanity check via the public interface ----------------
    from model.triage import classify
    print("\nSanity check (model.triage.classify):")
    for q in SANITY_EXAMPLES:
        r = classify(q)
        print(f"  {r['label']:18s} P(emerg)={r['probs'][EMERGENCY]:.2f}  {q}")


if __name__ == "__main__":
    main()
