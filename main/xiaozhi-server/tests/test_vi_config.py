from __future__ import annotations

import re
import sys

import pytest
import yaml

from config.config_loader import merge_configs, read_config
from scripts.vi.render_config import render

HAN = re.compile(r"[一-鿿]")


def test_render_lmstudio(tmp_path):
    out = tmp_path / ".config.yaml"
    render("lmstudio", out, None, asr="MlxWhisper")
    cfg = merge_configs(read_config("config.yaml"), read_config(out))
    assert cfg["selected_module"]["ASR"] == "MlxWhisper"
    assert cfg["server"]["port"] == 8010
    assert cfg["selected_module"]["LLM"] == "LMStudioLLM"
    assert cfg["LLM"]["LMStudioLLM"]["base_url"] == "http://127.0.0.1:1234/v1"
    assert cfg["LLM"]["LMStudioLLM"]["model_name"] == "gemma-4-e4b-it"
    assert cfg["TTS"]["EdgeTTS"]["voice"] == "vi-VN-HoaiMyNeural"
    assert cfg["TTS"]["EdgeTTS"]["language"] == "Tiếng Việt"
    assert cfg["prompt_template"] == "agent-base-prompt.vi.txt"
    assert "tạm biệt" in cfg["exit_commands"]


def test_render_hetsach_requires_key(tmp_path):
    with pytest.raises(ValueError):
        render("hetsach", tmp_path / "c.yaml", None)


def test_render_hetsach(tmp_path):
    out = tmp_path / "c.yaml"
    render("hetsach", out, "k-123", model="m1", asr="FasterWhisper")
    cfg = read_config(out)
    assert cfg["selected_module"]["LLM"] == "HetsachLLM"
    assert cfg["LLM"]["HetsachLLM"]["api_key"] == "k-123"
    assert cfg["LLM"]["HetsachLLM"]["model_name"] == "m1"
    assert oct(out.stat().st_mode)[-3:] == "600"


def test_no_chinese_in_vi_keys(tmp_path):
    out = tmp_path / ".config.yaml"
    render("lmstudio", out, None)
    cfg = read_config(out)
    for k in ["prompt", "system_error_response", "exit_commands", "wakeup_words", "end_prompt"]:
        assert not HAN.search(str(cfg[k])), k


def test_lmstudio_disables_reasoning(tmp_path):
    out = tmp_path / ".config.yaml"
    render("lmstudio", out, None)
    assert read_config(out)["LLM"]["LMStudioLLM"]["extra_body"] == {"reasoning_effort": "none"}


def test_openai_provider_merges_extra_body():
    from core.providers.llm.openai.openai import LLMProvider
    p = LLMProvider({"model_name": "m", "base_url": "http://127.0.0.1:1/v1", "api_key": "x",
                     "extra_body": {"reasoning_effort": "none"}})
    params: dict = {}
    p._apply_chat_template_kwargs(params)
    assert params["extra_body"]["reasoning_effort"] == "none"
