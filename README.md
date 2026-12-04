# Kanban Studio

Run locally with Docker:

- Start: `.\scripts\start.ps1` on Windows, or `sh scripts/start.sh` on macOS/Linux.
- Open `http://localhost:8000`.
- Health check: open `http://localhost:8000/api/health` and expect `{"status":"ok"}`.
- Sign in with the MVP credentials `user` / `password`.
- Stop: `.\scripts\stop.ps1` on Windows, or `sh scripts/stop.sh` on macOS/Linux.

Set `OPENROUTER_API_KEY` in the root `.env` to enable AI features. Do not commit `.env`. Docker Compose keeps database files in its named volume when the service stops.
