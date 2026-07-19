"""Scoring, simulation, and derived-analytics logic (no UI)."""
import numpy as np
import pandas as pd
import streamlit as st
from functools import lru_cache
from datetime import datetime, timedelta
from sklearn.ensemble import GradientBoostingRegressor
from sklearn.preprocessing import MinMaxScaler, LabelEncoder
from sklearn.metrics import r2_score as sk_r2

from constants import (
    CALL_CADENCE_DAYS, KOL_CADENCE_DAYS, CDC_T2D_PREV,
    CALL_COST_USD, REV_PER_FILL,
)


def cadence_days(row):
    is_kol = float(row.get("opinion_leader_payments", 0) or 0) > 0
    return KOL_CADENCE_DAYS if is_kol else CALL_CADENCE_DAYS.get(
        str(row.get("segment", "Deprioritise")), 180)

def cadence_label(row):
    d = cadence_days(row)
    return {21:"Every 3 weeks",28:"Every 4 weeks",
            42:"Every 6 weeks",84:"Every 12 weeks",180:"Every 6 months"}.get(d, f"Every {d} days")

@lru_cache(maxsize=None)
def _last_call_days_ago(npi):
    """Deterministic seeded days-since-last-call per NPI (3–90). Cached: the
    seeded RandomState is built once per NPI instead of on every call."""
    try:
        seed = int(str(int(npi or 0))[-6:]) % (2**31)
    except Exception:
        seed = 42
    return int(np.random.RandomState(seed).randint(3, 91))

def sim_last_call(npi):
    """Deterministic seeded last-call date per NPI (3–90 days ago)."""
    return datetime.now() - timedelta(days=_last_call_days_ago(npi))

def call_due_status(row):
    """Returns (status_label, detail, color, bg_color)."""
    last     = sim_last_call(row.get("npi", 0))
    cadence  = cadence_days(row)
    days_since = (datetime.now() - last).days
    days_left  = cadence - days_since
    next_date  = (last + timedelta(days=cadence)).strftime("%-d %b")
    if days_left < 0:
        return "Overdue",  f"{abs(days_left)}d overdue",  "#FF3B30", "#FFF0EF"
    elif days_left <= 7:
        return "Due Soon", f"Due {next_date}",            "#FF9500", "#FFF8ED"
    else:
        return "On Track", f"Due {next_date}",            "#34C759", "#EDFBF1"

# ── HELPER FUNCTIONS ───────────────────────────────────────────────────────────

def recommended_action(row):
    gd  = int(row.get("growth_decile",  5) or 5)
    vd  = int(row.get("volume_decile",  5) or 5)
    kol = float(row.get("opinion_leader_payments", 0) or 0) > 0
    sp  = str(row.get("specialty", "") or "").lower()
    if kol:
        return "Advisory Board / Speaker invitation"
    elif gd >= 8 and vd >= 8:
        return "Detail GLP-1 + defend Rx share"
    elif gd >= 8:
        return "Detail + sample — GLP-1 Agonists"
    elif vd >= 8:
        return "Defend Rx share — SGLT-2 Inhibitors"
    elif "endo" in sp:
        return "DPP-4 add-on therapy education"
    elif gd >= 6:
        return "GLP-1 introduction call"
    else:
        return "Foundation call — Biguanides"


def loyalty_tier(row, full_df):
    p75   = full_df["fills_2022"].quantile(0.75)
    p25   = full_df["fills_2022"].quantile(0.25)
    fills = float(row.get("fills_2022") or 0)
    yoy   = float(row.get("yoy_growth_pct") or 0)
    if fills >= p75 and yoy > 0:
        return "Loyalist",     "#166534", "#EDFBF1"
    elif fills >= p25 and yoy >= -10:
        return "Intermittent", "#92400e", "#FFF8ED"
    elif fills > 0:
        return "Tourist",      "#991b1b", "#FFF0EF"
    else:
        return "Non-Rx",       "#6E6E73", "#F5F5F7"


def sim_calls(npi):
    try:
        seed = int(str(int(npi or 0))[-6:])
    except Exception:
        seed = 42
    rng      = np.random.RandomState(seed)
    types    = ["F2F Call","P2P Call","Virtual Meeting","Sample Drop","Email / Digital"]
    brands   = ["GLP-1 Agonists","SGLT-2 Inhibitors","DPP-4 Inhibitors","Biguanides","Sulfonylureas"]
    outcomes = ["Product detailed","Samples requested","Follow-up booked","Left materials","Event invited"]
    n, base  = int(rng.randint(3, 7)), 0
    rows = []
    for _ in range(n):
        base += int(rng.randint(18, 85))
        dt    = pd.Timestamp("2024-06-01") - pd.Timedelta(days=base)
        ctype = str(rng.choice(types))
        rows.append({
            "Date":    dt.strftime("%b %Y"),
            "Type":    ctype,
            "Mins":    str(int(rng.randint(5,18))) if "Email" not in ctype else "—",
            "Brand":   str(rng.choice(brands)),
            "Outcome": str(rng.choice(outcomes)),
        })
    return pd.DataFrame(rows)


