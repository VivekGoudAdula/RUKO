"""RUKO Sense — Main intelligence engine subscribing to Module 04 TranscriptStore."""

from __future__ import annotations

import threading
import time
import uuid
from concurrent.futures import ThreadPoolExecutor

from app.database.session import get_session_factory
from app.sense.authorization import is_monitoring_authorized, session_lifecycle
from app.sense.classifier.predictor import classifier_predictor
from app.sense.events import RiskEvent, sense_events
from app.sense.normalization import normalize_text
from app.sense.risk.scoring import fuse_risk_assessment
from app.sense.schemas import RiskAssessment, SenseStatusResponse
from app.sense.semantic.model_manager import semantic_model_manager
from app.sense.semantic.similarity import evaluate_semantic_similarity
from app.sense.signals.context import analyze_context
from app.sense.signals.extractor import extract_behavioural_signals
from app.sense.temporal.memory import temporal_memory
from app.voice.schemas import TranscriptSegment
from app.voice.transcript_store import transcript_store


class RukoSenseEngine:
    """
    Consumes finalized TranscriptSegments from Module 04 on a bounded worker pool,
    enforces session generation & consent checks, and emits explainable RiskEvents.
    """

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._executor = ThreadPoolExecutor(max_workers=2, thread_name_prefix="ruko-sense")
        self._unsubscribe_transcripts = None

    def start(self) -> None:
        with self._lock:
            if self._unsubscribe_transcripts is not None:
                return
            classifier_predictor.ensure_loaded()
            semantic_model_manager.ensure_initialized()
            self._unsubscribe_transcripts = transcript_store.subscribe(self._on_transcript_segment)

    def stop(self) -> None:
        with self._lock:
            if self._unsubscribe_transcripts is not None:
                self._unsubscribe_transcripts()
                self._unsubscribe_transcripts = None

    def status(self) -> SenseStatusResponse:
        clf_ok = classifier_predictor.is_loaded
        sem_ok = semantic_model_manager.available
        status = "available" if (clf_ok and sem_ok) else "degraded"
        return SenseStatusResponse(
            status=status,  # type: ignore[arg-type]
            engine_version="sense-v1",
            classifier_loaded=clf_ok,
            semantic_available=sem_ok,
            semantic_reason=semantic_model_manager.reason,
            active_sessions=temporal_memory.active_session_count(),
        )

    def clear_session_state(self, protection_session_id: str) -> None:
        """Immediately invalidate in-flight jobs and clear session transcript/risk memory."""
        session_lifecycle.bump_generation(protection_session_id)
        transcript_store.clear_session(protection_session_id)
        temporal_memory.clear_session(protection_session_id)

    def _on_transcript_segment(self, segment: TranscriptSegment) -> None:
        gen_at_submit = session_lifecycle.current_generation(segment.protection_session_id)
        try:
            self._executor.submit(self.process_segment, segment, gen_at_submit)
        except RuntimeError:
            pass

    def process_segment(
        self,
        segment: TranscriptSegment,
        expected_generation: int | None = None,
    ) -> RiskAssessment | None:
        t0 = time.monotonic()
        ps_id = segment.protection_session_id

        if (
            expected_generation is not None
            and session_lifecycle.current_generation(ps_id) != expected_generation
        ):
            return None

        db = get_session_factory()()
        try:
            authorized, pref_locale, _ = is_monitoring_authorized(db, protection_session_id=ps_id)
        finally:
            db.close()

        if not authorized:
            self.clear_session_state(ps_id)
            return None

        if temporal_memory.is_duplicate_segment(ps_id, segment.segment_id):
            return temporal_memory.get_latest(ps_id)

        norm = normalize_text(segment.text)
        ctx = analyze_context(norm.normalized)
        lang = segment.language or (norm.detected_scripts[0] if norm.detected_scripts else "auto")
        evidence = extract_behavioural_signals(
            norm=norm,
            ctx=ctx,
            segment_id=segment.segment_id,
            speaker=segment.speaker,
            language=lang,
            start_ms=segment.start_ms,
            end_ms=segment.end_ms,
        )

        # Combine recent context window from Module 04 for classifier/semantic analysis.
        recent_segs = transcript_store.get_window(ps_id)
        context_text = " ".join(s.text for s in recent_segs[-4:]) if recent_segs else segment.text
        clf_support = classifier_predictor.predict(context_text)
        sem_support = evaluate_semantic_similarity(context_text)

        # Re-check generation & authorization before mutating memory or publishing events.
        if (
            expected_generation is not None
            and session_lifecycle.current_generation(ps_id) != expected_generation
        ):
            return None

        decayed_signals, recent_evidence = temporal_memory.record_segment_signals(
            protection_session_id=ps_id,
            segment_id=segment.segment_id,
            speaker=segment.speaker,
            quality=segment.quality,
            evidence_items=evidence,
        )
        latency_ms = int((time.monotonic() - t0) * 1000)

        assessment = fuse_risk_assessment(
            protection_session_id=ps_id,
            call_id=segment.call_id,
            speaker=segment.speaker,
            quality=segment.quality,
            preferred_warning_language=pref_locale,
            decayed_signals=decayed_signals,
            recent_evidence=recent_evidence,
            context_codes=ctx.context_codes,
            classifier_support=clf_support,
            semantic_support=sem_support,
            processing_latency_ms=latency_ms,
        )

        # Final generation guard so stale inference cannot overwrite newer state or emit.
        if (
            expected_generation is not None
            and session_lifecycle.current_generation(ps_id) != expected_generation
        ):
            return None

        temporal_memory.update_assessment(ps_id, assessment)
        should_emit, escalated = temporal_memory.should_emit_event(ps_id, assessment)
        if should_emit:
            event_type = "risk.escalated" if escalated else "risk.updated"
            sense_events.publish(
                RiskEvent(event_type=event_type, assessment=assessment, authorized=True)
            )
        return assessment

    def analyze_stateless(
        self, *, text: str, language: str = "auto", speaker: str = "caller"
    ) -> RiskAssessment:
        """Stateless single-utterance evaluation helper (dev/eval only)."""
        t0 = time.monotonic()
        norm = normalize_text(text)
        ctx = analyze_context(norm.normalized)
        seg_id = str(uuid.uuid4())
        evidence = extract_behavioural_signals(
            norm=norm,
            ctx=ctx,
            segment_id=seg_id,
            speaker=speaker,
            language=language,
            start_ms=0,
            end_ms=0,
        )
        decayed: dict[str, float] = {}
        for item in evidence:
            if item.negated_or_educational:
                continue
            spk_factor = 1.0 if speaker in ("caller", "mixed") else 0.35
            str_factor = (
                1.0 if item.strength == "strong" else (0.75 if item.strength == "moderate" else 0.4)
            )
            decayed[item.signal.value] = round(spk_factor * str_factor, 3)

        clf_support = classifier_predictor.predict(text)
        sem_support = evaluate_semantic_similarity(text)
        latency_ms = int((time.monotonic() - t0) * 1000)

        return fuse_risk_assessment(
            protection_session_id="stateless-eval",
            call_id=None,
            speaker=speaker,
            quality="usable",
            preferred_warning_language="en-IN",
            decayed_signals=decayed,
            recent_evidence=evidence,
            context_codes=ctx.context_codes,
            classifier_support=clf_support,
            semantic_support=sem_support,
            processing_latency_ms=latency_ms,
        )


sense_engine = RukoSenseEngine()
