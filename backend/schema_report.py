#!/usr/bin/env python3
"""
READ-ONLY schema report. Makes no writes of any kind.

Prints every table in the live database, its columns (name/type/nullable),
its indexes, and its row count. Used to compare the live pre-Alembic schema
against what the current models expect, so a safe additive migration can be
written instead of guessing.

Usage (from backend/):
    python schema_report.py
"""

from sqlalchemy import inspect, text
from app.db.session import engine

def main():
    insp = inspect(engine)
    tables = sorted(insp.get_table_names())

    if not tables:
        print("No tables found in database.")
        return

    with engine.connect() as conn:
        for t in tables:
            print(f"\n=== {t} ===")
            cols = insp.get_columns(t)
            for c in cols:
                print(f"  {c['name']:<24} {str(c['type']):<20} nullable={c['nullable']}")

            idxs = insp.get_indexes(t)
            if idxs:
                print("  indexes:")
                for i in idxs:
                    print(f"    {i['name']} on {i['column_names']} unique={i['unique']}")
            else:
                print("  indexes: (none)")

            try:
                count = conn.execute(text(f'SELECT COUNT(*) FROM "{t}"')).scalar()
                print(f"  row count: {count}")
            except Exception as exc:
                print(f"  row count: <error: {exc}>")

    try:
        av = insp.get_table_names()
        if "alembic_version" in av:
            with engine.connect() as conn:
                v = conn.execute(text("SELECT version_num FROM alembic_version")).fetchall()
                print(f"\nalembic_version table exists, current stamp(s): {v}")
        else:
            print("\nNo alembic_version table -- this DB has never been touched by Alembic.")
    except Exception as exc:
        print(f"\nCould not check alembic_version: {exc}")

if __name__ == "__main__":
    main()
