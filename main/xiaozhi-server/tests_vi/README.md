Real-model tests for the `vi` branch (whisper, LM Studio, e2e). They live outside
`tests/` because `tests/conftest.py` shims torch and the network layer.

Run: `.venv/bin/pytest tests_vi -q -p asyncio --asyncio-mode=auto`
