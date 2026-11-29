"""RUKO Voice — Authenticated binary/control audio WebSocket (/ws/audio/{protection_session_id})."""

from __future__ import annotations

import asyncio
import json
import uuid

from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from pydantic import ValidationError

from app.communication.authorization import authenticate_websocket
from app.core.config import settings
from app.core.features import is_phase3_enabled
from app.database.session import get_session_factory
from app.guardian.events import guardian_events
from app.interrupt.engine import interrupt_engine
from app.interrupt.events import InterruptEvent, interrupt_events
from app.interrupt.schemas import InterventionClientEvent
from app.sense.authorization import session_lifecycle
from app.sense.engine import sense_engine
from app.sense.events import RiskEvent, sense_events
from app.takeover.engine import takeover_engine
from app.takeover.events import takeover_events
from app.takeover.schemas import TakeoverClientEvent
from app.voice.audio_buffer import BoundedAudioBuffer
from app.voice.authorization import validate_audio_stream_authorization
from app.voice.inference_worker import run_transcription_job
from app.voice.model_manager import model_manager
from app.voice.schemas import (
    AudioControlMessage,
    AudioSourceType,
    AudioStartMessage,
    TranscriptSegment,
    speaker_for_source,
)
from app.voice.transcript_store import transcript_store
from app.voice.vad import StreamVadSegmenter

voice_ws_router = APIRouter()

MAX_BINARY_FRAME_BYTES = 65536
MAX_PENDING_JOBS = 2


async def _send_voice_error(websocket: WebSocket, code: str, message: str) -> None:
    try:
        await websocket.send_json(
            {"type": "audio.error", "payload": {"code": code, "message": message}}
        )
    except Exception:
        pass