def brand_recs(row):
    sp  = str(row.get("specialty","") or "").lower()
    vd  = int(row.get("volume_decile",  5) or 5)
    gd  = int(row.get("growth_decile",  5) or 5)
    kol = float(row.get("opinion_leader_payments", 0) or 0) > 0
    rows = []
    if gd >= 8:
        rows.append(["1","GLP-1 Agonists","Detail + Sample",f"Growth D{gd}/10 — accelerating momentum"])
    if vd >= 8:
        rows.append([str(len(rows)+1),"SGLT-2 Inhibitors","Defend Rx Share",f"Volume D{vd}/10 — protect prescriptions"])
    if kol:
        rows.append([str(len(rows)+1),"Speaker / Advisory","Advisory Board","KOL — industry engagement opportunity"])
    if "endo" in sp:
        rows.append([str(len(rows)+1),"DPP-4 Inhibitors","Sample + Educate","Endocrinologist — add-on therapy"])
    if "cardio" in sp:
        rows.append([str(len(rows)+1),"SGLT-2 Inhibitors","CV Outcome Data","Cardiologist — cardiovascular benefit"])
    if not rows:
        rows.append(["1","Biguanides","Educate + Build","Foundation diabetes therapy"])
    return pd.DataFrame(rows, columns=["#","Brand / Programme","Action","Rationale"])

# ── ML TARGETING SCORER ────────────────────────────────────────────────────────
# Trains a Gradient Boosting Regressor on 7 features from the CMS dataset.
# Target: fills_2022 (actual prescribing volume) — predicted from prior-year
# data + contextual signals. In production this would be: "given last year's
# data, predict this year's prescribing" enabling forward-looking prioritisation.
# Self-supervised on public CMS data — no proprietary call outcomes required.

_ML_FEATURES = [
    'fills_2021',       # prior-year Rx volume
    'volume_decile',    # specialty-normalised volume rank
    'growth_decile',    # specialty-normalised growth rank
    'yoy_growth_pct',   # year-on-year change signal
    'is_kol',           # KOL status (derived from Open Payments)
    't2d_prev',         # state-level T2D prevalence (market size proxy)
    'specialty_enc',    # label-encoded specialty
]
_ML_FEAT_LABELS = [
    'Prior Fills (2021)', 'Volume Rank', 'Growth Rank',
    'YoY Growth %', 'KOL Status', 'T2D Prevalence', 'Specialty',
]

@st.cache_data(show_spinner=False)
def train_ml_targeting_model(df_signature, _df):
    """Train GBR on CMS features to produce ml_targeting_score (0-1)."""
    df = _df.copy()
    df['t2d_prev']      = df['state'].map(CDC_T2D_PREV).fillna(10.0)
    df['is_kol']        = (df['opinion_leader_payments'].fillna(0) > 0).astype(float)
    le = LabelEncoder()
    df['specialty_enc'] = le.fit_transform(df['specialty'].fillna('Unknown'))

    train_mask = df[_ML_FEATURES + ['fills_2022']].notna().all(axis=1)
    X_tr = df.loc[train_mask, _ML_FEATURES].values
    y_tr = df.loc[train_mask, 'fills_2022'].values

    gbr = GradientBoostingRegressor(
        n_estimators=150, max_depth=3, learning_rate=0.1,
        subsample=0.8, min_samples_leaf=20, random_state=42,
    )
    gbr.fit(X_tr, y_tr)

    feat_med = df[_ML_FEATURES].median()
    X_all    = df[_ML_FEATURES].fillna(feat_med).values
    raw_pred = gbr.predict(X_all)
    scaler   = MinMaxScaler()
    ml_scores = scaler.fit_transform(raw_pred.reshape(-1, 1)).flatten().round(4)

    importances = {
        lbl: round(float(imp) * 100, 1)
        for lbl, imp in zip(_ML_FEAT_LABELS, gbr.feature_importances_)
    }
    r2 = round(float(sk_r2(y_tr, gbr.predict(X_tr))), 3)
    return ml_scores, importances, r2


@lru_cache(maxsize=None)
def _prior_growth(npi):
    """Deterministic seeded simulated 2020→2021 growth per NPI. Cached."""
    seed = int(str(int(npi or 0))[-6:]) % (2**31)
    return float(np.random.RandomState(seed).normal(0.03, 0.12))

def momentum_score(row):
    """Estimate Rx acceleration vs prior year (positive = accelerating)."""
    prior_growth = _prior_growth(int(row.get("npi", 0) or 0))
    curr_growth  = float(row.get("yoy_growth_pct", 0) or 0) / 100
    return round(curr_growth - prior_growth, 4)


