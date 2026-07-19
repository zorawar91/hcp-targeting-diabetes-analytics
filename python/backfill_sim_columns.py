"""One-time backfill of sim_days_ago / sim_prior_growth (see sql/05_sim_columns.sql).

Computes the deterministic seeded per-NPI simulation values with the exact
same functions the app uses, then stores them on hcp_targeting_scores so the
momentum/churn math can run inside SQL and the app skips the per-NPI
RandomState precompute at cold start.

Usage:
    DATABASE_URL=postgresql://... python3 python/backfill_sim_columns.py
    (or run from a checkout whose .streamlit/secrets.toml has DATABASE_URL)

Idempotent: recomputes and overwrites the two columns; touches nothing else.
"""
import io
import os
import sys
from pathlib import Path

import psycopg2

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from analytics import _last_call_days_ago, _prior_growth  # noqa: E402


def resolve_dsn():
    dsn = os.environ.get("DATABASE_URL")
    if dsn:
        return dsn
    secrets = ROOT / ".streamlit" / "secrets.toml"
    if secrets.exists():
        try:
            import tomllib
            data = tomllib.loads(secrets.read_text())
        except ModuleNotFoundError:          # Python < 3.11
            import re
            m = re.search(r'DATABASE_URL\s*=\s*"([^"]+)"', secrets.read_text())
            data = {"DATABASE_URL": m.group(1)} if m else {}
        if "DATABASE_URL" in data:
            return data["DATABASE_URL"]
    sys.exit("No DATABASE_URL in environment or .streamlit/secrets.toml")


def main():
    dsn = resolve_dsn().replace("postgresql+psycopg2://", "postgresql://")
    conn = psycopg2.connect(dsn)
    cur = conn.cursor()

    cur.execute("ALTER TABLE hcp_targeting_scores ADD COLUMN IF NOT EXISTS sim_days_ago INTEGER")
    cur.execute("ALTER TABLE hcp_targeting_scores ADD COLUMN IF NOT EXISTS sim_prior_growth DOUBLE PRECISION")

    cur.execute("SELECT npi FROM hcp_targeting_scores")
    npis = [int(r[0] or 0) for r in cur.fetchall()]
    print(f"computing seeded values for {len(npis):,} NPIs…")

    buf = io.StringIO()
    for n in npis:
        buf.write(f"{n}\t{_last_call_days_ago(n)}\t{_prior_growth(n)!r}\n")
    buf.seek(0)

    cur.execute("""
        CREATE TEMP TABLE _sim_backfill
        (npi BIGINT PRIMARY KEY, d INTEGER, p DOUBLE PRECISION) ON COMMIT DROP
    """)
    cur.copy_from(buf, "_sim_backfill", columns=("npi", "d", "p"))
    # npi is BIGINT on some deployments and VARCHAR on others — cast to match
    # the int() the seeded values were computed from
    cur.execute("""
        UPDATE hcp_targeting_scores h
        SET sim_days_ago = b.d, sim_prior_growth = b.p
        FROM _sim_backfill b
        WHERE h.npi::text ~ '^[0-9]+$' AND CAST(h.npi AS bigint) = b.npi
    """)
    updated = cur.rowcount
    conn.commit()

    cur.execute("SELECT COUNT(*) FROM hcp_targeting_scores WHERE sim_days_ago IS NULL")
    nulls = cur.fetchone()[0]
    print(f"updated {updated:,} rows; {nulls:,} rows left NULL")
    conn.close()


if __name__ == "__main__":
    main()
