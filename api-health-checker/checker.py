import argparse
import os
import re
import threading
import time
from typing import Any, Dict

import requests
import schedule
import yaml

from dashboard import render_dashboard
from reporter import generate_report, write_report
from storage import Storage


ENV_PATTERN = re.compile(r"\$\{([A-Z0-9_]+)\}")


def _resolve_env(value: Any) -> Any:
    if isinstance(value, str):
        def _replace(match):
            key = match.group(1)
            return os.environ.get(key, "")

        return ENV_PATTERN.sub(_replace, value)
    if isinstance(value, dict):
        return {k: _resolve_env(v) for k, v in value.items()}
    if isinstance(value, list):
        return [_resolve_env(v) for v in value]
    return value


def load_config(path: str) -> Dict[str, Any]:
    with open(path, "r", encoding="utf-8") as f:
        raw = yaml.safe_load(f) or {}
    return _resolve_env(raw)


def check_endpoint(endpoint: Dict[str, Any], storage: Storage, timeout: int) -> None:
    name = endpoint["name"]
    url = endpoint["url"]
    method = endpoint.get("method", "GET").upper()
    expected_status = int(endpoint.get("expected_status", 200))
    headers = endpoint.get("headers") or {}
    params = endpoint.get("params")
    body = endpoint.get("body")

    start = time.perf_counter()
    status_code = None
    error = None
    ok = False
    latency_ms = None

    try:
        response = requests.request(
            method=method,
            url=url,
            headers=headers,
            params=params,
            json=body,
            timeout=timeout,
        )
        latency_ms = int((time.perf_counter() - start) * 1000)
        status_code = response.status_code
        ok = status_code == expected_status
        if not ok:
            error = f"Expected {expected_status}, got {status_code}"
    except requests.RequestException as exc:
        latency_ms = int((time.perf_counter() - start) * 1000)
        error = str(exc)

    storage.record_check(
        name=name,
        url=url,
        method=method,
        status_code=status_code,
        ok=ok,
        latency_ms=latency_ms,
        error=error,
    )


def schedule_checks(config: Dict[str, Any], storage: Storage) -> None:
    timeout = int(config.get("request_timeout_seconds", 10))
    endpoints = config.get("endpoints", [])
    for endpoint in endpoints:
        interval = int(endpoint.get("check_interval", 60))
        schedule.every(interval).seconds.do(check_endpoint, endpoint, storage, timeout)


def run_scheduler_loop() -> None:
    while True:
        schedule.run_pending()
        time.sleep(1)


def main() -> None:
    parser = argparse.ArgumentParser(description="API Health Checker")
    parser.add_argument(
        "--config",
        default="config.yaml",
        help="Path to YAML config (default: config.yaml)",
    )
    subparsers = parser.add_subparsers(dest="command")

    subparsers.add_parser("run", help="Run checks with live terminal dashboard")
    subparsers.add_parser("report", help="Generate a local uptime report")
    subparsers.add_parser("once", help="Run a single round of checks and print a summary")

    args = parser.parse_args()
    config = load_config(args.config)

    db_path = config.get("database_path", "healthchecks.db")
    uptime_window = int(config.get("uptime_window_hours", 24))

    storage = Storage(db_path)

    reports_dir = config.get("reports_dir", "reports")

    if args.command == "report":
        path = write_report(storage, uptime_window, reports_dir)
        print(f"Report written to {path}")
        return

    endpoints = config.get("endpoints", [])
    if not endpoints:
        print("No endpoints configured. Add entries to config.yaml.")
        return

    if args.command == "once":
        timeout = int(config.get("request_timeout_seconds", 10))
        for endpoint in endpoints:
            check_endpoint(endpoint, storage, timeout)
        print(generate_report(storage, uptime_window))
        return

    # Run initial checks immediately
    timeout = int(config.get("request_timeout_seconds", 10))
    for endpoint in endpoints:
        check_endpoint(endpoint, storage, timeout)

    schedule_checks(config, storage)
    daily_report_time = config.get("daily_report_time")
    if daily_report_time:
        schedule.every().day.at(str(daily_report_time)).do(
            write_report, storage, uptime_window, reports_dir
        )
    scheduler_thread = threading.Thread(target=run_scheduler_loop, daemon=True)
    scheduler_thread.start()

    render_dashboard(storage.get_latest_statuses, storage.get_uptime_percent, uptime_window)


if __name__ == "__main__":
    main()
