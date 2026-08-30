"""Generate a deterministic Mixpanel-style event dataset."""

from __future__ import annotations

import csv
from datetime import datetime, timedelta
from pathlib import Path

from analytics import PURCHASE_STEPS


BASE_DIR = Path(__file__).resolve().parent
DATA_PATH = BASE_DIR / "data" / "events.csv"

BASELINE_STEP_SECONDS = [720, 900, 480, 600, 360, 138]
OPTIMIZED_STEP_SECONDS = [72, 84, 54, 60, 48, 36]


def _click_count(version: str, step_index: int, session_index: int) -> int:
    if version == "baseline":
        pattern = [4, 3, 2, 2, 1, 1]
        return pattern[step_index] + (session_index % 2 if step_index < 2 else session_index % 3 == 0)
    pattern = [2, 2, 1, 1, 1, 1]
    bonus = 1 if (session_index + step_index) % 5 == 0 and step_index < 3 else 0
    return pattern[step_index] + bonus


def _build_rows(version: str, step_seconds: list[int], start_session_index: int, count: int) -> list[dict[str, object]]:
    rows: list[dict[str, object]] = []
    for offset in range(count):
        session_index = start_session_index + offset
        user_id = f"user_{session_index:03d}"
        session_id = f"{version[:3]}_session_{session_index:03d}"
        current_time = datetime(2026, 8, 1, 9, 0, 0) + timedelta(days=session_index, minutes=session_index % 11)

        rows.append(
            {
                "user_id": user_id,
                "session_id": session_id,
                "timestamp": current_time.isoformat(timespec="seconds"),
                "event_name": "session_start",
                "step": "session_start",
                "click_count": 0,
                "process_version": version,
            }
        )

        for step_index, (step_name, seconds) in enumerate(zip(PURCHASE_STEPS, step_seconds, strict=True)):
            current_time += timedelta(seconds=seconds)
            rows.append(
                {
                    "user_id": user_id,
                    "session_id": session_id,
                    "timestamp": current_time.isoformat(timespec="seconds"),
                    "event_name": step_name.lower().replace(" ", "_"),
                    "step": step_name,
                    "click_count": _click_count(version, step_index, session_index),
                    "process_version": version,
                }
            )
    return rows


def generate_events(path: Path = DATA_PATH) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    rows = []
    rows.extend(_build_rows("baseline", BASELINE_STEP_SECONDS, 0, 24))
    rows.extend(_build_rows("optimized", OPTIMIZED_STEP_SECONDS, 100, 24))

    fieldnames = ["user_id", "session_id", "timestamp", "event_name", "step", "click_count", "process_version"]
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)
    return path


if __name__ == "__main__":
    output = generate_events()
    print(f"Created {output}")

