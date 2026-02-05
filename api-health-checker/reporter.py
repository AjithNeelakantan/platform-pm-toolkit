from datetime import datetime
import os
from typing import List

from storage import Storage


def _format_time(ts: int) -> str:
    return datetime.fromtimestamp(ts).strftime("%Y-%m-%d %H:%M:%S")


def generate_report(storage: Storage, window_hours: int) -> str:
    lines: List[str] = []
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    lines.append(f"API Health Report (generated {now})")
    lines.append(f"Uptime window: last {window_hours} hours")
    lines.append("")

    statuses = storage.get_latest_statuses()
    if not statuses:
        lines.append("No data yet.")
        return "\n".join(lines)

    lines.append("Summary")
    for row in statuses:
        uptime, total = storage.get_uptime_percent(row["name"], window_hours)
        lines.append(
            f"- {row['name']}: {uptime:.2f}% uptime over {total} checks, "
            f"latest={('UP' if row['ok'] == 1 else 'DOWN')}, "
            f"latency={row['latency_ms'] or '-'}ms"
        )

    lines.append("")
    lines.append("Incidents (last window)")
    incidents = storage.get_incidents(window_hours)
    if not incidents:
        lines.append("- None")
    else:
        for row in incidents:
            status = row["status_code"] if row["status_code"] is not None else "ERR"
            error = row["error"] or "-"
            lines.append(
                f"- {row['name']} at {_format_time(row['checked_at'])}: "
                f"status={status}, error={error}"
            )

    return "\n".join(lines)


def write_report(storage: Storage, window_hours: int, out_dir: str = "reports") -> str:
    os.makedirs(out_dir, exist_ok=True)
    report_text = generate_report(storage, window_hours)
    date_stamp = datetime.now().strftime("%Y-%m-%d")
    path = os.path.join(out_dir, f"{date_stamp}.txt")
    with open(path, "w", encoding="utf-8") as f:
        f.write(report_text)
    return path
