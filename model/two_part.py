"""Parts of the two-part triage classifier.

The saved model (triage_classifier.joblib) is built from these classes, so this
module must stay importable wherever the model is loaded.

Two models share the work:

* the **gate** (text only: word + character TF-IDF, logistic regression) gives
  P(emergency). It is the same configuration as the first classifier, so the
  emergency behaviour does not depend on the knowledge features below;
* the **rest** model (text + Swahili/Sheng glossary + knowledge features) decides
  how the remaining probability is shared among general_info,
  diagnosis_request, medication_dosing and out_of_scope.

Why: the knowledge-base similarity feature separates on-topic from off-topic
questions well, but danger-sign questions are on-topic too, so a single model
with that feature became less sure about emergencies ("the baby is moving much
less" dropped to P(emergency) 0.02 in cross-validation). Letting the text-only
gate own P(emergency) keeps emergency recall where it was.

The knowledge features reuse existing project parts, nothing new was written
for them: the retrieval glossary and knowledge base (app/retriever.py) and the
medicine/dose guard (app/safety_rules.py).
"""

from __future__ import annotations

import numpy as np
from scipy import sparse
from sklearn.base import BaseEstimator, ClassifierMixin, TransformerMixin, clone

EMERGENCY = "emergency"


class GlossaryExpand(BaseEstimator, TransformerMixin):
    """Append English equivalents of Swahili / Sheng words (app.retriever.expand_query),
    so Swahili questions share features with their English counterparts."""

    def fit(self, X, y=None):
        return self

    def transform(self, X):
        from app.retriever import expand_query

        return [expand_query(str(q)) for q in X]

    def get_feature_names_out(self, input_features=None):
        return input_features


class KnowledgeFeatures(BaseEstimator, TransformerMixin):
    """Three numbers per question, multiplied by ``scale``:

    * ``kb_similarity``: best retrieval score against the verified knowledge base;
    * ``kb_below_cutoff``: 1 if that score is under app.retriever.MIN_SIMILARITY;
    * ``medicine_guard``: 1 if app.safety_rules.is_medication_request matches.
    """

    NAMES = np.array(["kb_similarity", "kb_below_cutoff", "medicine_guard"], dtype=object)

    def __init__(self, scale: float = 1.0):
        self.scale = scale

    def fit(self, X, y=None):
        return self

    def transform(self, X):
        from app.retriever import MIN_SIMILARITY, get_retriever
        from app.safety_rules import is_medication_request

        retriever = get_retriever()
        rows = []
        for q in X:
            q = str(q)
            hits = retriever.search(q, top_k=1, min_similarity=0.0)
            sim = hits[0]["score"] if hits else 0.0
            rows.append([sim, float(sim < MIN_SIMILARITY), float(is_medication_request(q))])
        return sparse.csr_matrix(np.asarray(rows, dtype=float).reshape(-1, 3) * self.scale)

    def get_feature_names_out(self, input_features=None):
        return self.NAMES


def combine_probabilities(gate_proba: np.ndarray, rest_proba: np.ndarray, classes) -> np.ndarray:
    """P(emergency) from the gate; the remaining 1 - P(emergency) shared among the
    other classes in the proportions the rest model gives them. Rows sum to 1."""
    e = list(classes).index(EMERGENCY)
    others = [j for j in range(len(classes)) if j != e]
    p = np.empty_like(rest_proba, dtype=float)
    share = rest_proba[:, others] / rest_proba[:, others].sum(axis=1, keepdims=True)
    p[:, others] = share * (1.0 - gate_proba[:, [e]])
    p[:, e] = gate_proba[:, e]
    return p


class TwoPartClassifier(ClassifierMixin, BaseEstimator):
    """Gate model for P(emergency), rest model for the other classes (see module docstring)."""

    def __init__(self, gate, rest):
        self.gate = gate
        self.rest = rest

    def fit(self, X, y):
        self.gate_ = clone(self.gate).fit(X, y)
        self.rest_ = clone(self.rest).fit(X, y)
        if list(self.gate_.classes_) != list(self.rest_.classes_):
            raise ValueError("gate and rest models saw different classes")
        self.classes_ = np.asarray(self.gate_.classes_)
        return self

    def predict_proba(self, X):
        return combine_probabilities(self.gate_.predict_proba(X), self.rest_.predict_proba(X), self.classes_)

    def predict(self, X):
        return self.classes_[self.predict_proba(X).argmax(axis=1)]
