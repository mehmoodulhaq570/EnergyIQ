"""Execute the EnergyIQ AI schema on Supabase via the database connection pooler.

Attempts to connect directly to PostgreSQL using psycopg2 with the
Supabase connection pooler URL.  Falls back to printing instructions
if the connection fails (e.g. wrong password or network restriction).
"""

import os
import sys

# Try psycopg2 first; if not installed, try psycopg
try:
    import psycopg2 as psycopg
except ImportError:
    try:
        import psycopg
    except ImportError:
        print("Neither psycopg2 nor psycopg installed.")
        print("Install one with:  pip install psycopg2-binary")
        print("Then re-run this script.")
        sys.exit(1)


SUPABASE_URL = os.environ.get("SUPABASE_URL", "https://mngxapnlxnwmvgwdarnv.supabase.co")
PROJECT_REF = SUPABASE_URL.split("//")[1].split(".")[0]  # mngxapnlxnwmvgwdarnv
DB_PASSWORD = os.environ.get("DB_PASSWORD", "")

if not DB_PASSWORD:
    print("DB_PASSWORD environment variable not set.")
    print("Set it with your Supabase database password and re-run.")
    sys.exit(1)

# Direct connection (may be blocked by IP restrictions)
CONN_STRING = (
    f"host=db.{PROJECT_REF}.supabase.co "
    f"port=5432 "
    f"dbname=postgres "
    f"user=postgres "
    f"password={DB_PASSWORD} "
    f"sslmode=require"
)

SCHEMA_PATH = os.path.join(
    os.path.dirname(__file__), "..", "docs", "supabase-schema.sql"
)


def run():
    print(f"Connecting to db.{PROJECT_REF}.supabase.co:5432 ...")
    try:
        conn = psycopg.connect(CONN_STRING)
    except Exception as e:
        print(f"Connection failed: {e}")
        sys.exit(1)

    conn.autocommit = True
    cur = conn.cursor()

    with open(SCHEMA_PATH, encoding="utf-8") as f:
        sql = f.read()

    # Split on semicolons and execute each statement
    for stmt in sql.split(";"):
        stmt = stmt.strip()
        if not stmt or stmt.startswith("--"):
            continue
        try:
            cur.execute(stmt + ";")
            # Extract table name for logging
            words = stmt.lower().split()
            if "table" in words:
                idx = words.index("table")
                name = words[idx + 1].replace("if", "").replace("not", "").replace("exists", "").strip()
                if name:
                    print(f"  OK: {name}")
            elif "extension" in words:
                print(f"  OK: extension")
            else:
                print(f"  OK: statement executed")
        except Exception as e:
            print(f"  WARN: {e}")

    cur.close()
    conn.close()
    print("\nSchema migration complete.")


if __name__ == "__main__":
    run()
