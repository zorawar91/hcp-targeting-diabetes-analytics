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

@st.cache_data(ttl=3600, show_spinner=False)
def load_hcp():
    # Select only columns used by the dashboard — avoids loading unused text fields
    return pd.read_sql("""
        SELECT npi, last_name, first_name, credential, specialty,
               state, city, volume_decile, growth_decile, fills_2022,
               fills_2021, yoy_growth_pct, drug_cost_2022, drugs_2022,
               total_payment_usd, payment_count, opinion_leader_payments,
               targeting_score, segment
        FROM hcp_targeting_scores
    """, get_conn())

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

