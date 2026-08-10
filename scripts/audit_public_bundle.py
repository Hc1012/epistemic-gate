#!/usr/bin/env python3
"""Fail if a public release contains private evidence or likely credentials."""

from __future__ import annotations

from pathlib import Path
import re
import sys


ROOT = Path(__file__).resolve().parents[1]
FORBIDDEN_NAMES = {
    "unseal.key",
    "scoring_labels.json",
    "baseline.jsonl",
    "gated.jsonl",
    "judge_results.jsonl",
    "judge_usage_ledger.jsonl",
    "usage_ledger.jsonl",
}
IGNORED_PARTS = {"node_modules", "__pycache__", ".git", ".venv"}
FORBIDDEN_PARTS = {"private", "provider_raw", "raw_results"}
TEXT_SUFFIXES = {".md", ".py", ".json", ".toml", ".yaml", ".yml", ".txt", ".cff", ".mjs"}
SECRET_PATTERNS = {
    "OpenAI API key": re.compile(r"sk-[A-Za-z0-9_-]{20,}"),
    "private key": re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"),
}


def main() -> int:
    problems: list[str] = []
    for path in ROOT.rglob("*"):
        relative = path.relative_to(ROOT)
        if any(part in IGNORED_PARTS for part in relative.parts):
            continue
        if any(part in FORBIDDEN_PARTS for part in relative.parts):
            if path.is_file():
                problems.append(f"forbidden path: {relative}")
            continue
        if not path.is_file():
            continue
        if path.name in FORBIDDEN_NAMES or path.suffix == ".key":
            problems.append(f"forbidden file: {relative}")
        if path.suffix.lower() in TEXT_SUFFIXES or path.name in {"LICENSE", ".gitignore"}:
            text = path.read_text(encoding="utf-8", errors="replace")
            for label, pattern in SECRET_PATTERNS.items():
                if pattern.search(text):
                    problems.append(f"possible {label}: {relative}")
    if problems:
        print("public bundle audit: FAILED")
        for problem in sorted(set(problems)):
            print(f"- {problem}")
        return 1
    print("public bundle audit: PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
