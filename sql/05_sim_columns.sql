-- ── Simulated engagement columns ──────────────────────────────────────────────
-- The dashboard simulates two deterministic per-NPI values (numpy Mersenne
-- Twister seeded from the NPI's last 6 digits):
--   sim_days_ago      days since last simulated field call  (3–90)
--   sim_prior_growth  simulated 2020→2021 Rx growth         (~N(0.03, 0.12))
--
-- MT output cannot be reproduced in SQL, so the values are computed once in
-- Python (python/backfill_sim_columns.py) and stored here. With the columns
-- populated, the app's momentum and churn-risk math runs inside the load_hcp
-- query (see db.py) instead of per-session Python, and the expensive
-- per-NPI RandomState precompute disappears from app cold start entirely.
--
-- Idempotent: safe to run repeatedly.

ALTER TABLE hcp_targeting_scores ADD COLUMN IF NOT EXISTS sim_days_ago     INTEGER;
ALTER TABLE hcp_targeting_scores ADD COLUMN IF NOT EXISTS sim_prior_growth DOUBLE PRECISION;

-- Reference: the expressions db.py computes on top of these columns.
-- Momentum (Rx acceleration vs simulated prior year):
--   ROUND(CAST(yoy_growth_pct / 100.0 - sim_prior_growth AS numeric), 4)
-- Churn risk (additive rule, clipped to [0, 1]; NULL yoy contributes 0,
-- decile 0/NULL is treated as 5, days idle is sim_days_ago - 1):
--   LEAST(GREATEST(ROUND(
--       CASE WHEN yoy_growth_pct < 0 THEN 0.35
--            WHEN yoy_growth_pct < 5 THEN 0.15 ELSE 0 END
--     + CASE WHEN COALESCE(NULLIF(growth_decile, 0), 5) <= 5 THEN 0.25 ELSE 0 END
--     + CASE WHEN COALESCE(NULLIF(growth_decile, 0), 5) <= 3 THEN 0.15 ELSE 0 END
--     + CASE WHEN sim_days_ago - 1 > 60 THEN 0.20 ELSE 0 END
--     + CASE WHEN sim_days_ago - 1 > 90 THEN 0.10 ELSE 0 END
--     + CASE WHEN COALESCE(opinion_leader_payments, 0) > 0 THEN -0.20 ELSE 0 END
--     + CASE WHEN COALESCE(NULLIF(volume_decile, 0), 5) >= 9 THEN -0.10 ELSE 0 END
--   , 2), 0), 1)
