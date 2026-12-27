"""Apply the EnergyIQ Supabase migrations to a Postgres database.

Usage:
    DATABASE_URL=postgresql://postgres:<password>@db.<project-ref>.supabase.co:5432/postgres \
        python run_schema.py

The whole migration file is sent in one execute call so that functions,
policies and dollar-quoted blocks are not broken apart.
"""

import os
import sys
from pathlib import Path

from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parent / ".env")

MIGRATIONS_DIR = Path(__file__).resolve().parent.parent / "supabase" / "migrations"


def main() -> None:
    database_url = os.environ.get("DATABASE_URL")
    if not database_url:
        print("DATABASE_URL is not set. Copy it from Supabase > Project Settings > Database.")
        sys.exit(1)

    try:
        import psycopg
    except ImportError:
        print("Install psycopg first:  pip install 'psycopg[binary]'")
        sys.exit(1)

    files = sorted(MIGRATIONS_DIR.glob("*.sql"))
    if not files:
        print(f"No migrations found in {MIGRATIONS_DIR}")
        sys.exit(1)

    with psycopg.connect(database_url, autocommit=True) as conn:
        for path in files:
            print(f"Applying {path.name} ...")
            conn.execute(path.read_text(encoding="utf-8"))
    print("Migrations applied.")


if __name__ == "__main__":
    main()
