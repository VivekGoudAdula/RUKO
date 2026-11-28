"""RUKO Voice — Shared local Faster-Whisper model lifecycle manager."""

from __future__ import annotations

import threading
from pathlib import Path

from app.core.config import settings
from app.core.logging import get_logger
from app.voice.schemas import ModelReadinessResponse
from app.voice.vad import get_shared_vad_model

logger = get_logger(__name__)


class WhisperModelManager:
    """Loads and holds ONE shared CPU-only Faster-Whisper model instance."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._model: object | None = None
        self._status = "uninitialized"
        self._error: str | None = None
        self._loading_thread: threading.Thread | None = None

    def start_background_load(self) -> None:
        """Start asynchronous model initialization without blocking app startup."""
        with self._lock:
            if self._status in ("initializing", "ready"):
                return
            self._status = "initializing"
            self._error = None

        thread = threading.Thread(target=self._load_sync, name="ruko-stt-loader", daemon=True)
        self._loading_thread = thread
        thread.start()

    def _load_sync(self) -> None:
        try:
            from faster_whisper import WhisperModel

            download_root = settings.ruko_stt_download_root
            if download_root:
                Path(download_root).mkdir(parents=True, exist_ok=True)

            model = WhisperModel(
                settings.ruko_stt_model,
                device=settings.ruko_stt_device,
                compute_type=settings.ruko_stt_compute_type,
                cpu_threads=settings.ruko_stt_cpu_threads,
                num_workers=settings.ruko_stt_num_workers,
                download_root=download_root,
            )
            # Warm VAD check alongside model load.
            get_shared_vad_model()
            with self._lock:
                self._model = model
                self._status = "ready"
                self._error = None
            logger.info(
                "stt_model_ready",
                extra={
                    "model": settings.ruko_stt_model,
                    "device": settings.ruko_stt_device,
                    "compute_type": settings.ruko_stt_compute_type,
                },
            )
        except Exception as exc:
            with self._lock:
                self._model = None
                self._status = "unavailable"
                self._error = str(exc)
            logger.warning("stt_model_unavailable", extra={"reason": str(exc)})

    def get_model(self) -> object | None:
        return self._model

    def retry(self) -> ModelReadinessResponse:
        with self._lock:
            if self._status == "unavailable":
                self._status = "uninitialized"
        self.start_background_load()
        return self.readiness()

    def readiness(self) -> ModelReadinessResponse:
        return ModelReadinessResponse(
            status=self._status,
            model=settings.ruko_stt_model,
            device=settings.ruko_stt_device,
            compute_type=settings.ruko_stt_compute_type,
            vad_available=get_shared_vad_model() is not None,
            error=self._error,
        )


model_manager = WhisperModelManager()
