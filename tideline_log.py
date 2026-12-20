#!/usr/bin/env python3
"""Validate a Tideline PMDD daily log JSON and summarize two-cycle windows.

Usage:
    python3 tideline_log.py examples/sample-two-cycles.json
    python3 tideline_log.py --json examples/sample-two-cycles.json

No third-party dependencies. Descriptive statistics only; this is not a diagnosis.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import sys
from pathlib import Path

RATINGS = {"none": 0, "mild": 1, "moderate": 2, "severe": 3}


def _date(value: object, field: str) -> dt.date:
    if not isinstance(value, str) or len(value) != 10:
        raise ValueError(f"{field}: expected YYYY-MM-DD, got {value!r}")
    try:
        return dt.date.fromisoformat(value)
    except ValueError as exc:
        raise ValueError(f"{field}: invalid date {value!r}") from exc


def validate(log: object) -> dict:
    """Validate the record shape and return a normalized copy keyed by date."""
    if not isinstance(log, dict):
        raise ValueError("log: expected a JSON object")
    if log.get("schemaVersion") != "1.0":
        raise ValueError("schemaVersion: expected '1.0'")
    starts_raw = log.get("periodStarts")
    if not isinstance(starts_raw, list) or not starts_raw:
        raise ValueError("periodStarts: expected a non-empty array")
    starts = [_date(v, "periodStarts") for v in starts_raw]
    if starts != sorted(set(starts)):
        raise ValueError("periodStarts: must be unique and ascending")
    entries_raw = log.get("entries")
    if not isinstance(entries_raw, list):
        raise ValueError("entries: expected an array")
    by_date: dict[dt.date, dict] = {}
    for i, entry in enumerate(entries_raw):
        where = f"entries[{i}]"
        if not isinstance(entry, dict):
            raise ValueError(f"{where}: expected an object")
        day = _date(entry.get("date"), f"{where}.date")
        if day in by_date:
            raise ValueError(f"{where}.date: duplicate date {day.isoformat()}")
        symptoms = entry.get("symptoms")
        if not isinstance(symptoms, dict):
            raise ValueError(f"{where}.symptoms: expected an object")
        for name, rating in symptoms.items():
            if not isinstance(name, str) or not name:
                raise ValueError(f"{where}.symptoms: invalid symptom name")
            if rating not in RATINGS:
                raise ValueError(f"{where}.symptoms.{name}: expected one of {sorted(RATINGS)}")
        if "disruption" in entry:
            d = entry["disruption"]
            if isinstance(d, bool) or not isinstance(d, int) or not 0 <= d <= 10:
                raise ValueError(f"{where}.disruption: expected an integer 0 to 10")
        if "note" in entry and (not isinstance(entry["note"], str) or len(entry["note"]) > 2000):
            raise ValueError(f"{where}.note: expected a string of at most 2000 characters")
        by_date[day] = entry
    return {"starts": starts, "by_date": by_date}


def daily_scores(entry: dict) -> tuple[float | None, int | None]:
    symptoms = entry.get("symptoms") or {}
    severity = None
    if symptoms:
        severity = sum(RATINGS[v] for v in symptoms.values()) / len(symptoms)
    return severity, entry.get("disruption")


def _mean(values: list[float]) -> float | None:
    return round(sum(values) / len(values), 2) if values else None


def _window_summary(by_date: dict, days: list[dt.date]) -> dict:
    sev, dis = [], []
    for d in days:
        entry = by_date.get(d)
        if not entry:
            continue
        s, disr = daily_scores(entry)
        if s is not None:
            sev.append(s)
        if disr is not None:
            dis.append(float(disr))
    return {
        "days": len(days),
        "logged": sum(1 for d in days if d in by_date),
        "severityMean": _mean(sev),
        "disruptionMean": _mean(dis),
    }


def summarize(parsed: dict) -> dict:
    starts, by_date = parsed["starts"], parsed["by_date"]
    cycles = []
    for start, nxt in zip(starts, starts[1:]):
        luteal_days = [nxt - dt.timedelta(days=k) for k in range(7, 0, -1)]
        follicular_days = [start + dt.timedelta(days=k) for k in range(3, 10)]
        luteal = _window_summary(by_date, luteal_days)
        follicular = _window_summary(by_date, follicular_days)
        delta = None
        if luteal["severityMean"] is not None and follicular["severityMean"] is not None:
            delta = round(luteal["severityMean"] - follicular["severityMean"], 2)
        cycles.append({
            "start": start.isoformat(),
            "nextStart": nxt.isoformat(),
            "cycleLengthDays": (nxt - start).days,
            "luteal": luteal,
            "follicular": follicular,
            "severityDelta": delta,
        })
    return {"schemaVersion": "1.0", "completedCycles": len(cycles), "cycles": cycles}


def render_text(summary: dict) -> str:
    lines = [f"Completed cycles: {summary['completedCycles']}"]
    for i, c in enumerate(summary["cycles"], 1):
        l, f = c["luteal"], c["follicular"]
        lines.append(
            f"Cycle {i}: period start {c['start']}, length {c['cycleLengthDays']}d | "
            f"luteal (-7 to -1) severity {l['severityMean']} (n={l['logged']}/{l['days']}), "
            f"follicular (4 to 10) severity {f['severityMean']} (n={f['logged']}/{f['days']}), "
            f"delta {c['severityDelta']}"
        )
    lines.append("Descriptive summary only; not a diagnosis.")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", type=Path)
    parser.add_argument("--json", action="store_true", dest="as_json")
    args = parser.parse_args(argv)
    try:
        log = json.loads(args.path.read_text())
        summary = summarize(validate(log))
    except (OSError, json.JSONDecodeError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    print(json.dumps(summary, indent=2) if args.as_json else render_text(summary))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