@voice_ws_router.websocket("/ws/audio/{protection_session_id}")
async def audio_stream_websocket(websocket: WebSocket, protection_session_id: str) -> None:
    """
    Authenticated binary PCM16 + JSON control WebSocket for local STT.
    Rejects unauthenticated or unauthorized sessions before accepting audio.
    """
    db = get_session_factory()()
    try:
        auth = authenticate_websocket(websocket, db)
    finally:
        db.close()

    if auth is None:
        await websocket.close(code=4401, reason="Authentication required")
        return

    await websocket.accept()
    user_id = auth.user.id
    auth_session_id = auth.session.id

    buffer = BoundedAudioBuffer(
        sample_rate=settings.ruko_audio_sample_rate,
        max_seconds=settings.ruko_audio_max_buffer_seconds,
    )
    vad = StreamVadSegmenter(
        sample_rate=settings.ruko_audio_sample_rate,
        threshold=settings.ruko_vad_threshold,
        min_speech_ms=settings.ruko_vad_min_speech_ms,
        min_silence_ms=settings.ruko_vad_min_silence_ms,
        max_chunk_seconds=settings.ruko_vad_max_chunk_seconds,
    )

    started = False
    paused = False
    stopped = False
    source = AudioSourceType.AMBIENT_MICROPHONE
    call_id: str | None = None
    language = "auto"
    previous_text = ""
    pending_jobs = 0
    active_tasks: set[asyncio.Task[None]] = set()
    stream_generation = session_lifecycle.current_generation(protection_session_id)
    unregister_risk_ws = None
    unregister_interrupt_ws = None
    unregister_guardian_ws = None
    unregister_takeover_ws = None

    def _on_takeover_event(ev_type: str, payload: dict) -> None:
        if stopped:
            return
        asyncio.create_task(websocket.send_json({"type": ev_type, "payload": payload}))

    def _on_guardian_elder_event(ev_type: str, payload: dict) -> None:
        if stopped:
            return
        asyncio.create_task(websocket.send_json({"type": ev_type, "payload": payload}))

    def _on_interrupt_event(event: InterruptEvent) -> None:
        if stopped:
            return
        if event.event_type != "intervention.cancelled" and (
            session_lifecycle.current_generation(protection_session_id) != stream_generation
            or not event.authorized
        ):
            return
        asyncio.create_task(
            websocket.send_json({"type": event.event_type, "payload": event.payload})
        )

    def _on_risk_event(event: RiskEvent) -> None:
        if (
            stopped
            or session_lifecycle.current_generation(protection_session_id) != stream_generation
        ):
            return
        if not event.authorized:
            return
        asyncio.create_task(
            websocket.send_json(
                {
                    "type": event.event_type,
                    "payload": event.assessment.model_dump(mode="json"),
                }
            )
        )

    def _check_auth() -> tuple[bool, str | None]:
        check_db = get_session_factory()()
        try:
            return validate_audio_stream_authorization(
                check_db,
                user_id=user_id,
                auth_session_id=auth_session_id,
                protection_session_id=protection_session_id,
                source=source,
                call_id=call_id,
            )
        finally:
            check_db.close()

    async def _process_segment(
        samples_arr, start_ms: int, end_ms: int, captured_mono: float, vad_mode: str
    ) -> None:
        nonlocal pending_jobs, previous_text
        try:
            if stopped:
                return
            await websocket.send_json(
                {
                    "type": "voice.status",
                    "payload": {"state": "transcribing", "vad_mode": vad_mode},
                }
            )
            result = await run_transcription_job(
                samples_arr,
                language=language,
                captured_monotonic=captured_mono,
                previous_text=previous_text,
            )
            if stopped or result is None:
                return
            if session_lifecycle.current_generation(protection_session_id) != stream_generation:
                return
            ok, reason = _check_auth()
            if not ok:
                sense_engine.clear_session_state(protection_session_id)
                await _send_voice_error(websocket, "FORBIDDEN", reason or "Authorization revoked.")
                return

            previous_text = result.text
            seg = TranscriptSegment(
                segment_id=str(uuid.uuid4()),
                protection_session_id=protection_session_id,
                call_id=call_id,
                source=source,
                speaker=speaker_for_source(source),
                text=result.text,
                language=result.language,
                language_probability=result.language_probability,
                start_ms=start_ms,
                end_ms=end_ms,
                quality=result.quality,
                is_final=True,
                processing_latency_ms=result.total_latency_ms,
                vad_mode=vad_mode,
            )
            transcript_store.append(seg)
            await websocket.send_json(
                {"type": "transcript.segment", "payload": seg.model_dump(mode="json")}
            )
        except Exception:
            pass
        finally:
            pending_jobs = max(0, pending_jobs - 1)

    try:
        while not stopped:
            message = await websocket.receive()
            if message.get("type") == "websocket.disconnect":
                break

            text_data = message.get("text")
            bytes_data = message.get("bytes")

            if text_data is not None:
                if len(text_data.encode("utf-8")) > 8192:
                    await _send_voice_error(
                        websocket, "VALIDATION_ERROR", "Control message too large."
                    )
                    continue
                try:
                    raw = json.loads(text_data)
                except json.JSONDecodeError:
                    await _send_voice_error(websocket, "VALIDATION_ERROR", "Invalid JSON.")
                    continue

                if not started:
                    try:
                        init_msg = AudioStartMessage.model_validate(raw)
                    except ValidationError as exc:
                        await _send_voice_error(websocket, "VALIDATION_ERROR", str(exc))
                        break
                    source = init_msg.source
                    call_id = init_msg.call_id
                    language = init_msg.language.value

                    ok, reason = _check_auth()
                    if not ok:
                        await _send_voice_error(websocket, "FORBIDDEN", reason or "Unauthorized.")
                        await websocket.close(code=4403, reason=reason or "Unauthorized")
                        return

                    started = True
                    stream_generation = session_lifecycle.current_generation(protection_session_id)
                    unregister_risk_ws = sense_events.register_ws_listener(
                        protection_session_id,
                        asyncio.get_running_loop(),
                        _on_risk_event,
                    )
                    unregister_interrupt_ws = interrupt_events.register_ws_listener(
                        protection_session_id,
                        asyncio.get_running_loop(),
                        _on_interrupt_event,
                    )
                    if is_phase3_enabled():
                        unregister_guardian_ws = guardian_events.register_elder_session_hook(
                            protection_session_id,
                            asyncio.get_running_loop(),
                            _on_guardian_elder_event,
                        )
                        unregister_takeover_ws = takeover_events.register_ws_listener(
                            protection_session_id,
                            asyncio.get_running_loop(),
                            _on_takeover_event,
                        )
                    readiness = model_manager.readiness()
                    await websocket.send_json(
                        {
                            "type": "audio.ready",
                            "payload": {
                                "protection_session_id": protection_session_id,
                                "source": source.value,
                                "model_status": readiness.status,
                                "vad_mode": "silero"
                                if vad.vad_available
                                else "degraded_fixed_window",
                            },
                        }
                    )
                    await websocket.send_json(
                        {
                            "type": "sense.status",
                            "payload": sense_engine.status().model_dump(mode="json"),
                        }
                    )
                    continue

                if isinstance(raw, dict) and str(raw.get("type", "")).startswith("takeover."):
                    if not is_phase3_enabled():
                        await _send_voice_error(
                            websocket,
                            "CAPABILITY_UNAVAILABLE",
                            "Voice takeover is reserved for Round 3 and is disabled in Round 2.",
                        )
                        continue
                    try:
                        t_ev = TakeoverClientEvent.model_validate(raw)
                    except ValidationError:
                        await _send_voice_error(
                            websocket, "VALIDATION_ERROR", "Invalid takeover event."
                        )
                        continue
                    takeover_engine.handle_client_event(protection_session_id, t_ev)
                    continue

                if isinstance(raw, dict) and str(raw.get("type", "")).startswith("intervention."):
                    try:
                        client_ev = InterventionClientEvent.model_validate(raw)
                    except ValidationError:
                        await _send_voice_error(
                            websocket, "VALIDATION_ERROR", "Invalid intervention event."
                        )
                        continue
                    interrupt_engine.handle_client_event(protection_session_id, client_ev)
                    continue

                try:
                    ctrl = AudioControlMessage.model_validate(raw)
                except ValidationError:
                    await _send_voice_error(websocket, "VALIDATION_ERROR", "Invalid control event.")
                    continue

                if ctrl.type == "audio.pause":
                    paused = True
                    vad.reset()
                    buffer.clear()
                elif ctrl.type == "audio.resume":
                    paused = False
                elif ctrl.type == "audio.language" and ctrl.language is not None:
                    language = ctrl.language.value
                elif ctrl.type == "audio.stop":
                    if ctrl.reason == "graceful_complete":
                        flushed = vad.flush()
                        if flushed is not None and pending_jobs < MAX_PENDING_JOBS:
                            pending_jobs += 1
                            task = asyncio.create_task(
                                _process_segment(
                                    flushed.samples,
                                    flushed.start_ms,
                                    flushed.end_ms,
                                    flushed.captured_monotonic,
                                    flushed.vad_mode,
                                )
                            )
                            active_tasks.add(task)
                            task.add_done_callback(active_tasks.discard)
                        if active_tasks:
                            await asyncio.wait(list(active_tasks), timeout=15.0)
                        stopped = True
                        await websocket.close(code=1000, reason="Audio stream stopped")
                        break

                    # User stop or protection withdrawal: immediately suppress in-flight results & clear memory.
                    stopped = True
                    sense_engine.clear_session_state(protection_session_id)
                    interrupt_engine.clear_session(protection_session_id)
                    takeover_engine.clear_for_protection_session(
                        protection_session_id, reason="user_stop"
                    )
                    buffer.clear()
                    vad.reset()
                    for t in list(active_tasks):
                        if not t.done():
                            t.cancel()
                    await websocket.close(code=1000, reason="Monitoring stopped by user")
                    break

            elif bytes_data is not None:
                if not started:
                    await _send_voice_error(websocket, "BAD_REQUEST", "Send audio.start first.")
                    break
                if paused:
                    continue
                if len(bytes_data) > MAX_BINARY_FRAME_BYTES:
                    await _send_voice_error(websocket, "VALIDATION_ERROR", "Audio frame too large.")
                    continue

                ok, reason = _check_auth()
                if not ok:
                    stopped = True
                    await _send_voice_error(
                        websocket, "FORBIDDEN", reason or "Authorization revoked."
                    )
                    await websocket.close(code=4403, reason="Authorization revoked")
                    break

                prev_dropped = buffer.dropped_frames
                float_samples = buffer.push_pcm16(bytes_data)
                if buffer.dropped_frames > prev_dropped:
                    await websocket.send_json(
                        {
                            "type": "audio.backpressure",
                            "payload": {"dropped_frames": buffer.dropped_frames},
                        }
                    )

                in_speech, ready_segments = vad.feed(float_samples)
                buffer.pop_all()
                await websocket.send_json(
                    {
                        "type": "voice.status",
                        "payload": {
                            "state": "speech_detected" if in_speech else "listening",
                            "vad_mode": "silero" if vad.vad_available else "degraded_fixed_window",
                        },
                    }
                )

                for seg_ready in ready_segments:
                    if pending_jobs >= MAX_PENDING_JOBS:
                        await websocket.send_json(
                            {
                                "type": "audio.backpressure",
                                "payload": {"dropped_segment": True},
                            }
                        )
                        continue
                    pending_jobs += 1
                    task = asyncio.create_task(
                        _process_segment(
                            seg_ready.samples,
                            seg_ready.start_ms,
                            seg_ready.end_ms,
                            seg_ready.captured_monotonic,
                            seg_ready.vad_mode,
                        )
                    )
                    active_tasks.add(task)
                    task.add_done_callback(active_tasks.discard)
    except WebSocketDisconnect:
        pass
    finally:
        stopped = True
        if unregister_risk_ws is not None:
            unregister_risk_ws()
        if unregister_interrupt_ws is not None:
            unregister_interrupt_ws()
        if unregister_guardian_ws is not None:
            unregister_guardian_ws()
        if unregister_takeover_ws is not None:
            unregister_takeover_ws()
        for t in list(active_tasks):
            if not t.done():
                t.cancel()
        buffer.clear()
        vad.reset()
        sense_engine.clear_session_state(protection_session_id)
        interrupt_engine.clear_session(protection_session_id, cancel_active=False)
