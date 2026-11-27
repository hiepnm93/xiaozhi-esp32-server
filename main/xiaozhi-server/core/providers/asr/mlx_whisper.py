"""Local Whisper ASR on Apple Silicon (Metal) via mlx-whisper.

Config:
  type: mlx_whisper
  model_name: mlx-community/whisper-large-v3-turbo   # HF repo or local path
  language: vi
  output_dir: tmp/
"""
import asyncio
import os
import time
from typing import List, Optional, Tuple

import numpy as np

from config.logger import setup_logging
from core.providers.asr.base import ASRProviderBase
from core.providers.asr.dto.dto import InterfaceType

TAG = __name__
logger = setup_logging()

DEFAULT_MODEL = "mlx-community/whisper-large-v3-turbo"
MIN_SECONDS = 0.4          # shorter clips are treated as an accidental tap
MIN_SPEECH_SECONDS = 0.3   # silero must find at least this much speech
NO_SPEECH_PROB = 0.6       # drop segments whisper itself thinks are not speech
# Phrases whisper invents on silence/noise in Vietnamese (YouTube outro style)
HALLUCINATIONS = ("theo dõi", "subscribe", "đăng ký kênh", "ghiền mì gõ", "hẹn gặp lại các bạn")

_vad_model = None


def speech_seconds(audio: np.ndarray) -> float:
    """Seconds of speech in 16 kHz float32 audio according to Silero VAD."""
    global _vad_model
    import torch
    from silero_vad import get_speech_timestamps, load_silero_vad

    if _vad_model is None:
        _vad_model = load_silero_vad()
    ts = get_speech_timestamps(torch.from_numpy(audio), _vad_model, sampling_rate=16000)
    return sum(t["end"] - t["start"] for t in ts) / 16000


def keep_segment(seg: dict) -> bool:
    """Filter whisper hallucinations on silence/noise."""
    return not (seg.get("no_speech_prob", 0) > NO_SPEECH_PROB and seg.get("avg_logprob", 0) < -0.7)


class ASRProvider(ASRProviderBase):
    def __init__(self, config: dict, delete_audio_file: bool):
        super().__init__()
        self.interface_type = InterfaceType.LOCAL
        self.model = config.get("model_name") or DEFAULT_MODEL
        self.language = config.get("language") or "vi"
        self.output_dir = config.get("output_dir") or "tmp/"
        self.delete_audio_file = delete_audio_file
        self._lock = asyncio.Lock()  # mlx is not safe for concurrent transcribe calls

    def requires_file(self) -> bool:
        return False

    def _model_path(self) -> str:
        """Local snapshot path; download only when not cached (avoids a network check per call)."""
        if os.path.isdir(self.model):
            return self.model
        from huggingface_hub import snapshot_download

        try:
            path = snapshot_download(self.model, local_files_only=True)
        except Exception:
            path = snapshot_download(self.model)
        self.model = path
        return path

    def _transcribe(self, audio) -> str:
        import mlx_whisper

        start = time.time()
        result = mlx_whisper.transcribe(
            audio, path_or_hf_repo=self._model_path(), language=self.language, verbose=None
        )
        text = "".join(
            seg.get("text", "")
            for seg in result.get("segments") or []
            if keep_segment(seg) and not any(h in seg.get("text", "").lower() for h in HALLUCINATIONS)
        ).strip()
        logger.bind(tag=TAG).info(f"mlx_whisper {time.time() - start:.2f}s: {text}")
        return text

    async def speech_to_text(
        self, opus_data: List[bytes], session_id: str, artifacts=None
    ) -> Tuple[Optional[str], Optional[str]]:
        if artifacts is None:
            return "", None
        file_path = getattr(artifacts, "file_path", None)
        pcm = getattr(artifacts, "pcm_bytes", None)
        try:
            if pcm:
                if len(pcm) < MIN_SECONDS * 16000 * 2:
                    return "", file_path
                audio = np.frombuffer(pcm, dtype=np.int16).astype(np.float32) / 32768.0
                speech = await asyncio.to_thread(speech_seconds, audio)
                if speech < MIN_SPEECH_SECONDS:
                    logger.bind(tag=TAG).info(f"no speech detected ({speech:.2f}s), skip ASR")
                    return "", file_path
            elif file_path:
                audio = file_path
            else:
                return "", None
            async with self._lock:
                text = await asyncio.to_thread(self._transcribe, audio)
            return text, file_path
        except Exception as e:
            logger.bind(tag=TAG).error(f"mlx_whisper failed: {e}")
            return "", None
