# PSBET — Full-Stack App

A Docker Compose–based full-stack application with a Python backend and a React frontend.

- `backend/` — Python service (`server.py`, seed data, tests) with its own Dockerfile
- `frontend/` — React app (shadcn-style components, craco config) with its own Dockerfile
- `docker-compose.yml` — orchestrates both
- Helper scripts: `backend_test.py`, `check_db.py`; design tokens in `design_guidelines.json`

## Run

```bash
docker compose up --build
```