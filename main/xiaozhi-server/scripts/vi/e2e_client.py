"""End-to-end XiaoZhi protocol client (reference for the tina C client).

Speaks a Vietnamese sentence (edge-tts) into the server as a push-to-talk turn and
prints what comes back.

  .venv/bin/python scripts/vi/e2e_client.py --url ws://127.0.0.1:8010/xiaozhi/v1/ --text "Bây giờ là mấy giờ"
  .venv/bin/python scripts/vi/e2e_client.py --url ... --short          # 0.2 s of silence
  .venv/bin/python scripts/vi/e2e_client.py --url ... --save reply.pcm  # raw s16le mono reply audio

Exit 0 on success (normal: stt non-empty, llm text, tts audio received;
--short: no crash, connection stays sane).
"""
from __future__ import annotations

import argparse
import asyncio
import json
import re
import sys
import time
import uuid
from pathlib import Path

import opuslib_next as opuslib
import websockets

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from tests_vi.vi_fixtures import make_vi_wav_async, wav_pcm  # noqa: E402

RATE = 16000
FRAME_MS = 60
FRAME_SAMPLES = RATE * FRAME_MS // 1000
HAN = re.compile(r"[一-鿿]")


def opus_frames(pcm: bytes) -> list[bytes]:
    enc = opuslib.Encoder(RATE, 1, opuslib.APPLICATION_VOIP)
    step = FRAME_SAMPLES * 2
    out = []
    for i in range(0, len(pcm), step):
        chunk = pcm[i : i + step]
        if len(chunk) < step:
            chunk += b"\x00" * (step - len(chunk))
        out.append(enc.encode(chunk, FRAME_SAMPLES))
    return out


async def run(url: str, pcm: bytes, timeout: float, save: str | None) -> dict:
    headers = {
        "Device-Id": "aa:bb:cc:dd:ee:ff",
        "Client-Id": str(uuid.uuid4()),
        "Protocol-Version": "1",
    }
    res = {"stt": "", "llm": [], "tts_text": [], "tts_frames": 0, "first_audio_ms": None, "errors": []}
    async with websockets.connect(url, additional_headers=headers, max_size=None) as ws:
        await ws.send(json.dumps({"type": "hello", "version": 1, "transport": "websocket",
                                  "audio_params": {"format": "opus", "sample_rate": RATE, "channels": 1,
                                                   "frame_duration": FRAME_MS}}))
        hello = json.loads(await asyncio.wait_for(ws.recv(), 10))
        assert hello.get("type") == "hello", hello
        out_rate = hello.get("audio_params", {}).get("sample_rate", 24000)
        dec = opuslib.Decoder(out_rate, 1)
        pcm_out = bytearray()

        await ws.send(json.dumps({"type": "listen", "state": "start", "mode": "manual"}))
        for f in opus_frames(pcm):
            await ws.send(f)
            await asyncio.sleep(FRAME_MS / 1000)  # real-time pacing
        await ws.send(json.dumps({"type": "listen", "state": "stop"}))
        t0 = time.time()

        deadline = t0 + timeout
        while time.time() < deadline:
            try:
                msg = await asyncio.wait_for(ws.recv(), deadline - time.time())
            except asyncio.TimeoutError:
                break
            if isinstance(msg, bytes):
                if res["first_audio_ms"] is None:
                    res["first_audio_ms"] = int((time.time() - t0) * 1000)
                res["tts_frames"] += 1
                if save:
                    pcm_out += dec.decode(msg, out_rate * FRAME_MS // 1000)
                continue
            m = json.loads(msg)
            t = m.get("type")
            if t == "stt":
                res["stt"] = m.get("text", "")
            elif t == "llm":
                res["llm"].append(m.get("text", ""))
            elif t == "tts":
                if m.get("state") == "sentence_start":
                    res["tts_text"].append(m.get("text", ""))
                if m.get("state") == "stop":
                    break
        if save:
            Path(save).write_bytes(bytes(pcm_out))
            res["saved_rate"] = out_rate
    res["elapsed_ms"] = int((time.time() - t0) * 1000)
    return res


async def amain() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", default="ws://127.0.0.1:8010/xiaozhi/v1/")
    ap.add_argument("--text", default="Bây giờ là mấy giờ")
    ap.add_argument("--short", action="store_true")
    ap.add_argument("--timeout", type=float, default=30)
    ap.add_argument("--save")
    a = ap.parse_args()

    if a.short:
        pcm = b"\x00\x00" * int(RATE * 0.2)
    else:
        wav = await make_vi_wav_async(a.text, Path("tmp") / "e2e_q.wav")
        pcm = wav_pcm(wav)

    r = await run(a.url, pcm, 8 if a.short else a.timeout, a.save)
    text_all = r["stt"] + "".join(r["llm"]) + "".join(r["tts_text"])
    print(f"stt={r['stt']!r}")
    print(f"llm={''.join(r['llm'])!r}")
    print(f"tts_text={' '.join(r['tts_text'])!r}")
    print(f"tts_frames={r['tts_frames']} first_audio_ms={r['first_audio_ms']} elapsed_ms={r['elapsed_ms']}")
    if HAN.search(text_all):
        print("FAIL: Chinese text in reply")
        return 1
    if a.short:
        return 0
    ok = bool(r["stt"].strip()) and r["tts_frames"] > 0 and bool(r["tts_text"])
    print("OK" if ok else "FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(asyncio.run(amain()))
