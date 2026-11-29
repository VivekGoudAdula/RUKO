"""RUKO Takeover — Orchestration engine for authorized WebRTC voice takeover."""

from __future__ import annotations

import threading
import time
import uuid

from app.core.features import is_phase3_enabled
from app.database.session import get_session_factory
from app.sense.authorization import session_lifecycle
from app.takeover.authorization import validate_takeover_authorization
from app.takeover.config import MAX_CONTEXTUAL_RESPONSES, MAX_TAKEOVER_DURATION_SECONDS
from app.takeover.dialogue_policy import select_dialogue_intent_from_caller_text
from app.takeover.events import TakeoverEvent, takeover_events
from app.takeover.response_library import get_takeover_response, normalize_takeover_locale
from app.takeover.schemas import (
    DialogueIntent,
    TakeoverClientEvent,
    TakeoverScope,
    TakeoverSessionSnapshot,
    TakeoverState,
)
from app.takeover.state_machine import TakeoverSessionData, takeover_registry
from app.voice.schemas import AudioSourceType, TranscriptSegment
from app.voice.transcript_store import transcript_store


class RukoTakeoverEngine:
    """
    Manages call-scoped voice takeover: explicit elder authorization,
    caller-only transcript intent routing, bounded response limits, and safe disengagement.
    """

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._unsub_transcripts = None

    def start(self) -> None:
        if not is_phase3_enabled():
            return
        with self._lock:
            if self._unsub_transcripts is not None:
                return
            self._unsub_transcripts = transcript_store.subscribe(self._on_transcript)

    def stop(self) -> None:
        with self._lock:
            if self._unsub_transcripts is not None:
                self._unsub_transcripts()
                self._unsub_transcripts = None

    def authorize_takeover(
        self,
        *,
        user_id: str,
        user_role: str,
        call_id: str,
        scope: TakeoverScope,
        locale: str,
    ) -> tuple[TakeoverSessionSnapshot | None, str | None]:
        if not is_phase3_enabled():
            return None, "Voice takeover is reserved for Round 3 and is disabled in Round 2."
        db = get_session_factory()()
        try:
            ok, call, ps, err = validate_takeover_authorization(
                db, user_id=user_id, user_role=user_role, call_id=call_id
            )
        finally:
            db.close()

        if not ok or call is None or ps is None:
            return None, err or "Not authorized for voice takeover."

        gen = session_lifecycle.current_generation(ps.id)
        now = time.monotonic()
        takeover_id = str(uuid.uuid4())
        norm_locale = normalize_takeover_locale(locale or ps.preferred_locale)

        data = TakeoverSessionData(
            takeover_id=takeover_id,
            call_id=call.id,
            protection_session_id=ps.id,
            elder_id=user_id,
            session_generation=gen,
            scope=scope,
            locale=norm_locale,
            state=TakeoverState.AUTHORIZED,
            authorized_at_mono=now,
            expires_at_mono=now + MAX_TAKEOVER_DURATION_SECONDS,
        )
        # Ignore pre-existing transcript segments created before authorization.
        for existing_seg in transcript_store.get_window(ps.id):
            data.consumed_segment_ids.add(existing_seg.segment_id)

        timer = threading.Timer(
            MAX_TAKEOVER_DURATION_SECONDS, self._on_timeout, args=(call.id, takeover_id)
        )
        timer.daemon = True
        data.timer = timer
        takeover_registry.set_session(data)
        takeover_registry.transition(call.id, TakeoverState.PREPARING, expected_generation=gen)
        timer.start()

        self._publish(
            "takeover.authorized",
            data,
            extra={"scope": scope.value, "max_duration_seconds": MAX_TAKEOVER_DURATION_SECONDS},
        )
        return self.get_snapshot(call_id=call.id, protection_session_id=ps.id, eligible=True), None

    def cancel_takeover(
        self, *, call_id: str, reason: str = "user_cancelled"
    ) -> TakeoverSessionSnapshot | None:
        data = takeover_registry.get_by_call(call_id)
        if data is None:
            return None
        takeover_registry.cancel_timer(call_id)
        takeover_registry.transition(call_id, TakeoverState.CANCELLED)
        data.state = TakeoverState.CANCELLED
        self._publish("takeover.cancelled", data, extra={"reason": reason}, authorized=False)
        return self.get_snapshot(
            call_id=call_id, protection_session_id=data.protection_session_id, eligible=True
        )

    def clear_for_protection_session(
        self, protection_session_id: str, reason: str = "session_ended"
    ) -> None:
        data = takeover_registry.get_by_protection_session(protection_session_id)
        if data is not None and data.state not in (
            TakeoverState.COMPLETED,
            TakeoverState.CANCELLED,
            TakeoverState.FAILED,
        ):
            self.cancel_takeover(call_id=data.call_id, reason=reason)

    def handle_client_event(self, protection_session_id: str, ev: TakeoverClientEvent) -> None:
        if not is_phase3_enabled():
            return
        data = takeover_registry.get_by_protection_session(protection_session_id)
        if data is None:
            return
        if ev.takeover_id and ev.takeover_id != data.takeover_id:
            return

        gen = session_lifecycle.current_generation(protection_session_id)
        if gen != data.session_generation:
            self.cancel_takeover(call_id=data.call_id, reason="stale_generation")
            return

        if ev.type == "takeover.cancel":
            self.cancel_takeover(call_id=data.call_id, reason=ev.reason or "user_cancelled")
            return

        if ev.type == "takeover.track_replaced":
            if takeover_registry.transition(
                data.call_id, TakeoverState.ACTIVE, expected_generation=gen
            ):
                self._publish("takeover.started", data)
                self._request_response(data, DialogueIntent.ASSISTANT_DISCLOSURE)
        elif ev.type == "takeover.track_replace_failed":
            takeover_registry.cancel_timer(data.call_id)
            data.state = TakeoverState.FAILED
            self._publish(
                "takeover.failed", data, extra={"reason": ev.reason or "track_replace_failed"}
            )
        elif ev.type == "takeover.response_playing":
            takeover_registry.transition(
                data.call_id, TakeoverState.SPEAKING, expected_generation=gen
            )
            self._publish(
                "takeover.response_playing",
                data,
                extra={"response_id": ev.response_id, "intent": data.active_intent},
            )
        elif ev.type == "takeover.response_completed":
            finished_intent = data.active_intent
            data.active_response_id = None
            data.active_intent = None
            self._publish(
                "takeover.response_completed",
                data,
                extra={"response_id": ev.response_id, "intent": finished_intent},
            )
            if finished_intent == DialogueIntent.CALL_TERMINATION_NOTICE.value:
                self._publish(
                    "takeover.disengage_requested",
                    data,
                    extra={"auto_end_call": data.scope == TakeoverScope.SPEAK_AND_END_CALL},
                )
            elif data.contextual_responses_used >= MAX_CONTEXTUAL_RESPONSES:
                self._begin_disengage(data)
            else:
                takeover_registry.transition(
                    data.call_id, TakeoverState.ACTIVE, expected_generation=gen
                )
        elif ev.type == "takeover.restored":
            takeover_registry.cancel_timer(data.call_id)
            data.state = TakeoverState.COMPLETED
            self._publish("takeover.restored", data)
            self._publish("takeover.completed", data)
        elif ev.type == "takeover.restore_failed":
            takeover_registry.cancel_timer(data.call_id)
            data.state = TakeoverState.FAILED
            self._publish("takeover.failed", data, extra={"reason": ev.reason or "restore_failed"})

    def _on_transcript(self, segment: TranscriptSegment) -> None:
        if not is_phase3_enabled():
            return
        # Only respond to remote caller speech; never elder-local or mixed self-echo.
        if segment.source != AudioSourceType.WEBRTC_REMOTE:
            return
        data = takeover_registry.get_by_protection_session(segment.protection_session_id)
        if data is None or data.state != TakeoverState.ACTIVE:
            return
        if segment.segment_id in data.consumed_segment_ids:
            return
        data.consumed_segment_ids.add(segment.segment_id)

        if (
            session_lifecycle.current_generation(data.protection_session_id)
            != data.session_generation
        ):
            return
        if time.monotonic() >= data.expires_at_mono:
            self._begin_disengage(data)
            return
        if data.contextual_responses_used >= MAX_CONTEXTUAL_RESPONSES:
            self._begin_disengage(data)
            return

        intent = select_dialogue_intent_from_caller_text(
            caller_text=segment.text,
            segment_id=segment.segment_id,
            language=segment.language or "auto",
        )
        dedup_key = f"{data.takeover_id}:{intent.value}"
        if dedup_key in data.spoken_dedup_keys:
            intent = DialogueIntent.INDEPENDENT_VERIFICATION
            dedup_key = f"{data.takeover_id}:{intent.value}"
            if dedup_key in data.spoken_dedup_keys:
                self._begin_disengage(data)
                return

        data.spoken_dedup_keys.add(dedup_key)
        data.contextual_responses_used += 1
        self._request_response(data, intent)

    def _begin_disengage(self, data: TakeoverSessionData) -> None:
        if data.state in (
            TakeoverState.DISENGAGING,
            TakeoverState.RESTORING,
            TakeoverState.COMPLETED,
            TakeoverState.CANCELLED,
            TakeoverState.FAILED,
        ):
            return
        takeover_registry.transition(
            data.call_id, TakeoverState.DISENGAGING, expected_generation=data.session_generation
        )
        self._request_response(data, DialogueIntent.CALL_TERMINATION_NOTICE)

    def _on_timeout(self, call_id: str, takeover_id: str) -> None:
        data = takeover_registry.get_by_call(call_id)
        if data and data.takeover_id == takeover_id:
            self._begin_disengage(data)

    def _request_response(self, data: TakeoverSessionData, intent: DialogueIntent) -> None:
        # Revalidate live authorization before requesting any response.
        db = get_session_factory()()
        try:
            ok, _, _, _ = validate_takeover_authorization(
                db, user_id=data.elder_id, user_role="elder", call_id=data.call_id
            )
        finally:
            db.close()
        if not ok:
            self.cancel_takeover(call_id=data.call_id, reason="authorization_revoked")
            return

        asset = get_takeover_response(intent, data.locale)
        resp_id = str(uuid.uuid4())
        data.active_response_id = resp_id
        data.active_intent = intent.value
        self._publish(
            "takeover.response_requested",
            data,
            extra={
                "response_id": resp_id,
                "intent": intent.value,
                "locale": asset.locale,
                "spoken_text": asset.spoken_text,
                "audio_url": asset.audio_url,
                "dedup_key": f"{data.takeover_id}:{intent.value}:{resp_id}",
            },
        )

    def _publish(
        self,
        event_type: str,
        data: TakeoverSessionData,
        *,
        extra: dict | None = None,
        authorized: bool = True,
    ) -> None:
        payload = {
            "takeover_id": data.takeover_id,
            "call_id": data.call_id,
            "protection_session_id": data.protection_session_id,
            "session_generation": data.session_generation,
            "scope": data.scope.value,
            "state": data.state.value,
            "locale": data.locale,
            "timestamp_ms": int(time.time() * 1000),
        }
        if extra:
            payload.update(extra)
        takeover_events.publish(
            TakeoverEvent(
                event_type=event_type,
                call_id=data.call_id,
                protection_session_id=data.protection_session_id,
                payload=payload,
                authorized=authorized,
            )
        )

    def get_snapshot(
        self,
        *,
        call_id: str,
        protection_session_id: str,
        eligible: bool,
        ineligible_reason: str | None = None,
    ) -> TakeoverSessionSnapshot:
        data = takeover_registry.get_by_call(call_id)
        if data is None:
            return TakeoverSessionSnapshot(
                call_id=call_id,
                protection_session_id=protection_session_id,
                session_generation=session_lifecycle.current_generation(protection_session_id),
                state=TakeoverState.AVAILABLE if eligible else TakeoverState.UNAVAILABLE,
                eligible=eligible,
                ineligible_reason=ineligible_reason,
            )
        remaining = max(0, int(round(data.expires_at_mono - time.monotonic())))
        return TakeoverSessionSnapshot(
            takeover_id=data.takeover_id,
            call_id=data.call_id,
            protection_session_id=data.protection_session_id,
            session_generation=data.session_generation,
            scope=data.scope,
            state=data.state,
            locale=data.locale,
            contextual_responses_used=data.contextual_responses_used,
            max_contextual_responses=MAX_CONTEXTUAL_RESPONSES,
            remaining_seconds=remaining,
            eligible=eligible,
            ineligible_reason=ineligible_reason,
        )


takeover_engine = RukoTakeoverEngine()
