"""RUKO Sense — Optional ONNX MiniLM semantic encoder manager (CPU-bounded)."""

from __future__ import annotations

import threading

import numpy as np

from app.sense.config import DATA_DIR, SEMANTIC_MAX_TEXT_CHARS


class SemanticModelManager:
    """
    Loads an optional local ONNX MiniLM model + tokenizer if present.
    Never downloads heavy weights at request time; degrades cleanly if absent.
    """

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._session = None
        self._tokenizer = None
        self._available = False
        self._reason: str | None = (
            "Optional ONNX semantic model not installed locally; "
            "rule + classifier pipeline active."
        )
        self._tried_init = False

    def ensure_initialized(self) -> bool:
        with self._lock:
            if self._tried_init:
                return self._available
            self._tried_init = True

            model_dir = DATA_DIR / "semantic_model"
            onnx_path = model_dir / "model.onnx"
            tok_path = model_dir / "tokenizer.json"
            if not onnx_path.exists() or not tok_path.exists():
                return False

            try:
                import onnxruntime as ort
                from tokenizers import Tokenizer

                opts = ort.SessionOptions()
                opts.intra_op_num_threads = 2
                opts.inter_op_num_threads = 1
                self._session = ort.InferenceSession(
                    str(onnx_path),
                    sess_options=opts,
                    providers=["CPUExecutionProvider"],
                )
                self._tokenizer = Tokenizer.from_file(str(tok_path))
                self._tokenizer.enable_truncation(max_length=128)
                self._tokenizer.enable_padding(length=128)
                self._available = True
                self._reason = None
            except Exception as exc:
                self._available = False
                self._reason = f"Semantic ONNX load failed: {type(exc).__name__}"
            return self._available

    @property
    def available(self) -> bool:
        return self.ensure_initialized()

    @property
    def reason(self) -> str | None:
        self.ensure_initialized()
        return self._reason

    def encode(self, texts: list[str]) -> np.ndarray | None:
        if not self.ensure_initialized() or self._session is None or self._tokenizer is None:
            return None
        clipped = [t[:SEMANTIC_MAX_TEXT_CHARS] for t in texts]
        encoded = self._tokenizer.encode_batch(clipped)
        input_ids = np.array([e.ids for e in encoded], dtype=np.int64)
        attention_mask = np.array([e.attention_mask for e in encoded], dtype=np.int64)
        feed = {"input_ids": input_ids, "attention_mask": attention_mask}
        input_names = {inp.name for inp in self._session.get_inputs()}
        if "token_type_ids" in input_names:
            feed["token_type_ids"] = np.zeros_like(input_ids, dtype=np.int64)
        outputs = self._session.run(None, feed)
        token_emb = outputs[0]
        mask_exp = attention_mask[:, :, None].astype(np.float32)
        pooled = (token_emb * mask_exp).sum(axis=1) / np.clip(mask_exp.sum(axis=1), 1e-9, None)
        norms = np.linalg.norm(pooled, axis=1, keepdims=True)
        return pooled / np.clip(norms, 1e-9, None)


semantic_model_manager = SemanticModelManager()
