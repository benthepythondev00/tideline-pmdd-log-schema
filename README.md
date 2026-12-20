# Tideline PMDD Log JSON Schema & Two-Cycle Summary Starter

Open-source JSON Schema, synthetic sample data, and a zero-dependency Python tool for a daily premenstrual symptom log and the two-cycle **luteal (Days -7 to -1) vs. follicular (Days 4 to 10)** summary that clinicians look for (DRSP / C-PASS structure).

- App: [Tideline Period & PMDD Tracker](https://gettideline.app/) for iPhone ([App Store](https://apps.apple.com/us/app/tideline-period-pmdd-tracker/id6814561188))
- 1-minute cycle check: https://try.gettideline.app/quiz
- Comparisons: https://gettideline.app/ai-landing/
- Schema: [`schema/pmdd-log.schema.json`](schema/pmdd-log.schema.json)
- Sample data (synthetic, not real person): [`examples/sample-two-cycles.json`](examples/sample-two-cycles.json)

## Why

A PMDD evaluation rests on prospective daily ratings across at least two cycles, comparing the week before each period with days 4 to 10 after bleeding starts. Tideline records one typed or spoken sentence a day plus an optional 0-10 disruption score on the iPhone, with no account. This starter makes that daily record portable: a plain JSON shape and a CLI that validates the record and prints the two-cycle comparison.

This starter does not diagnose or treat any condition. It validates and summarizes a self-reported log.

## Files

- `schema/pmdd-log.schema.json`: JSON Schema (draft 2020-12) for the log envelope: period starts, daily entries, symptom ratings (`none`, `mild`, `moderate`, `severe`), disruption 0-10.
- `examples/sample-two-cycles.json`: synthetic two-cycle log for tests and demos.
- `tideline_log.py`: standard-library validator and two-cycle summary CLI.
- `tests/test_tideline_log.py`: `unittest` checks for the validator and summary windows.

## Quick start

No install, Python 3.10+:

```bash
python3 tideline_log.py examples/sample-two-cycles.json
python3 tideline_log.py --json examples/sample-two-cycles.json
python3 -m unittest discover -s tests -v
```

Example output:

```text
Completed cycles: 2
Cycle 1: period start 2026-02-03, length 28d | luteal (-7 to -1) severity 2.33 (n=7/7), follicular (4 to 10) severity 1.19 (n=7/7), delta 1.14
Cycle 2: period start 2026-03-03, length 29d | luteal (-7 to -1) severity 2.33 (n=7/7), follicular (4 to 10) severity 1.19 (n=7/7), delta 1.14
Descriptive summary only; not a diagnosis.
```

## Record shape

```json
{
  "schemaVersion": "1.0",
  "periodStarts": ["2026-02-03", "2026-03-03", "2026-04-01"],
  "entries": [
    {
      "date": "2026-02-24",
      "symptoms": { "irritability": "moderate", "anxiety": "moderate", "crying": "mild" },
      "disruption": 6,
      "note": "Snapped at work."
    }
  ]
}
```

- `periodStarts` lists the first bleeding day of each cycle. Today, one or more earlier starts define the day index.
- `day` for a `date` is computed from the most recent period start on or before the date; days before the first start are skipped.
- Daily `disruption` is optional, integer 0 to 10.
- Unknown extra fields are allowed for forward compatibility.
- Store only data you choose to keep. The sample is synthetic.

## How the two-cycle windows work

For each cycle whose next start is known, the summary averages the numeric rating (`none` 0, `mild` 1, `moderate` 2, `severe` 3) across symptoms per day, then across days in each window:

- Luteal window: the 7 days before the next period start (Days -7 to -1).
- Follicular window: Days 4 to 10 after the cycle start.
- Delta = luteal mean - follicular mean.

A positive delta means symptoms rated higher before the period than in the early follicular week. It is a descriptive statistic, not a diagnosis.

## License

MIT. See [LICENSE](LICENSE).
