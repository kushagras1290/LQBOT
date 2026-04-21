"""OpenAI Whisper transcription for Exotel call recordings.

Never raises — returns "" on any failure so webhooks always advance cleanly.
Swap the _whisper_transcribe implementation for Cartesia or another STT
provider when ready; the public interface stays identical.
"""
from __future__ import annotations

import io
import logging

import requests
from openai import OpenAI

from .config import ExotelConfig

log = logging.getLogger(__name__)

_WHISPER_MODEL  = "whisper-1"
_AUDIO_FILENAME = "recording.mp3"
_AUDIO_MIME     = "audio/mpeg"


def transcribe_recording(
    recording_url: str,
    openai_api_key: str,
    exotel_cfg: ExotelConfig,
    download_timeout: int = 5,
    whisper_timeout: int = 8,
) -> str:
    """Download an Exotel recording and transcribe via OpenAI Whisper.

    Returns transcribed text or "" on any failure.
    """
    if not recording_url:
        log.debug("transcribe_recording: no recording_url — skipping")
        return ""
    if not openai_api_key:
        log.debug("transcribe_recording: OPENAI_API_KEY not set — skipping")
        return ""

    audio_bytes = _download_recording(recording_url, exotel_cfg, download_timeout)
    if not audio_bytes:
        return ""

    return _whisper_transcribe(audio_bytes, openai_api_key, whisper_timeout)


def _download_recording(
    url: str,
    exotel_cfg: ExotelConfig,
    timeout: int,
) -> bytes:
    """Download audio from Exotel.  Tries Basic Auth first, then unauthenticated."""
    try:
        resp = requests.get(
            url,
            auth=(exotel_cfg.api_key, exotel_cfg.api_token),
            timeout=timeout,
        )
        if resp.status_code == 401:
            log.debug("Authenticated download returned 401 — retrying without auth")
            resp = requests.get(url, timeout=timeout)
        resp.raise_for_status()
        if not resp.content:
            log.warning("Exotel recording download returned empty body: %s", url)
            return b""
        log.debug("Recording downloaded: %d bytes", len(resp.content))
        return resp.content
    except requests.exceptions.Timeout:
        log.warning("Timed out downloading Exotel recording (%ds): %s", timeout, url)
        return b""
    except requests.exceptions.RequestException as exc:
        log.warning("Failed to download Exotel recording: %s", exc)
        return b""


def _whisper_transcribe(audio_bytes: bytes, api_key: str, timeout: int) -> str:
    try:
        client = OpenAI(api_key=api_key, timeout=float(timeout))
        transcript = client.audio.transcriptions.create(
            model=_WHISPER_MODEL,
            file=(_AUDIO_FILENAME, io.BytesIO(audio_bytes), _AUDIO_MIME),
        )
        text = (transcript.text or "").strip()
        log.info("Whisper transcription completed: %r", text[:120])
        return text
    except Exception as exc:
        log.warning("Whisper transcription failed: %s", exc)
        return ""
