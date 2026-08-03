# Funeral Management System

Django-based funeral policy, premium payment, client, agent commission, and funeral case management system.

## Production Stack

- Django
- PostgreSQL through `DATABASE_URL`
- WhiteNoise for static files
- Gunicorn WSGI server
- Render blueprint and Docker deployment files
- GitHub Actions CI against PostgreSQL

## Required Environment Variables

```bash
DJANGO_SECRET_KEY=replace-this-with-a-long-random-secret
DJANGO_DEBUG=False
DJANGO_ALLOWED_HOSTS=your-domain.example.com
DJANGO_CSRF_TRUSTED_ORIGINS=https://your-domain.example.com
DATABASE_URL=postgresql://user:password@host:5432/database
DJANGO_DATABASE_SSL_REQUIRE=True
DJANGO_SECURE_SSL_REDIRECT=True
DJANGO_SECURE_HSTS_SECONDS=31536000
```

`DATABASE_URL` is required when `DJANGO_DEBUG=False`; production will not fall back to SQLite.
Set `DJANGO_DATABASE_SSL_REQUIRE=False` only for trusted local/CI PostgreSQL instances that do not support SSL.

## Local PostgreSQL Run

```bash
docker compose up --build
```

The app will be available at `http://localhost:8000`, backed by the PostgreSQL service in `docker-compose.yml`.

## Manual Deployment Commands

```bash
python manage.py migrate
python manage.py collectstatic --noinput
gunicorn funeral_system.wsgi:application --access-logfile -
```

## Render Blueprint

`render.yaml` is included for a one-click style Render deployment with a managed PostgreSQL database.

After connecting the GitHub repository to Render:

1. Create the service from `render.yaml`.
2. Set `DJANGO_ALLOWED_HOSTS` to the Render hostname and any custom domains.
3. Set `DJANGO_CSRF_TRUSTED_ORIGINS` to the matching `https://` origins.
4. Keep `DATABASE_URL` connected to the managed PostgreSQL database.

The Render service runs migrations before starting Gunicorn and checks `/healthz/`.

## Docker

The included `Dockerfile` runs the app with Gunicorn on port `8000`. Provide all required environment variables at container runtime. Use `docker-compose.yml` for a local production-like PostgreSQL run.

## GitHub CI

`.github/workflows/ci.yml` installs dependencies, runs Django deployment checks, verifies migrations, applies migrations against PostgreSQL, collects static files, and runs the test suite.

## Data Migration

The local SQLite database is not committed. To migrate existing local data to PostgreSQL:

```bash
python manage.py dumpdata --natural-foreign --natural-primary --exclude contenttypes --exclude auth.Permission --indent 2 > backup.json
python manage.py migrate
python manage.py loaddata backup.json
```
