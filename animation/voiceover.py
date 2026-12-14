"""Free AI neural voiceover synthesis and disk caching via edge-tts."""

import asyncio
import hashlib
import os
import subprocess
from pathlib import Path
from typing import Tuple

import edge_tts

DEFAULT_VOICE = "en-US-AndrewMultilingualNeural"
DEFAULT_RATE = "+0%"
SOUNDS_DIR = Path(__file__).resolve().parent / "sounds"


def is_voice_enabled() -> bool:
    """Return whether AI voiceover is enabled via environment configuration."""
    return os.environ.get("NETSTATS_VOICE_ENABLED", "1").strip().lower() not in {"0", "false", "no", "off"}


def get_voice_config() -> Tuple[str, str]:
    """Return active (voice, rate) from environment variables or defaults."""
    voice = os.environ.get("NETSTATS_VOICE", DEFAULT_VOICE).strip() or DEFAULT_VOICE
    rate = os.environ.get("NETSTATS_VOICE_RATE", DEFAULT_RATE).strip() or DEFAULT_RATE
    return voice, rate


async def _generate_audio(text: str, voice: str, rate: str, output_path: Path) -> None:
    communicate = edge_tts.Communicate(text=text, voice=voice, rate=rate)
    await communicate.save(str(output_path))


def get_audio_duration(audio_path: Path) -> float:
    """Measure exact audio clip duration in seconds using ffprobe."""
    result = subprocess.run(
        [
            "ffprobe",
            "-v",
            "error",
            "-show_entries",
            "format=duration",
            "-of",
            "default=noprint_wrappers=1:nokey=1",
            str(audio_path),
        ],
        capture_output=True,
        text=True,
        check=True,
    )
    return float(result.stdout.strip())


def synthesize_clip(text: str, voice: str = "", rate: str = "") -> Tuple[Path, float]:
    """Synthesize (or reuse cached) MP3 narration clip and return (path, duration_seconds)."""
    default_voice, default_rate = get_voice_config()
    active_voice = voice or default_voice
    active_rate = rate or default_rate

    SOUNDS_DIR.mkdir(parents=True, exist_ok=True)
    digest = hashlib.sha256(f"{active_voice}|{active_rate}|{text}".encode("utf-8")).hexdigest()[:16]
    clip_path = SOUNDS_DIR / f"vo_{digest}.mp3"

    if not clip_path.exists() or clip_path.stat().st_size == 0:
        asyncio.run(_generate_audio(text, active_voice, active_rate, clip_path))

    duration = get_audio_duration(clip_path)
    return clip_path, duration
