"""Dense embeddings computed locally: TF-IDF followed by truncated SVD (latent semantic analysis).

No pretrained neural embedding model is used, because the build environment could not download one.
The store and retrieval code only need fixed-length normalised vectors, so a neural model can replace
this class without other changes (see docs/METHOD.md).
"""
from __future__ import annotations

import numpy as np
from sklearn.decomposition import TruncatedSVD
from sklearn.feature_extraction.text import TfidfVectorizer


class LSAEmbedder:
    def __init__(self, dim: int = 128, seed: int = 7):
        self.dim = dim
        self.vec = TfidfVectorizer(sublinear_tf=True, ngram_range=(1, 2), min_df=1, stop_words="english")
        self.svd = TruncatedSVD(n_components=dim, random_state=seed)

    def fit(self, texts):
        x = self.vec.fit_transform(list(texts))
        self.svd.fit(x)
        return self

    def encode(self, texts) -> np.ndarray:
        z = self.svd.transform(self.vec.transform(list(texts)))
        n = np.linalg.norm(z, axis=1, keepdims=True)
        n[n == 0] = 1.0
        return (z / n).astype(np.float32)
