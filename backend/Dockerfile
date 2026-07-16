FROM python:3.11-slim

WORKDIR /app

# System deps needed to build psycopg / argon2-cffi wheels on some platforms.
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# Migrations run at application startup (app/db/init_db.py -> run_migrations()),
# so no separate migrate step is required here -- but the entrypoint below
# still runs `alembic upgrade head` explicitly first, so a migration failure
# surfaces as a clear, immediate container exit rather than a half-started
# app.
COPY docker-entrypoint.sh /app/docker-entrypoint.sh
RUN chmod +x /app/docker-entrypoint.sh

EXPOSE 8000

ENTRYPOINT ["/app/docker-entrypoint.sh"]
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
