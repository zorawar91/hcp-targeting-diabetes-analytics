"""Database engine and cached data loaders."""
import pandas as pd
import streamlit as st
from sqlalchemy import create_engine

# ── DATABASE ───────────────────────────────────────────────────────────────────
# Production: set DATABASE_URL in Streamlit Cloud secrets dashboard.
# Local: falls back to localhost PostgreSQL.
# Uses SQLAlchemy connection pool so a single connection is reused across reruns
# (avoids Neon serverless cold-start penalty on every interaction).
@st.cache_resource
def get_engine():
    try:
        dsn = st.secrets["DATABASE_URL"]
    except Exception:
        dsn = "postgresql://postgres:newpassword123@localhost:5432/postgres"
    return create_engine(
        dsn,
        pool_size=2,          # keep 2 connections warm
        max_overflow=3,       # allow up to 3 extra under burst
        pool_pre_ping=True,   # auto-heal dropped Neon connections
        pool_recycle=1800,    # recycle connections every 30 min
        connect_args={"connect_timeout": 10},
    )

def get_conn():
    """Return a SQLAlchemy engine — drop-in for pd.read_sql calls."""
    return get_engine()

# Columns used by the dashboard — avoids loading unused text fields
_BASE_COLS = """npi, last_name, first_name, credential, specialty,
               state, city, volume_decile, growth_decile, fills_2022,
               fills_2021, yoy_growth_pct, drug_cost_2022, drugs_2022,
               total_payment_usd, payment_count, opinion_leader_payments,
               targeting_score, segment"""

# Momentum/churn computed in SQL from the backfilled simulation columns
# (sql/05_sim_columns.sql + python/backfill_sim_columns.py). The expressions
# mirror analytics.derive_analytics_columns exactly: NULL yoy contributes 0
# to churn (and NULLs momentum), decile 0/NULL maps to 5, days idle is
# sim_days_ago - 1, and the additive churn rule is clipped to [0, 1].
_SIM_COLS = """,
               sim_days_ago     AS _sim_days_ago,
               sim_prior_growth AS _sim_prior_growth,
               CAST(ROUND(CAST(yoy_growth_pct / 100.0 - sim_prior_growth AS numeric), 4)
                    AS double precision) AS _momentum,
               CAST(LEAST(GREATEST(ROUND(
                     CASE WHEN yoy_growth_pct < 0 THEN 0.35
                          WHEN yoy_growth_pct < 5 THEN 0.15 ELSE 0 END
                   + CASE WHEN COALESCE(NULLIF(growth_decile, 0), 5) <= 5 THEN 0.25 ELSE 0 END
                   + CASE WHEN COALESCE(NULLIF(growth_decile, 0), 5) <= 3 THEN 0.15 ELSE 0 END
                   + CASE WHEN sim_days_ago - 1 > 60 THEN 0.20 ELSE 0 END
                   + CASE WHEN sim_days_ago - 1 > 90 THEN 0.10 ELSE 0 END
                   + CASE WHEN COALESCE(opinion_leader_payments, 0) > 0 THEN -0.20 ELSE 0 END
                   + CASE WHEN COALESCE(NULLIF(volume_decile, 0), 5) >= 9 THEN -0.10 ELSE 0 END
               , 2), 0), 1) AS double precision) AS _churn_risk"""

@st.cache_data(ttl=3600, show_spinner=False)
def load_hcp():
    # Preferred: simulation columns + momentum/churn computed in SQL.
    # Falls back to the base query on databases without the backfill.
    try:
        df = pd.read_sql(
            f"SELECT {_BASE_COLS}{_SIM_COLS} FROM hcp_targeting_scores", get_conn())
        if df["_sim_days_ago"].isna().any():   # partial backfill — recompute in app
            df = df.drop(columns=["_sim_days_ago", "_sim_prior_growth",
                                  "_momentum", "_churn_risk"])
        return df
    except Exception:
        return pd.read_sql(
            f"SELECT {_BASE_COLS} FROM hcp_targeting_scores", get_conn())

@st.cache_data(ttl=3600, show_spinner=False)
def load_drug_trends():
    return pd.read_sql("""
        SELECT drug_class, year,
               SUM(prescribers)    AS prescribers,
               SUM(total_fills)    AS total_fills,
               SUM(total_cost_usd) AS total_cost_usd
        FROM v_drug_trends
        GROUP BY drug_class, year ORDER BY drug_class, year
    """, get_conn())

