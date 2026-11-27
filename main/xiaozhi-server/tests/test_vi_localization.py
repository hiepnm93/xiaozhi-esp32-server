"""Vietnamese localization guard (branch `vi`).

Checks that files on the active code path have no Chinese text in string
literals the user hears/sees or the LLM reads. Logs, comments and docstrings
are intentionally left untouched to keep upstream merges cheap.
"""
from __future__ import annotations

import ast
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
HAN = re.compile(r"[一-鿿]")

ACTIVE_FILES = [
    "core/handle/helloHandle.py",
    "core/connection.py",
    "core/providers/llm/system_prompt.py",
    "core/utils/dialogue.py",
    "core/handle/intentHandler.py",
    "core/providers/tools/unified_tool_handler.py",
    "core/providers/tools/unified_tool_manager.py",
    "core/providers/tools/server_plugins/plugin_executor.py",
    "plugins_func/functions/handle_exit_intent.py",
    "plugins_func/functions/get_time.py",
    "plugins_func/functions/change_role.py",
    "app.py",
]

# Placeholder sentinels compared against upstream config values / Chinese source names; must stay.
ALLOWED = {
    ("app.py", "你"),
    ("app.py", "你的接入点 websocket地址"),
    ("core/providers/tools/unified_tool_handler.py", "你的"),
    ("core/providers/tools/server_plugins/plugin_executor.py", "澎湃新闻;百度热搜;财联社"),
}

_LOG_FUNCS = {"debug", "info", "warning", "warn", "error", "exception", "critical", "log"}


def _is_log_call(node: ast.Call) -> bool:
    f = node.func
    return isinstance(f, ast.Attribute) and f.attr in _LOG_FUNCS


def _is_exception(node: ast.Call) -> bool:
    f = node.func
    name = f.id if isinstance(f, ast.Name) else getattr(f, "attr", "")
    return name.endswith("Exception") or name.endswith("Error")


def chinese_user_strings(path: str | Path) -> list[tuple[int, str]]:
    """String constants containing Chinese, excluding docstrings, log calls and raised exceptions."""
    src = (ROOT / path).read_text(encoding="utf-8")
    tree = ast.parse(src)
    skip: set[int] = set()
    for node in ast.walk(tree):
        # bare string statements = docstrings / inline "comments"
        if isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant):
            skip.add(id(node.value))
        if isinstance(node, ast.Call) and (_is_log_call(node) or _is_exception(node)):
            for sub in ast.walk(node):
                skip.add(id(sub))
    out = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Constant) and isinstance(node.value, str) and id(node) not in skip:
            if HAN.search(node.value) and (str(path), node.value) not in ALLOWED:
                out.append((node.lineno, node.value[:60]))
    return sorted(out)


@pytest.mark.parametrize("path", ACTIVE_FILES)
def test_no_chinese_user_strings(path):
    assert chinese_user_strings(path) == []


def test_prompt_has_vietnamese_farewells():
    txt = (ROOT / "agent-base-prompt.vi.txt").read_text(encoding="utf-8")
    for w in ["tạm biệt", "ngủ ngon"]:
        assert w in txt
