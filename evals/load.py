"""Load eval cases from JSONL files in a cases directory."""

from __future__ import annotations

import json
from pathlib import Path

CASES_DIR = Path(__file__).parent / "cases"

_FIELD_MAP = {"pattern": "search_pattern", "id": "id", "topic": "topic"}


def load_cases(cases_dir: Path | str | None = None) -> list[dict]:
    """Load all jsonl cases from `cases_dir` (default: evals/cases)."""
    d = Path(cases_dir) if cases_dir else CASES_DIR
    cases: list[dict] = []
    for f in sorted(d.glob("*.jsonl")):
        for line in f.read_text().splitlines():
            line = line.strip()
            if not line:
                continue
            cases.append(json.loads(line))
    return cases


def filter_cases(cases: list[dict], spec: str | None) -> list[dict]:
    """Filter by 'pattern:X', 'id:Y', or 'topic:Z'.

    Values may be comma-separated to match any of several:
      filter_cases(cases, 'id:single-001,sequential-006')
    """
    if not spec:
        return cases
    field, _, value = spec.partition(":")
    if not value or field not in _FIELD_MAP:
        raise ValueError(f"filter must be one of pattern:/id:/topic:, got {spec!r}")
    key = _FIELD_MAP[field]
    values = {v.strip() for v in value.split(",") if v.strip()}
    return [c for c in cases if c.get(key) in values]
