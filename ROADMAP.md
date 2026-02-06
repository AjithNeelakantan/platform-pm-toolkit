# Roadmap: API Health Checker (PM Plug-and-Play)

Goal: a click-only, local-first web UI that makes API health monitoring effortless for Platform PMs.

## V1 — Plug-and-Play Core (Local Web UI)
- Local-first web UI (open in browser, no hosted infra)
- Click-only setup flow (no YAML editing)
- Add/edit/remove endpoints in UI
- Live status dashboard (UP/DOWN, latency, last checked)
- Daily summary report (local file)
- Env-var secrets + encrypted local DB
- Simple onboarding: 5 minutes to first dashboard

## V2 — PM-Grade Monitoring
- Historical charts with presets (1d, 2d, 1w, 2w, 1m, 3m)
- Date range picker
- Slack + email alerts (down, latency thresholds)
- Incident timeline view
- Export reports (CSV/PDF)

## V3 — Scale and Polish
- Desktop-friendly packaging (optional)
- Multiple workspaces/profiles
- Advanced filtering and tags
- Role-based sharing (view-only links)
- Data retention controls

## Open Questions
- Best lightweight UI framework for local-first web app
- Encryption approach for local DB and secrets
- Optional background auto-start (on system boot)