def momentum_label(m):
    if   m >  0.12: return "Accelerating", "#34C759", "#EDFBF1"
    elif m >  0.03: return "Gaining",      "#003DA5", "#E3EEFB"
    elif m > -0.03: return "Stable",       "#FF9500", "#FFF8ED"
    elif m > -0.12: return "Slowing",      "#FF9500", "#FFF8ED"
    else:           return "Declining",    "#FF3B30", "#FFF0EF"


def churn_risk(row):
    """0–1 churn probability for High Value HCPs."""
    gd        = int(row.get("growth_decile", 5) or 5)
    vd        = int(row.get("volume_decile", 5) or 5)
    yoy       = float(row.get("yoy_growth_pct", 0) or 0)
    kol       = float(row.get("opinion_leader_payments", 0) or 0) > 0
    days_idle = (datetime.now() - sim_last_call(row.get("npi", 0))).days
    risk = 0.0
    if yoy < 0:          risk += 0.35
    elif yoy < 5:        risk += 0.15
    if gd <= 5:          risk += 0.25
    if gd <= 3:          risk += 0.15
    if days_idle > 60:   risk += 0.20
    if days_idle > 90:   risk += 0.10
    if kol:              risk -= 0.20
    if vd >= 9:          risk -= 0.10
    return min(max(round(risk, 2), 0.0), 1.0)


def drug_profile(row):
    """Infer primary drug class and GLP-1 upgrade potential."""
    sp  = str(row.get("specialty", "") or "").lower()
    vd  = int(row.get("volume_decile", 5) or 5)
    gd  = int(row.get("growth_decile", 5) or 5)
    if   "cardio"  in sp: primary, upgrade = "SGLT-2 Inhibitors", ("GLP-1 Agonists" if gd < 7 else None)
    elif "endo"    in sp: primary, upgrade = ("GLP-1 Agonists" if vd >= 7 else "DPP-4 Inhibitors"), (None if vd >= 7 else "GLP-1 Agonists")
    elif "nephro"  in sp: primary, upgrade = "SGLT-2 Inhibitors", ("GLP-1 Agonists" if gd >= 6 else None)
    elif vd >= 8 and gd >= 8: primary, upgrade = "GLP-1 Agonists", None
    elif vd >= 8:         primary, upgrade = "SGLT-2 Inhibitors", ("GLP-1 Agonists" if gd >= 5 else None)
    elif gd >= 8:         primary, upgrade = "DPP-4 Inhibitors",  "GLP-1 Agonists"
    elif vd >= 5:         primary, upgrade = "Biguanides",         "DPP-4 Inhibitors"
    else:                 primary, upgrade = "Biguanides",         None
    return primary, upgrade


def hcp_roi(row, calls=3):
    """(revenue_uplift, call_cost, net_roi, roi_ratio) for converting this HCP."""
    fills = float(row.get("fills_2022", 0) or 0)
    seg   = str(row.get("segment", "") or "")
    pct   = {"Growth": 0.40, "Maintenance": 0.20}.get(seg, 0.10)
    uplift = fills * pct * REV_PER_FILL
    cost   = calls * CALL_COST_USD
    return round(uplift), round(cost), round(uplift - cost), round(uplift / max(cost, 1), 1)


@st.cache_data(ttl=3600, show_spinner=False)
def compute_seeded_sim_columns(df_signature, _npis):
    """Per-NPI deterministic simulated values (last-call days-ago, prior-year
    growth), computed once per data load. Seeding a RandomState per NPI is by
    far the most expensive step in the derived analytics, so it is cached here
    (and warms the lru_caches every scattered sim_last_call caller hits)."""
    npis = _npis.fillna(0).astype("int64")
    days  = np.fromiter((_last_call_days_ago(n) for n in npis),
                        dtype=np.int64, count=len(npis))
    prior = np.fromiter((_prior_growth(n) for n in npis),
                        dtype=float, count=len(npis))
    return days, prior


