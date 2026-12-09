"""Shared pytest setup (Agent 6: Testing).

Every test runs OFFLINE: the Anthropic API key is removed from the environment,
logging is switched off, and ``app.llm._client`` is replaced by a stub that
fails the test if anything tries to build a real API client. No test can make
a network call to the Anthropic API.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app import llm  # noqa: E402  (imports .env via python-dotenv; key removed below)


@pytest.fixture(autouse=True)
def _offline_guard(monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.delenv("ANTHROPIC_AUTH_TOKEN", raising=False)
    monkeypatch.setenv("ANC_DISABLE_LOG", "1")
    monkeypatch.setattr(llm, "_CLIENT", None)

    def _no_real_client():
        raise AssertionError("A test tried to create a real Anthropic client (no API calls allowed)")

    monkeypatch.setattr(llm, "_client", _no_real_client)
    yield
