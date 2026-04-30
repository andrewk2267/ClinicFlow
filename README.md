# ClinicFlow

ClinicFlow is a full-stack starter application for a multi-outlet medical clinic business in Singapore.
It includes:

- Outlet-aware authentication
- Patient, doctor, medicine, diagnostic test, and invoicing modules
- Operational master data maintenance
- Multi-user login access for administrators, outlet managers, and front desk staff
- Dashboard and reporting views
- Responsive web UI suitable for desktop, tablet, and mobile browsers

## Technology

- FastAPI for the application and API layer
- SQLAlchemy for persistence
- Jinja2 templates for responsive UI
- SQLite for local development
- Vercel-compatible ASGI packaging for deployment

## Project Structure

```text
app/
  api/
  core/
  db/
  models/
  schemas/
  services/
  templates/
  static/
tests/
```

## Run Locally

1. Create a virtual environment.
2. Install dependencies from `requirements.txt`.
3. Start the app:

```bash
uvicorn app.main:app --reload
```

4. Open `http://127.0.0.1:8000`

## Deploy To Vercel

This project is packaged to run as a new Vercel project using the ASGI entrypoint at `api/index.py`.

1. Push this folder to a Git repository.
2. Create a new project in Vercel and import that repository.
3. Set environment variables in Vercel:

```text
SECRET_KEY=replace-with-a-secure-random-string
AUTO_INIT_SCHEMA=0
ENABLE_DEMO_SEED=0
```

4. Optional but recommended for production persistence:

```text
DATABASE_URL=<managed-postgres-or-mysql-connection-string>
```

5. Deploy.

### Important Vercel Note

If `DATABASE_URL` is not supplied, the app falls back to SQLite under `/tmp/clinicflow.db` on Vercel. That is suitable only for demos because Vercel serverless storage is ephemeral and not shared reliably across instances.

For a real clinic deployment, use a managed database such as Vercel Postgres, Neon, Supabase, RDS, or Cloud SQL.

## Production Setup

For a production deployment:

1. Use a managed Postgres database and set `DATABASE_URL`.
2. Keep `AUTO_INIT_SCHEMA=0` and `ENABLE_DEMO_SEED=0`.
3. Run migrations before or during deployment:

```bash
alembic upgrade head
```

4. Deploy to Vercel after the schema is ready.

## Migration Files

- Alembic config: `alembic.ini`
- Migration environment: `alembic/env.py`
- Initial schema migration: `alembic/versions/20260430_0001_initial_schema.py`

## Demo Logins

- `admin` / `Admin123!`
- `novena.manager` / `Manager123!`
- `jurong.reception` / `Reception123!`

The default seed includes two Singapore outlets, sample patients, doctors, medicines, test orders, invoices, and multi-user access records.

## Test

```bash
pytest
```
