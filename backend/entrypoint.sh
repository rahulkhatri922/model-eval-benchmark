#!/usr/bin/env sh
set -e

echo "Waiting for the database..."
python - <<'PY'
import os, time
import dj_database_url
cfg = dj_database_url.config(default=os.environ.get("DATABASE_URL", ""))
if cfg.get("ENGINE", "").endswith("postgresql"):
    import psycopg2
    for attempt in range(30):
        try:
            psycopg2.connect(
                dbname=cfg["NAME"], user=cfg["USER"], password=cfg["PASSWORD"],
                host=cfg["HOST"], port=cfg["PORT"] or 5432,
            ).close()
            break
        except Exception:
            print(f"  db not ready ({attempt+1}/30)...")
            time.sleep(1)
PY

python manage.py migrate --noinput
python manage.py seed --demo-ratings || echo "seed skipped"

echo "Starting gunicorn..."
exec gunicorn config.wsgi:application --bind 0.0.0.0:8000 --workers 3 --timeout 120
