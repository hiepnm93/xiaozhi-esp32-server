"""Render config/vi/config.vi.yaml into a host-specific data/.config.yaml.

Usage:
  python scripts/vi/render_config.py lmstudio [out] [--model gemma-4-e4b-it] [--asr MlxWhisper|FasterWhisper]
  HETSACH_API_KEY=... python scripts/vi/render_config.py hetsach [out] --model <name> [--asr FasterWhisper]
The API key is read from the environment and never printed.
"""
from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TEMPLATE = ROOT / "config" / "vi" / "config.vi.yaml"


def render(llm: str, out: Path, api_key: str | None, model: str | None = None, asr: str | None = None) -> None:
    if llm not in ("lmstudio", "hetsach"):
        raise ValueError(f"unknown llm: {llm}")
    if llm == "hetsach" and not api_key:
        raise ValueError("hetsach needs an API key (env HETSACH_API_KEY)")
    asr = asr or ("MlxWhisper" if sys.platform == "darwin" else "FasterWhisper")
    s = TEMPLATE.read_text(encoding="utf-8")
    s = s.replace("__ASR__", asr)
    s = s.replace("__LLM__", "LMStudioLLM" if llm == "lmstudio" else "HetsachLLM")
    s = s.replace("__LMSTUDIO_MODEL__", (model if llm == "lmstudio" else None) or "gemma-4-e4b-it")
    s = s.replace("__HETSACH_MODEL__", (model if llm == "hetsach" else None) or "gpt-4o-mini")
    s = s.replace("__HETSACH_KEY__", api_key or "unset")
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(s, encoding="utf-8")
    os.chmod(out, 0o600)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("llm", choices=["lmstudio", "hetsach"])
    ap.add_argument("out", nargs="?", default=str(ROOT / "data" / ".config.yaml"))
    ap.add_argument("--model")
    ap.add_argument("--asr")
    a = ap.parse_args()
    render(a.llm, Path(a.out), os.environ.get("HETSACH_API_KEY"), a.model, a.asr)
    print(f"wrote {a.out} (llm={a.llm})")


if __name__ == "__main__":
    main()