def derive_analytics_columns(fdf, calls=3):
    """Vectorised equivalent of the per-row momentum/churn/drug/roi apply block.

    Produces the same eight columns the row-wise apply() calls did, but in
    a handful of NumPy ops instead of one Python call per row × four passes.
    Requires the precomputed _sim_days_ago / _sim_prior_growth columns from
    compute_seeded_sim_columns. Over a national (~227K-row) view this block
    was the dominant per-rerun cost.
    """
    # NaN yoy/fills propagate (matching `float(nan or 0)` → nan in the row fns);
    # deciles map 0/NaN → 5 (matching `int(x or 5)`).
    yoy = pd.to_numeric(fdf["yoy_growth_pct"], errors="coerce").to_numpy(dtype=float)
    gd  = pd.to_numeric(fdf["growth_decile"], errors="coerce").fillna(5).replace(0, 5).astype(int).to_numpy()
    vd  = pd.to_numeric(fdf["volume_decile"], errors="coerce").fillna(5).replace(0, 5).astype(int).to_numpy()
    fills = pd.to_numeric(fdf["fills_2022"], errors="coerce").to_numpy(dtype=float)
    kol = (pd.to_numeric(fdf["opinion_leader_payments"], errors="coerce").fillna(0) > 0).to_numpy()
    seg = fdf["segment"].astype(str)
    sp  = fdf["specialty"].fillna("").astype(str).str.lower()

    # ── momentum / churn ── computed in SQL when the DB has the backfilled
    # simulation columns (db.py); recomputed here otherwise, same rule.
    if "_momentum" in fdf.columns and "_churn_risk" in fdf.columns:
        momentum = fdf["_momentum"].to_numpy(dtype=float)
        churn    = fdf["_churn_risk"].to_numpy(dtype=float)
    else:
        # momentum: curr_growth − simulated prior_growth (deterministic per NPI)
        prior = fdf["_sim_prior_growth"].to_numpy(dtype=float)
        momentum = np.round(yoy / 100.0 - prior, 4)
        # churn: same additive rule as churn_risk(), clipped to [0, 1].
        # −1 matches churn_risk(): its outer datetime.now() runs before the one
        # inside sim_last_call, so the timedelta truncates to days_ago − 1
        days_idle = fdf["_sim_days_ago"].to_numpy() - 1
        risk = (
            np.where(yoy < 0, 0.35, np.where(yoy < 5, 0.15, 0.0))
            + np.where(gd <= 5, 0.25, 0.0) + np.where(gd <= 3, 0.15, 0.0)
            + np.where(days_idle > 60, 0.20, 0.0) + np.where(days_idle > 90, 0.10, 0.0)
            + np.where(kol, -0.20, 0.0) + np.where(vd >= 9, -0.10, 0.0)
        )
        churn = np.clip(np.round(risk, 2), 0.0, 1.0)

    # ── drug profile ── priority-ordered branches identical to drug_profile()
    is_cardio = sp.str.contains("cardio", regex=False).to_numpy()
    is_endo   = sp.str.contains("endo",   regex=False).to_numpy()
    is_nephro = sp.str.contains("nephro", regex=False).to_numpy()
    conds = [
        is_cardio, is_endo, is_nephro,
        (vd >= 8) & (gd >= 8), vd >= 8, gd >= 8, vd >= 5,
    ]
    primary_choices = [
        np.full(len(fdf), "SGLT-2 Inhibitors", dtype=object),
        np.where(vd >= 7, "GLP-1 Agonists", "DPP-4 Inhibitors").astype(object),
        np.full(len(fdf), "SGLT-2 Inhibitors", dtype=object),
        np.full(len(fdf), "GLP-1 Agonists", dtype=object),
        np.full(len(fdf), "SGLT-2 Inhibitors", dtype=object),
        np.full(len(fdf), "DPP-4 Inhibitors", dtype=object),
        np.full(len(fdf), "Biguanides", dtype=object),
    ]
    upgrade_choices = [
        np.where(gd < 7, "GLP-1 Agonists", None).astype(object),
        np.where(vd >= 7, None, "GLP-1 Agonists").astype(object),
        np.where(gd >= 6, "GLP-1 Agonists", None).astype(object),
        np.full(len(fdf), None, dtype=object),
        np.where(gd >= 5, "GLP-1 Agonists", None).astype(object),
        np.full(len(fdf), "GLP-1 Agonists", dtype=object),
        np.full(len(fdf), "DPP-4 Inhibitors", dtype=object),
    ]
    drug_primary = np.select(conds, primary_choices, default="Biguanides")
    drug_upgrade = np.select(conds, upgrade_choices, default=None)

    # ── ROI ── segment-based uplift vs fixed call cost
    pct = seg.map({"Growth": 0.40, "Maintenance": 0.20}).fillna(0.10).to_numpy()
    uplift = fills * pct * REV_PER_FILL
    cost   = calls * CALL_COST_USD
    # Python round() here, not np.round — hcp_roi() rounds the ratio with
    # decimal-correct half-even (np.round differs on values like 18.85)
    roi_ratio = np.array([round(x, 1) for x in (uplift / max(cost, 1)).tolist()])
    return {
        "_momentum": momentum, "_churn_risk": churn,
        "_drug_primary": drug_primary, "_drug_upgrade": drug_upgrade,
        "_roi_uplift": np.round(uplift), "_roi_cost": np.full(len(fdf), round(cost)),
        "_roi_net": np.round(uplift - cost), "_roi_ratio": roi_ratio,
    }

