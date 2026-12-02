# NetPulse

A local FastAPI, SQLite, and React network inventory with SQL analytics. This is a new project, not a migration of a Hands-on 1-6 database.

## Run locally

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

In a second terminal:

```bash
cd frontend
npm install
npm run dev
```

Open the Vite URL and the API documentation at http://127.0.0.1:8000/docs. The Vite development server proxies API requests to port 8000. On Windows activate with `.venv\Scripts\Activate.ps1`.

The initial inventory is empty. Register devices using Add device before creating demo alerts. Device names and IP addresses must be unique.

## Analytics and demo alerts

`GET /analytics/devices` provides counts by type and status, alert counts including devices with zero alerts, devices with more than one alert, and the most recent alert per device (up to 10 devices). SQLAlchemy uses aggregate queries, inner and outer joins, HAVING, ordering, and a window-function subquery for latest alerts.

On the initial SQLite database, `EXPLAIN QUERY PLAN` reports that the left join searches the `ix_alerts_device_id` index, and the grouped HAVING query scans that covering index. The latest-per-device window query uses that index and a temporary B-tree for ordering. A further index is not justified by this empty, local dataset; re-evaluate with representative data.

The `devices` table contains `id`, `name`, `ip_address`, `device_type`, and `status`. The `alerts` table contains `id`, `device_id`, `severity`, `message`, `created_at`, and `demo_key`. `alerts.device_id` references `devices.id`.

After registering at least one device, run from the project root:

```bash
python -m app.demo_alerts seed
python -m app.demo_alerts seed
python -m app.demo_alerts cleanup
```

Each command backs up the existing database to a timestamped `netpulse.backup-*.db` before writing. Seed creates four clearly marked alerts; running it again returns the same IDs without duplicates. Cleanup removes only alerts with this script's `demo:netpulse7:` keys, leaving all devices and other alerts intact. The optional `--database PATH` selects a different NetPulse SQLite database. Keep backups private: they contain local data.

## Validation

```bash
python -m pytest -q
git diff --check
cd frontend && npm run build
```

SQLite data, backups, dependencies, and build outputs are excluded from Git.