# NetPulse

FastAPI backend with a React + TypeScript (Vite) frontend for network device monitoring.

## Backend

```powershell
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
$env:NETPULSE_JWT_SECRET = "<at least 32 random characters>"
$env:DEMO_ADMIN_PASSWORD = "<admin password>"
$env:DEMO_VIEWER_PASSWORD = "<viewer password>"
.venv\Scripts\python.exe scripts\seed_devices.py
.venv\Scripts\python.exe scripts\seed_users.py
.venv\Scripts\python.exe -m uvicorn app.main:app --port 8000
```

- API docs: http://127.0.0.1:8000/docs
- Tests: `.venv\Scripts\python.exe -m pytest -q`

Roles: `admin` can add devices; `viewer` gets 403 on `POST /devices`.

## Frontend

```powershell
cd frontend
npm.cmd install
npm.cmd run dev
```

Open http://localhost:5173. Vite proxies `/auth`, `/devices`, and `/analytics` to the API on port 8000.

Build and lint: `npm.cmd run build`, `npm.cmd run lint`.
