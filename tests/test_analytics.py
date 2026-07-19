"""Tests for the analytics module.

The core invariant: derive_analytics_columns (the vectorised fast path used by
the dashboard) must produce byte-identical results to the row-wise reference
functions (momentum_score, churn_risk, drug_profile, hcp_roi) it replaced.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from analytics import (
    _last_call_days_ago, _prior_growth, momentum_score, momentum_label,
    churn_risk, drug_profile, hcp_roi, cadence_days, cadence_label,
    derive_analytics_columns,
)
from constants import state_full


def make_df(n=5000, seed=7):
    rng = np.random.RandomState(seed)
    specialties = ["Endocrinology", "Cardiology", "Nephrology", "Internal Medicine",
                   "Family Practice", "Cardiovascular Disease", "Nurse Practitioner"]
    df = pd.DataFrame({
        "npi": rng.randint(1_000_000_000, 1_999_999_999, n).astype(float),
        "specialty": rng.choice(specialties, n),
        "segment": rng.choice(["High Value", "Growth", "Maintenance", "Deprioritise"], n),
        "volume_decile": rng.randint(0, 11, n),
        "growth_decile": rng.randint(0, 11, n),
        "yoy_growth_pct": rng.normal(5, 30, n).round(1),
        "fills_2022": rng.randint(0, 5000, n).astype(float),
        "opinion_leader_payments": rng.choice([0.0, 0.0, 0.0, 1500.0], n),
    })
    # NaN yoy rows exercise the `float(nan or 0)` propagation semantics
    df.loc[df.sample(frac=0.03, random_state=1).index, "yoy_growth_pct"] = np.nan
    # precomputed seeded columns (in the app: compute_seeded_sim_columns)
    npis = df["npi"].fillna(0).astype("int64")
    df["_sim_days_ago"] = np.fromiter((_last_call_days_ago(n) for n in npis),
                                      dtype=np.int64, count=len(npis))
    df["_sim_prior_growth"] = np.fromiter((_prior_growth(n) for n in npis),
                                          dtype=float, count=len(npis))
    return df


@pytest.fixture(scope="module")
def df():
    return make_df()


@pytest.fixture(scope="module")
def derived(df):
    return derive_analytics_columns(df)


def test_momentum_matches_reference(df, derived):
    ref = df.apply(momentum_score, axis=1).to_numpy()
    assert np.allclose(ref, derived["_momentum"], equal_nan=True)


def test_churn_matches_reference(df, derived):
    ref = df.apply(churn_risk, axis=1).to_numpy()
    assert np.allclose(ref.astype(float), derived["_churn_risk"].astype(float))


def test_drug_profile_matches_reference(df, derived):
    ref = df.apply(lambda r: drug_profile(r), axis=1)
    assert all(a == b for a, b in zip((x[0] for x in ref), derived["_drug_primary"]))
    assert all(a == b or (a is None and b is None)
               for a, b in zip((x[1] for x in ref), derived["_drug_upgrade"]))


def test_roi_matches_reference(df, derived):
    ref = df.apply(lambda r: pd.Series(hcp_roi(r), index=["u", "c", "n", "r"]), axis=1)
    assert np.allclose(ref["u"].to_numpy(float), derived["_roi_uplift"], equal_nan=True)
    assert np.allclose(ref["c"].to_numpy(float), derived["_roi_cost"])
    assert np.allclose(ref["n"].to_numpy(float), derived["_roi_net"], equal_nan=True)
    assert np.allclose(ref["r"].to_numpy(float), derived["_roi_ratio"], equal_nan=True)


def test_churn_bounded(derived):
    assert (derived["_churn_risk"] >= 0).all() and (derived["_churn_risk"] <= 1).all()


def test_seeded_helpers_deterministic():
    assert _last_call_days_ago(1234567890) == _last_call_days_ago(1234567890)
    assert 3 <= _last_call_days_ago(1234567890) <= 90
    assert _prior_growth(1234567890) == _prior_growth(1234567890)


def test_momentum_label_boundaries():
    assert momentum_label(0.2)[0] == "Accelerating"
    assert momentum_label(0.05)[0] == "Gaining"
    assert momentum_label(0.0)[0] == "Stable"
    assert momentum_label(-0.05)[0] == "Slowing"
    assert momentum_label(-0.5)[0] == "Declining"


def test_cadence():
    kol = {"opinion_leader_payments": 5000, "segment": "High Value"}
    assert cadence_days(kol) == 21
    assert cadence_label(kol) == "Every 3 weeks"
    hv = {"opinion_leader_payments": 0, "segment": "High Value"}
    assert cadence_days(hv) == 28
    unknown = {"opinion_leader_payments": 0, "segment": "???"}
    assert cadence_days(unknown) == 180


def test_hcp_roi_values():
    uplift, cost, net, ratio = hcp_roi({"fills_2022": 1000, "segment": "Growth"}, calls=3)
    assert uplift == 1000 * 0.40 * 45
    assert cost == 3 * 180
    assert net == uplift - cost
    assert ratio == round(uplift / cost, 1)


def test_state_full():
    assert state_full("tx") == "Texas"
    assert state_full("TX") == "Texas"
    assert state_full("ZZ") == "ZZ"


def sql_mirror_momentum_churn(df):
    """Pandas mirror of the SQL expressions in db.py (_SIM_COLS).

    Guards the Python→SQL translation: decimal.Decimal arithmetic stands in
    for Postgres numeric, NULL semantics for NaN yoy, NULLIF/COALESCE for the
    decile 0→5 mapping.
    """
    from decimal import Decimal, ROUND_HALF_UP

    yoy = pd.to_numeric(df["yoy_growth_pct"], errors="coerce")
    gd = pd.to_numeric(df["growth_decile"], errors="coerce").fillna(5).replace(0, 5)
    vd = pd.to_numeric(df["volume_decile"], errors="coerce").fillna(5).replace(0, 5)
    kol = pd.to_numeric(df["opinion_leader_payments"], errors="coerce").fillna(0) > 0
    days = df["_sim_days_ago"]
    prior = df["_sim_prior_growth"]

    momentum = [
        float(Decimal(repr(y / 100.0 - p)).quantize(Decimal("0.0001"), ROUND_HALF_UP))
        if pd.notna(y) else np.nan
        for y, p in zip(yoy, prior)
    ]
    churn = []
    for y, g, v, k, d in zip(yoy, gd, vd, kol, days):
        r = Decimal(0)
        if pd.notna(y):                # SQL: NULL comparison never matches
            if y < 0:   r += Decimal("0.35")
            elif y < 5: r += Decimal("0.15")
        if g <= 5:      r += Decimal("0.25")
        if g <= 3:      r += Decimal("0.15")
        if d - 1 > 60:  r += Decimal("0.20")
        if d - 1 > 90:  r += Decimal("0.10")
        if k:           r += Decimal("-0.20")
        if v >= 9:      r += Decimal("-0.10")
        churn.append(float(min(max(r, Decimal(0)), Decimal(1))))
    return np.array(momentum), np.array(churn)


def test_sql_translation_matches_python_rule(df, derived):
    sql_m, sql_c = sql_mirror_momentum_churn(df)
    assert np.allclose(sql_m, derived["_momentum"], equal_nan=True, atol=5e-5)
    assert np.allclose(sql_c, derived["_churn_risk"])


def test_db_provided_columns_pass_through(df):
    with_db = df.copy()
    with_db["_momentum"], with_db["_churn_risk"] = sql_mirror_momentum_churn(df)
    out = derive_analytics_columns(with_db)
    assert np.allclose(out["_momentum"], with_db["_momentum"], equal_nan=True)
    assert np.allclose(out["_churn_risk"], with_db["_churn_risk"])
