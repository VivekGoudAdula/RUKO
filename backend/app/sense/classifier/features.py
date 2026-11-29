"""RUKO Sense — Feature extraction combining char n-grams, word n-grams, and signals."""

from __future__ import annotations

import numpy as np
from scipy.sparse import csr_matrix, hstack
from sklearn.feature_extraction.text import TfidfVectorizer

from app.sense.normalization import normalize_text
from app.sense.schemas import SignalCategory
from app.sense.signals.context import analyze_context
from app.sense.signals.extractor import extract_behavioural_signals

SIGNAL_ORDER: tuple[str, ...] = tuple(c.value for c in SignalCategory)


def extract_structured_row(raw_text: str) -> list[float]:
    """
    Extract deterministic numeric features:
    - 12 active (non-negated) signal strengths (0.0, 0.5, 1.0)
    - 4 contextual safeguard flags
    - currency/amount indicator
    """
    norm = normalize_text(raw_text)
    ctx = analyze_context(norm.normalized)
    evidence = extract_behavioural_signals(
        norm=norm,
        ctx=ctx,
        segment_id="feat",
        speaker="caller",
        language="auto",
        start_ms=0,
        end_ms=0,
    )
    sig_scores = {s: 0.0 for s in SIGNAL_ORDER}
    for item in evidence:
        val = 0.25 if item.negated_or_educational else (1.0 if item.strength == "strong" else 0.65)
        sig_scores[item.signal.value] = max(sig_scores[item.signal.value], val)

    row = [sig_scores[s] for s in SIGNAL_ORDER]
    row.extend(
        [
            1.0 if ctx.is_safety_advice else 0.0,
            1.0 if ctx.is_educational_or_quoted else 0.0,
            1.0 if ctx.encourages_verification else 0.0,
            1.0 if ctx.has_negation_near_credential else 0.0,
            1.0 if norm.has_currency_or_amount else 0.0,
        ]
    )
    return row


class SenseFeaturePipeline:
    """Fits and transforms normalized multilingual text + behavioural signal features."""

    def __init__(self) -> None:
        self.char_vec = TfidfVectorizer(
            analyzer="char_wb",
            ngram_range=(3, 5),
            min_df=1,
            max_features=4000,
            sublinear_tf=True,
        )
        self.word_vec = TfidfVectorizer(
            analyzer="word",
            ngram_range=(1, 2),
            min_df=1,
            max_features=2000,
            token_pattern=r"(?u)\b\w+\b",
            sublinear_tf=True,
        )

    def fit_transform(self, texts: list[str]):
        norm_texts = [normalize_text(t).normalized for t in texts]
        x_char = self.char_vec.fit_transform(norm_texts)
        x_word = self.word_vec.fit_transform(norm_texts)
        x_struct = csr_matrix(
            np.array([extract_structured_row(t) for t in texts], dtype=np.float32)
        )
        return hstack([x_char, x_word, x_struct]).tocsr()

    def transform(self, texts: list[str]):
        norm_texts = [normalize_text(t).normalized for t in texts]
        x_char = self.char_vec.transform(norm_texts)
        x_word = self.word_vec.transform(norm_texts)
        x_struct = csr_matrix(
            np.array([extract_structured_row(t) for t in texts], dtype=np.float32)
        )
        return hstack([x_char, x_word, x_struct]).tocsr()
