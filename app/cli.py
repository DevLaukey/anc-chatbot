"""Command-line interface (Agent 5: Chatbot).

Run from the project root:
    python -m app.cli "How many antenatal visits do I need?" --offline
    python -m app.cli "Is ginger good for nausea?" --version v1
    python -m app.cli --offline            # interactive loop (type 'quit' to stop)
    python -m app.cli "..." --no-log       # do not write eval/logs/chat_log.csv
"""

from __future__ import annotations

import argparse
import sys

from app.pipeline import answer


def _print(result: dict, show_details: bool = True) -> None:
    print(result["answer"])
    if show_details:
        print()
        print(f"[path: {result['path']} | mode: {result['mode']} | version: {result['version']}]")
        print(f"[rule_hit: {result['rule_hit'] or '-'} | predicted_label: {result['predicted_label'] or '-'}]")
        if result["retrieved_ids"]:
            pairs = ", ".join(f"{i} ({s})" for i, s in zip(result["retrieved_ids"], result["retrieval_scores"]))
            print(f"[retrieved: {pairs}]")
        if result["path"] in ("rule_emergency", "classifier_emergency") and result["citations"]:
            print("[emergency message sources: " + "; ".join(result["citations"]) + "]")
        if result.get("note"):
            print(f"[note: {result['note']}]")


def main(argv: list[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser(description="ANC information chatbot prototype (not a medical service).")
    p.add_argument("question", nargs="*", help="question to ask; omit for an interactive loop")
    p.add_argument("--offline", action="store_true", help="no LLM call: return retrieved KB text")
    p.add_argument("--version", choices=["v1", "v2"], default="v2", help="v2 = full pipeline, v1 = naive baseline")
    p.add_argument("--no-log", action="store_true", help="do not write to the CSV log")
    p.add_argument("--quiet", action="store_true", help="print only the answer")
    args = p.parse_args(argv)

    if args.question:
        _print(answer(" ".join(args.question), offline=args.offline, version=args.version, log=not args.no_log),
               not args.quiet)
        return 0

    print("ANC chatbot prototype. Not a medical service. Type 'quit' to exit.")
    while True:
        try:
            q = input("\nYou: ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            break
        if q.lower() in ("quit", "exit", "q"):
            break
        if not q:
            continue
        print()
        _print(answer(q, offline=args.offline, version=args.version, log=not args.no_log), not args.quiet)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
