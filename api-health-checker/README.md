# API Health Checker

Monitors multiple API endpoints continuously and generates uptime/latency reports.

## What You Get (MVP)
- YAML config of endpoints
- Scheduled checks
- SQLite storage
- Uptime % over the last 24 hours
- Live terminal dashboard (Rich)
- Local daily report file

## Quick Start

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

python checker.py run
```

## Config

Edit `config.yaml`:

```yaml
uptime_window_hours: 24
request_timeout_seconds: 10
database_path: "healthchecks.db"
reports_dir: "reports"
daily_report_time: "00:05"

endpoints:
  - name: "Payments API"
    url: "https://api.example.com/payments"
    method: GET
    expected_status: 200
    check_interval: 60

  - name: "User API"
    url: "https://api.example.com/users"
    method: POST
    headers:
      Authorization: "Bearer ${USER_API_TOKEN}"
      Content-Type: "application/json"
    expected_status: 201
    check_interval: 60
```

### Using environment variables for secrets

Set an environment variable, then reference it in YAML:

```bash
export USER_API_TOKEN="your_token_here"
```

```yaml
Authorization: "Bearer ${USER_API_TOKEN}"
```

## Commands

Run the live dashboard:

```bash
python checker.py run
```

Generate a local report (last 24 hours):

```bash
python checker.py report
```

Reports are written to `reports/YYYY-MM-DD.txt`.

If `daily_report_time` is set, a report is also generated at that local time.

## Notes
- Uptime is calculated over the configured window (default: last 24 hours).
- If a check fails, the dashboard shows the error or unexpected status.

## Future (v2)
- Alerts (Slack/Email)
- HTML dashboard
- Historical graphs
