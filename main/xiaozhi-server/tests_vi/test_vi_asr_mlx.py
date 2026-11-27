from __future__ import annotations

import os
import sys
from types import SimpleNamespace

import pytest

from tests_vi.vi_fixtures import make_vi_wav_async, wav_pcm

pytestmark = pytest.mark.skipif(sys.platform != "darwin", reason="mlx is macOS only")


if sys.platform == "darwin":
    # import outside the event loop: config/settings.py calls asyncio.run() at import time
    from core.providers.asr.mlx_whisper import ASRProvider

SENTENCE = "Bây giờ là mấy giờ, mở YouTube giúp tôi"


def _provider(tmp_path):
    return ASRProvider({"language": "vi", "output_dir": str(tmp_path)}, True)


async def test_mlx_whisper_vietnamese_from_pcm(tmp_path):
    wav = await make_vi_wav_async(SENTENCE, tmp_path / "q.wav")
    pcm = wav_pcm(wav)
    p = _provider(tmp_path)
    text, _ = await p.speech_to_text([pcm], "s1", SimpleNamespace(pcm_bytes=pcm, file_path=None))
    t = text.lower()
    assert "giờ" in t and "youtube" in t


async def test_mlx_whisper_vietnamese_from_file(tmp_path):
    wav = await make_vi_wav_async(SENTENCE, tmp_path / "q.wav")
    p = _provider(tmp_path)
    text, path = await p.speech_to_text([], "s1", SimpleNamespace(pcm_bytes=None, file_path=str(wav)))
    assert "giờ" in text.lower()
    assert path == str(wav)


async def test_mlx_whisper_missing_artifacts_returns_empty(tmp_path):
    assert await _provider(tmp_path).speech_to_text([], "s1", None) == ("", None)


async def test_mlx_whisper_ignores_short_tap(tmp_path):
    pcm = b"\x00\x00" * int(16000 * 0.2)
    text, _ = await _provider(tmp_path).speech_to_text([pcm], "s1", SimpleNamespace(pcm_bytes=pcm, file_path=None))
    assert text == ""


async def test_mlx_whisper_silence_gives_no_text(tmp_path):
    import numpy as np
    noise = (np.random.default_rng(0).normal(0, 300, 16000 * 2)).astype(np.int16).tobytes()  # 2 s low noise
    text, _ = await _provider(tmp_path).speech_to_text([noise], "s1", SimpleNamespace(pcm_bytes=noise, file_path=None))
    assert len(text) < 15, text
