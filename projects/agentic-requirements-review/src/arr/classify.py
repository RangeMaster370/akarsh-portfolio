"""Category classifier agent: TF-IDF features with logistic regression (12 PROMISE classes).

In the offline mode used for all reported results this is the 'model' of the classifier agent.
Its probability output is used downstream: low confidence sends findings to a human reviewer.
"""
from __future__ import annotations

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline


class CategoryClassifier:
    def __init__(self, seed: int = 7):
        self.pipe = make_pipeline(
            TfidfVectorizer(ngram_range=(1, 2), min_df=1, sublinear_tf=True, lowercase=True),
            LogisticRegression(max_iter=3000, C=8.0, class_weight="balanced", random_state=seed),
        )

    def fit(self, texts, labels):
        self.pipe.fit(list(texts), list(labels))
        return self

    @property
    def classes(self):
        return list(self.pipe.classes_)

    def predict_proba(self, texts) -> np.ndarray:
        return self.pipe.predict_proba(list(texts))

    def predict(self, texts):
        p = self.predict_proba(texts)
        cls = self.classes
        return [(cls[i], float(row[i])) for row, i in zip(p, p.argmax(1))]
