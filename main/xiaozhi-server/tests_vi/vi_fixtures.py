"""Shared helpers for the Vietnamese branch tests."""
from __future__ import annotations

import asyncio
import subprocess
from pathlib import Path

import edge_tts

VOICE = "vi-VN-HoaiMyNeural"


async def make_vi_wav_async(text: str, path: Path) -> Path:
    """Synthesize Vietnamese speech with edge-tts, convert to 16 kHz mono s16 wav."""
    mp3 = Path(path).with_suffix(".mp3")
    await edge_tts.Communicate(text, VOICE).save(str(mp3))
    await asyncio.to_thread(subprocess.run, ["ffmpeg", "-y", "-loglevel", "error", "-i", str(mp3), "-ar", "16000",
                                              "-ac", "1", "-sample_fmt", "s16", str(path)], check=True)
    return Path(path)


def wav_pcm(path: Path) -> bytes:
    import wave
    with wave.open(str(path), "rb") as w:
        return w.readframes(w.getnframes())
