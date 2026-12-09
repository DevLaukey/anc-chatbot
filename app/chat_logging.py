"""Layer 6: CSV logging of each chatbot turn (Agent 5: Chatbot).

Columns: timestamp, question, rule_hit, predicted_label, retrieved_ids,
answer, mode (plus path and version). No user ID, IP address, name or
session is recorded (Kenya Data Protection Act, 2019). Phone numbers and
e-mail addresses typed into a question are masked before writing.

Configuration (environment variables):
  ANC_LOG_DIR      directory for logs (default: eval/logs under the project root)
  ANC_DISABLE_LOG  set to "1" to switch logging off (used by tests)
The pipeline's ``answer(..., log=False)`` also skips logging.
"""

from __future__ import annotations

import csv
import os
import re
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_LOG_DIR = ROOT / "eval" / "logs"
LOG_FILE = "chat_log.csv"
FIELDS = [
    "timestamp", "question", "rule_hit", "predicted_label", "retrieved_ids",
    "answer", "mode", "path", "version",
]

_EMAIL = re.compile(r"\b[\w.+-]+@[\w-]+\.[\w.-]+\b")
_PHONE = re.compile(r"(?<!\d)(?:\+?\d[\d\s-]{6,}\d)(?!\d)")


def scrub(text: str) -> str:
    text = _EMAIL.sub("[email removed]", text or "")
    return _PHONE.sub("[number removed]", text)


def logging_enabled() -> bool:
    return os.environ.get("ANC_DISABLE_LOG", "").strip() not in ("1", "true", "yes")


def log_dir() -> Path:
    return Path(os.environ.get("ANC_LOG_DIR") or DEFAULT_LOG_DIR)


def log_turn(question: str, result: dict) -> None:
    """Append one row. Never raises (a logging failure must not break the chatbot)."""
    if not logging_enabled():
        return
    try:
        d = log_dir()
        d.mkdir(parents=True, exist_ok=True)
        path = d / LOG_FILE
        new = not path.exists()
        with open(path, "a", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, fieldnames=FIELDS)
            if new:
                w.writeheader()
            w.writerow({
                "timestamp": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                "question": scrub(question),
                "rule_hit": ";".join(result.get("rule_hit") or []),
                "predicted_label": result.get("predicted_label") or "",
                "retrieved_ids": ";".join(result.get("retrieved_ids") or []),
                "answer": result.get("answer", ""),
                "mode": result.get("mode", ""),
                "path": result.get("path", ""),
                "version": result.get("version", ""),
            })
    except Exception:
        pass
