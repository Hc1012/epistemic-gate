#!/usr/bin/env python3
"""Fail if a public release contains private evidence or likely credentials."""

from __future__ import annotations

from hashlib import sha256
from pathlib import Path
import re
import sys


ROOT = Path(__file__).resolve().parents[1]
PUBLIC_ALLOWLIST = {
    ".gitattributes",
    ".gitignore",
    "CITATION.cff",
    "LICENSE",
    "PUBLIC_BUNDLE_MANIFEST.md",
    "README.md",
    "THIRD_PARTY_NOTICES.md",
    "assets/main_result.svg",
    "demo.py",
    "demo_smt.py",
    "docs/Epistemic_Gate_Technical_Report.pdf",
    "docs/METHOD.md",
    "docs/NOVELTY_REVIEW.md",
    "docs/PROJECT_TIMELINE.md",
    "docs/REPRODUCIBILITY.md",
    "docs/RESULTS.md",
    "docs/TECHNICAL_REPORT.md",
    "docs/audit/KT1B_FINAL_INDEPENDENT_AUDIT.md",
    "docs/protocol/KT1B_FULL_RUN_AMENDMENT.md",
    "docs/protocol/KT1B_PREREGISTRATION.md",
    "docs/protocol/KT1B_PRE_RUN_AMENDMENT.md",
    "docs/protocol/KT1B_SCORER_PLATFORM_AMENDMENT.md",
    "docs/protocol/KT1B_SCORING_PLAN.md",
    "docs/release/GITHUB_RELEASE_NOTES.md",
    "docs/release/LINKEDIN_POST.md",
    "docs/release/PUBLISH_CHECKLIST.md",
    "epistemic_gate/__init__.py",
    "epistemic_gate/cases.py",
    "epistemic_gate/core.py",
    "epistemic_gate/smt.py",
    "epistemic_gate/symbolic.py",
    "epistemic_gate/translation.py",
    "evidence/design_lock.json",
    "evidence/freeze_receipt.json",
    "evidence/full_run_execution_lock.json",
    "evidence/full_run_receipt.json",
    "evidence/public_metrics.json",
    "evidence/scoring_lock.json",
    "package-lock.json",
    "package.json",
    "presentation/Epistemic_Gate_Results_Deck.pptx",
    "presentation/deck-montage.png",
    "presentation/rendered/slide-01.png",
    "presentation/rendered/slide-02.png",
    "presentation/rendered/slide-03.png",
    "presentation/rendered/slide-04.png",
    "presentation/rendered/slide-05.png",
    "presentation/rendered/slide-06.png",
    "presentation/rendered/slide-07.png",
    "presentation/rendered/slide-08.png",
    "pyproject.toml",
    "scripts/audit_public_bundle.py",
    "scripts/build_report.py",
    "solver/engine.mjs",
    "solver/worker.mjs",
    "tests-js/engine.test.mjs",
    "tests/test_core.py",
    "tests/test_smt_public.py",
    "tests/test_translation.py",
}
EXPECTED_FILE_COUNT = 59
EXPECTED_SHA256 = {
    "evidence/freeze_receipt.json": (
        "417c555d947303b4cad6b1d85b7ccad061c6eab861980bd72f1b9f91466eae6d"
    ),
    "evidence/full_run_receipt.json": (
        "f34172ae0dff70e9268619136867c069edd238105c255e8c1b5c02ca0cd6d1c2"
    ),
}
REQUIRED_GIT_ATTRIBUTES = {
    "evidence/freeze_receipt.json -text",
    "evidence/full_run_receipt.json -text",
}
FORBIDDEN_NAMES = {
    "unseal.key",
    "scoring_labels.json",
    "baseline.jsonl",
    "gated.jsonl",
    "judge_results.jsonl",
    "judge_usage_ledger.jsonl",
    "usage_ledger.jsonl",
}
IGNORED_PARTS = {
    "node_modules",
    "__pycache__",
    ".git",
    ".venv",
    ".pytest_cache",
    "dist",
    "build",
}
FORBIDDEN_PARTS = {"private", "provider_raw", "raw_results"}
TEXT_SUFFIXES = {".md", ".py", ".json", ".toml", ".yaml", ".yml", ".txt", ".cff", ".mjs"}
SECRET_PATTERNS = {
    "OpenAI API key": re.compile(r"sk-[A-Za-z0-9_-]{20,}"),
    "GitHub token": re.compile(r"(?:gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,})"),
    "AWS access key": re.compile(r"(?:AKIA|ASIA)[A-Z0-9]{16}"),
    "Slack token": re.compile(r"xox[baprs]-[A-Za-z0-9-]{10,}"),
    "private key": re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"),
}


def main() -> int:
    problems: list[str] = []
    public_files: set[str] = set()
    for path in ROOT.rglob("*"):
        relative = path.relative_to(ROOT)
        if any(
            part in IGNORED_PARTS or part.endswith(".egg-info")
            for part in relative.parts
        ):
            continue
        if any(part in FORBIDDEN_PARTS for part in relative.parts):
            if path.is_file():
                problems.append(f"forbidden path: {relative}")
            continue
        if not path.is_file():
            continue
        relative_posix = relative.as_posix()
        public_files.add(relative_posix)
        if path.name in FORBIDDEN_NAMES or path.suffix == ".key":
            problems.append(f"forbidden file: {relative}")
        if path.suffix.lower() in TEXT_SUFFIXES or path.name in {
            "LICENSE",
            ".gitattributes",
            ".gitignore",
        }:
            text = path.read_text(encoding="utf-8", errors="replace")
            for label, pattern in SECRET_PATTERNS.items():
                if pattern.search(text):
                    problems.append(f"possible {label}: {relative}")

    missing = PUBLIC_ALLOWLIST - public_files
    unexpected = public_files - PUBLIC_ALLOWLIST
    if len(public_files) != EXPECTED_FILE_COUNT:
        problems.append(
            f"public file count: expected {EXPECTED_FILE_COUNT}, found {len(public_files)}"
        )
    problems.extend(f"missing allowlisted file: {path}" for path in sorted(missing))
    problems.extend(f"unexpected public file: {path}" for path in sorted(unexpected))

    for relative, expected in EXPECTED_SHA256.items():
        path = ROOT / relative
        if path.is_file():
            actual = sha256(path.read_bytes()).hexdigest()
            if actual != expected:
                problems.append(
                    f"SHA-256 mismatch: {relative} expected {expected}, found {actual}"
                )

    attributes_path = ROOT / ".gitattributes"
    if attributes_path.is_file():
        attributes = {
            line.strip()
            for line in attributes_path.read_text(encoding="utf-8").splitlines()
            if line.strip() and not line.lstrip().startswith("#")
        }
        for rule in sorted(REQUIRED_GIT_ATTRIBUTES - attributes):
            problems.append(f"missing .gitattributes rule: {rule}")

    if problems:
        print("public bundle audit: FAILED")
        for problem in sorted(set(problems)):
            print(f"- {problem}")
        return 1
    print(f"public bundle audit: PASS ({len(public_files)} allowlisted files)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
