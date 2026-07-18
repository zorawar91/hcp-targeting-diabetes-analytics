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
