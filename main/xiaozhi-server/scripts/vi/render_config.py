"""Render config/vi/config.vi.yaml into a host-specific data/.config.yaml.

Usage:
  python scripts/vi/render_config.py [out] [--model gemma-4-e4b-it] [--asr MlxWhisper|FasterWhisper]
"""
from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TEMPLATE = ROOT / "config" / "vi" / "config.vi.yaml"


def render(out: Path, model: str | None = None, asr: str | None = None) -> None:
    asr = asr or ("MlxWhisper" if sys.platform == "darwin" else "FasterWhisper")
    s = TEMPLATE.read_text(encoding="utf-8")
    s = s.replace("__ASR__", asr)
    s = s.replace("__LLM__", "LMStudioLLM")
    s = s.replace("__LMSTUDIO_MODEL__", model or "gemma-4-e4b-it")
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(s, encoding="utf-8")
    os.chmod(out, 0o600)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("out", nargs="?", default=str(ROOT / "data" / ".config.yaml"))
    ap.add_argument("--model")
    ap.add_argument("--asr")
    a = ap.parse_args()
    render(Path(a.out), a.model, a.asr)
    print(f"wrote {a.out}")


if __name__ == "__main__":
    main()
