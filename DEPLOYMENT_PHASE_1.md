# Deployment: Commercial PostgreSQL Setup

The project is prepared for commercial online deployment with PostgreSQL, environment-based secrets, static-file serving, and production security toggles.

## Current Database

Local development still falls back to the existing SQLite database when `DATABASE_URL` is not set.

Do not delete existing data, reset migrations, or remove working features during this phase.

## Production Database

Set `DATABASE_URL` on the hosting provider to a PostgreSQL connection string:

```bash
DATABASE_URL=postgresql://user:password@host:5432/database
```

The app will use PostgreSQL automatically when this variable exists.

## Required Environment Variables

```bash
DJANGO_SECRET_KEY=replace-this-with-a-long-random-secret
DJANGO_DEBUG=False
DJANGO_ALLOWED_HOSTS=your-domain.example.com
DATABASE_URL=postgresql://user:password@host:5432/database
DJANGO_SECURE_SSL_REDIRECT=True
DJANGO_SECURE_HSTS_SECONDS=31536000
```

## Data Migration From SQLite

Before loading existing local data into PostgreSQL, export the current SQLite data with:

```bash
python manage.py dumpdata > backup.json
```

After configuring `DATABASE_URL`, run migrations and load the backup:

```bash
python manage.py migrate
python manage.py loaddata backup.json
```

## Static Files

Static files are served with WhiteNoise. Run this during deployment:

```bash
python manage.py collectstatic --noinput
```
