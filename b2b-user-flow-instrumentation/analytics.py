"""Analytics helpers for the B2B user flow instrumentation demo."""

from __future__ import annotations

import csv
from collections import defaultdict
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from statistics import mean
from typing import Iterable


PURCHASE_STEPS = [
    "Product Search",
    "Product Details",
    "Add to Cart",
    "Shipping Details",
    "Payment",
    "Order Confirmation",
]

REQUIRED_COLUMNS = [
    "user_id",
    "session_id",
    "timestamp",
    "event_name",
    "step",
    "click_count",
    "process_version",
]


@dataclass(frozen=True)
class Event:
    user_id: str
    session_id: str
    timestamp: datetime
    event_name: str
    step: str
    click_count: int
    process_version: str


def load_events(path: str | Path) -> list[Event]:
    """Load and validate the generated event dataset."""
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(f"Missing data file: {path}")

    with path.open(newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        missing = [column for column in REQUIRED_COLUMNS if column not in reader.fieldnames or reader.fieldnames is None]
        if missing:
            raise ValueError(f"Missing required columns: {', '.join(missing)}")

        events: list[Event] = []
        for row in reader:
            events.append(
                Event(
                    user_id=row["user_id"],
                    session_id=row["session_id"],
                    timestamp=datetime.fromisoformat(row["timestamp"]),
                    event_name=row["event_name"],
                    step=row["step"],
                    click_count=int(row["click_count"]),
                    process_version=row["process_version"],
                )
            )

    events.sort(key=lambda item: (item.session_id, item.timestamp))
    return events


def _group_by_session(events: Iterable[Event]) -> dict[str, list[Event]]:
    sessions: dict[str, list[Event]] = defaultdict(list)
    for event in events:
        sessions[event.session_id].append(event)
    for session_events in sessions.values():
        session_events.sort(key=lambda item: item.timestamp)
    return sessions


def calculate_session_durations(events: Iterable[Event]) -> list[dict[str, object]]:
    """Return per-session process durations in minutes."""
    sessions = _group_by_session(events)
    rows: list[dict[str, object]] = []

    for session_id, session_events in sessions.items():
        if len(session_events) < 2:
            raise ValueError(f"Session {session_id} needs at least two events")

        start = session_events[0].timestamp
        end = session_events[-1].timestamp
        version = session_events[-1].process_version
        duration_minutes = (end - start).total_seconds() / 60.0
        rows.append(
            {
                "session_id": session_id,
                "process_version": version,
                "duration_minutes": duration_minutes,
            }
        )

    return rows


def calculate_step_metrics(events: Iterable[Event]) -> list[dict[str, object]]:
    """Assign each elapsed interval to the step that completed it."""
    sessions = _group_by_session(events)
    rows: list[dict[str, object]] = []

    for session_id, session_events in sessions.items():
        previous_event = session_events[0]
        for current_event in session_events[1:]:
            duration_seconds = (current_event.timestamp - previous_event.timestamp).total_seconds()
            rows.append(
                {
                    "session_id": session_id,
                    "process_version": current_event.process_version,
                    "step": current_event.step,
                    "duration_seconds": duration_seconds,
                    "click_count": current_event.click_count,
                }
            )
            previous_event = current_event

    return rows


def summarize_by_version(events: Iterable[Event]) -> list[dict[str, object]]:
    """Average process duration by process version."""
    durations = calculate_session_durations(events)
    by_version: dict[str, list[float]] = defaultdict(list)
    for row in durations:
        by_version[str(row["process_version"])].append(float(row["duration_minutes"]))

    summary = []
    for version in sorted(by_version):
        summary.append(
            {
                "process_version": version,
                "average_process_minutes": mean(by_version[version]),
                "session_count": len(by_version[version]),
            }
        )
    return summary


def summarize_steps(events: Iterable[Event]) -> list[dict[str, object]]:
    """Compute average duration and click count per step."""
    step_rows = calculate_step_metrics(events)
    by_step: dict[str, list[dict[str, float]]] = defaultdict(list)
    for row in step_rows:
        by_step[str(row["step"])].append(
            {
                "duration_seconds": float(row["duration_seconds"]),
                "click_count": float(row["click_count"]),
            }
        )

    summary = []
    for step in PURCHASE_STEPS:
        step_data = by_step.get(step, [])
        if not step_data:
            continue
        summary.append(
            {
                "step": step,
                "average_duration_minutes": mean(item["duration_seconds"] for item in step_data) / 60.0,
                "average_clicks": mean(item["click_count"] for item in step_data),
                "samples": len(step_data),
            }
        )
    return summary


def build_report(events: Iterable[Event]) -> dict[str, object]:
    """Produce the report payload used by the CLI app."""
    version_summary = summarize_by_version(events)
    step_summary = summarize_steps(events)

    slowest_step = max(step_summary, key=lambda row: row["average_duration_minutes"])
    fastest_step = min(step_summary, key=lambda row: row["average_duration_minutes"])

    return {
        "version_summary": version_summary,
        "step_summary": step_summary,
        "slowest_step": slowest_step,
        "fastest_step": fastest_step,
    }


def format_minutes(value: float) -> str:
    return f"{value:.1f} min"

