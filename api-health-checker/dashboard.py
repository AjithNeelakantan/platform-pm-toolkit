from datetime import datetime
from typing import Dict, List, Tuple

from rich.console import Console
from rich.live import Live
from rich.table import Table
import time


def _format_time(ts: int) -> str:
    if not ts:
        return "-"
    return datetime.fromtimestamp(ts).strftime("%Y-%m-%d %H:%M:%S")


def build_table(status_rows, uptime_lookup: Dict[str, Tuple[float, int]], window_hours: int) -> Table:
    table = Table(title=f"API Health Checker (uptime window: last {window_hours}h)")
    table.add_column("Endpoint", style="bold")
    table.add_column("Status", justify="center")
    table.add_column("Latency (ms)", justify="right")
    table.add_column("Uptime %", justify="right")
    table.add_column("Checks", justify="right")
    table.add_column("Last Checked", justify="right")
    table.add_column("Details")

    for row in status_rows:
        name = row["name"]
        ok = row["ok"] == 1
        status = "UP" if ok else "DOWN"
        latency = row["latency_ms"] if row["latency_ms"] is not None else "-"
        uptime, total = uptime_lookup.get(name, (0.0, 0))
        last_checked = _format_time(row["checked_at"])
        details = row["error"] or (f"HTTP {row['status_code']}" if row["status_code"] else "-")
        table.add_row(
            name,
            status,
            str(latency),
            f"{uptime:.2f}",
            str(total),
            last_checked,
            details,
        )

    return table


def render_dashboard(get_statuses_fn, get_uptime_fn, window_hours: int, refresh_seconds: int = 2) -> None:
    console = Console()

    def _render():
        statuses = get_statuses_fn()
        uptime_lookup: Dict[str, Tuple[float, int]] = {}
        for row in statuses:
            uptime_lookup[row["name"]] = get_uptime_fn(row["name"], window_hours)
        return build_table(statuses, uptime_lookup, window_hours)

    with Live(_render(), console=console, refresh_per_second=1) as live:
        try:
            while True:
                live.update(_render())
                live.refresh()
                time.sleep(refresh_seconds)
        except KeyboardInterrupt:
            console.print("\nShutting down dashboard...")
