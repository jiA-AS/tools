#!/usr/bin/env python3
"""Summarize common Vivado report/log signals for agent feedback."""

from __future__ import annotations

import argparse
import re
from pathlib import Path


PATTERNS = [
    re.compile(r"\bERROR:\s*(.*)", re.IGNORECASE),
    re.compile(r"\bCRITICAL WARNING:\s*(.*)", re.IGNORECASE),
    re.compile(r"\bWNS\s*\(ns\)\s*[:=]?\s*([-+]?\d+(?:\.\d+)?)", re.IGNORECASE),
    re.compile(r"\bTNS\s*\(ns\)\s*[:=]?\s*([-+]?\d+(?:\.\d+)?)", re.IGNORECASE),
    re.compile(r"\bSlack\s*\(VIOLATED\).*?([-+]?\d+(?:\.\d+)?)", re.IGNORECASE),
]


def summarize(path: Path, limit: int) -> list[str]:
    lines = path.read_text(encoding="utf-8", errors="ignore").splitlines()
    hits: list[str] = []
    for line in lines:
        if any(pattern.search(line) for pattern in PATTERNS):
            hits.append(line.strip())
            if len(hits) >= limit:
                break
    return hits


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("paths", nargs="+", type=Path)
    parser.add_argument("--limit", type=int, default=20)
    args = parser.parse_args()

    for path in args.paths:
        print(f"## {path}")
        if not path.exists():
            print("missing")
            continue
        hits = summarize(path, args.limit)
        if hits:
            print("\n".join(hits))
        else:
            print("no key errors/timing markers found")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
