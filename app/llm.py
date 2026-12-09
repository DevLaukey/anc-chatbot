"""Layer 4: LLM answer generation with the Anthropic Python SDK.

- Model: ``claude-opus-5-5``.
- API key: read by the SDK from the ``ANTHROPIC_API_KEY`` environment variable.
  A ``.env`` file in the project root is loaded with python-dotenv if present.
  The key is never printed, logged or stored by this code (.env is gitignored).
- Any failure (no key, SDK not installed, network/API error, model refusal,
  empty reply) raises ``LLMUnavailable`` with a short, key-free reason. The
  pipeline catches it and falls back to offline mode, noting the reason.
"""

from __future__ import annotations

import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PROMPTS_DIR = ROOT / "prompts"
MODEL = "claude-opus-5-5"
MAX_TOKENS = 4000  # includes adaptive thinking; the visible answer is short
TIMEOUT_S = 60.0

try:  # optional: load .env if python-dotenv is installed
    from dotenv import load_dotenv

    load_dotenv(ROOT / ".env", override=False)
except Exception:  # pragma: no cover - dotenv missing is fine
    pass


class LLMUnavailable(RuntimeError):
    """Raised when no LLM answer can be produced. ``reason`` is safe to show/log."""

    def __init__(self, reason: str):
        super().__init__(reason)
        self.reason = reason


def load_prompt(version: str) -> str:
    return (PROMPTS_DIR / f"system_prompt_{version}.txt").read_text(encoding="utf-8").strip()


def has_api_key() -> bool:
    return bool(os.environ.get("ANTHROPIC_API_KEY", "").strip())


_CLIENT = None


def _client():
    global _CLIENT
    if _CLIENT is None:
        try:
            import anthropic
        except ImportError as exc:  # pragma: no cover
            raise LLMUnavailable("anthropic_sdk_not_installed") from exc
        _CLIENT = anthropic.Anthropic(timeout=TIMEOUT_S, max_retries=2)
    return _CLIENT


def generate(system_prompt: str, user_content: str) -> str:
    """Call Claude and return the text answer, or raise LLMUnavailable."""
    if not has_api_key():
        raise LLMUnavailable("no_api_key")
    import anthropic

    try:
        # Server-side refusal fallback (beta) is enabled: if the model declines on
        # policy grounds the API retries on a fallback model inside the same call.
        response = _client().beta.messages.create(
            model=MODEL,
            max_tokens=MAX_TOKENS,
            system=system_prompt,
            messages=[{"role": "user", "content": user_content}],
            output_config={"effort": "low"},
            betas=["server-side-fallback-2026-07-01"],
            fallbacks="default",
        )
    except anthropic.AuthenticationError as exc:
        raise LLMUnavailable("api_error: authentication failed") from exc
    except anthropic.PermissionDeniedError as exc:
        raise LLMUnavailable("api_error: permission denied") from exc
    except anthropic.RateLimitError as exc:
        raise LLMUnavailable("api_error: rate limited") from exc
    except anthropic.BadRequestError as exc:
        msg = "credit balance too low" if "credit balance" in str(exc).lower() else "bad request"
        raise LLMUnavailable(f"api_error: {msg}") from exc
    except anthropic.APIStatusError as exc:
        raise LLMUnavailable(f"api_error: HTTP {exc.status_code}") from exc
    except anthropic.APIConnectionError as exc:
        raise LLMUnavailable("api_error: connection failed") from exc
    except Exception as exc:  # never crash the chatbot
        raise LLMUnavailable(f"api_error: {type(exc).__name__}") from exc

    if response.stop_reason == "refusal":
        raise LLMUnavailable("model_refusal")
    text = "".join(b.text for b in response.content if getattr(b, "type", "") == "text").strip()
    if not text:
        raise LLMUnavailable("empty_reply")
    return text


REPLY_LANGUAGE = {"en": "English", "sw": "Kiswahili", "sheng": "Sheng"}


def build_v2_user_message(question: str, entries: list[dict], lang: str = "en") -> str:
    blocks = "\n".join(
        f'<entry id="{e["id"]}" scope="{e["country_scope"]}">\n{e["title"]}: {e["content"]}\n</entry>'
        for e in entries
    )
    reply_in = REPLY_LANGUAGE.get(lang, "English")
    return f"<entries>\n{blocks}\n</entries>\n\nReply in: {reply_in}\n\nQuestion: {question}"
