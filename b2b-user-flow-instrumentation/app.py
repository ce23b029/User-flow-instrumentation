"""Command-line entry point for the user flow instrumentation demo."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from analytics import build_report, format_minutes, load_events


def _render_table(rows: list[dict[str, object]], columns: list[str]) -> str:
    values = [[str(row[column]) for column in columns] for row in rows]
    widths = [len(column) for column in columns]
    for row in values:
        for index, cell in enumerate(row):
            widths[index] = max(widths[index], len(cell))

    def line(items: list[str]) -> str:
        return " | ".join(item.ljust(widths[index]) for index, item in enumerate(items))

    separator = "-+-".join("-" * width for width in widths)
    rendered = [line(columns), separator]
    rendered.extend(line(row) for row in values)
    return "\n".join(rendered)


def main() -> int:
    parser = argparse.ArgumentParser(description="Inspect Mixpanel-style user flow analytics.")
    parser.add_argument("--data", default=Path("data/events.csv"), type=Path, help="Path to the generated CSV dataset.")
    parser.add_argument("--json", action="store_true", help="Print the report as JSON instead of text.")
    args = parser.parse_args()

    events = load_events(args.data)
    report = build_report(events)

    if args.json:
        print(json.dumps(report, indent=2, default=str))
        return 0

    print("User Flow Instrumentation Summary")
    print()
    for row in report["version_summary"]:
        print(f"{row['process_version']}: {format_minutes(float(row['average_process_minutes']))} across {row['session_count']} sessions")

    print()
    print(f"Fastest step: {report['fastest_step']['step']} ({format_minutes(float(report['fastest_step']['average_duration_minutes']))})")
    print(f"Slowest step: {report['slowest_step']['step']} ({format_minutes(float(report['slowest_step']['average_duration_minutes']))})")

    print()
    print(_render_table(report["step_summary"], ["step", "average_duration_minutes", "average_clicks", "samples"]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

