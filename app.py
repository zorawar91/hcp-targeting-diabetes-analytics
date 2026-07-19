"""
HCP Targeting & Commercial Intelligence — Diabetes Portfolio
Commercial Intelligence Platform
Stack: Python · PostgreSQL · Streamlit · Plotly
Run:  python3 -m streamlit run app.py
"""
import streamlit as st
import warnings
warnings.filterwarnings("ignore")


# ── PAGE CONFIG ────────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="HCP Analytics | Diabetes",
    page_icon="🎯",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ── PROJECT MODULES ────────────────────────────────────────────────────────────
from constants import (
    state_full, US_REGIONS,
    ROLES,
)
from analytics import (
    train_ml_targeting_model, compute_seeded_sim_columns, derive_analytics_columns,
)
from db import load_hcp, load_drug_trends
from styles import APP_CSS

# ── CSS ────────────────────────────────────────────────────────────────────────
st.markdown(APP_CSS, unsafe_allow_html=True)

# ── PERSONA ROLE STATE ─────────────────────────────────────────────────────────
if "persona_role" not in st.session_state:
    st.session_state.persona_role = None

with st.spinner("Loading data…"):
    df      = load_hcp()
    drug_df = load_drug_trends()

with st.spinner("Training ML scoring model…"):
    _df_sig = (len(df), int(df['npi'].iloc[0]) if len(df) else 0)
    _ml_scores, ml_importances, ml_r2 = train_ml_targeting_model(_df_sig, df)
    df['ml_targeting_score'] = _ml_scores
    if '_sim_days_ago' not in df.columns:
        # DB without the sql/05_sim_columns.sql backfill — compute in Python
        df['_sim_days_ago'], df['_sim_prior_growth'] = \
            compute_seeded_sim_columns(_df_sig, df['npi'])

# ── ROLE PICKER (shown on first visit before dashboard) ───────────────────────
if st.session_state.persona_role is None:
    st.markdown("""
    <div style='text-align:center;padding:3rem 0 2rem'>
      <div style='font-size:0.75rem;font-weight:700;color:#003DA5;text-transform:uppercase;
                  letter-spacing:0.15em;margin-bottom:0.6rem'>HCP Targeting & Commercial Intelligence</div>
      <div style='font-size:2rem;font-weight:700;color:#001F5B;letter-spacing:-0.03em;margin-bottom:0.4rem'>
        Select your role to continue
      </div>
      <div style='font-size:0.9rem;color:#4B6A96'>
        Your view, filters and planning horizons will be tailored to your role
      </div>
    </div>""", unsafe_allow_html=True)

    c1, c2, c3, c4 = st.columns(4, gap="medium")
    for col, (role, meta) in zip([c1,c2,c3,c4], ROLES.items()):
        with col:
            st.html(f"""
            <div style='background:#FFFFFF;border-radius:16px;padding:2rem 1.4rem 1rem;
                        text-align:center;border:1.5px solid #C8DCFF;
                        box-shadow:0 2px 12px rgba(0,31,91,0.07);height:200px;
                        display:flex;flex-direction:column;align-items:center;justify-content:center;gap:8px'>
              <div style='font-size:2.4rem'>{meta["icon"]}</div>
              <div style='font-size:1rem;font-weight:700;color:#001F5B'>{role}</div>
              <div style='font-size:0.67rem;font-weight:700;color:#003DA5;text-transform:uppercase;
                          letter-spacing:0.08em'>{meta["scope"]}</div>
              <div style='font-size:0.74rem;color:#4B6A96;line-height:1.45;margin-top:4px'>{meta["desc"]}</div>
            </div>""")
            if st.button(f"Continue as {role}", key=f"pick_{role}", use_container_width=True):
                st.session_state.persona_role = role
                st.rerun()
    st.stop()

role = st.session_state.persona_role

# ── SIDEBAR ────────────────────────────────────────────────────────────────────
with st.sidebar:
    rmeta = ROLES[role]
    st.markdown(f"""
    <div style='padding:1.2rem 0.4rem 0.8rem'>
      <div style='font-size:0.58rem;font-weight:600;color:#8E8E93;text-transform:uppercase;
                  letter-spacing:0.12em;margin-bottom:0.5rem'>Viewing as</div>
      <div style='display:flex;align-items:center;gap:10px'>
        <div>
          <div style='font-size:0.95rem;font-weight:600;color:#F5F5F7;line-height:1.1'>{role}</div>
          <div style='font-size:0.62rem;color:#8E8E93;margin-top:2px'>{rmeta["scope"]}</div>
        </div>
      </div>
    </div>""", unsafe_allow_html=True)
    if st.button("↩ Change Role", use_container_width=True, key="change_role"):
        st.session_state.persona_role = None
        st.rerun()
    st.markdown("---")

    # ── Geographic filters — scoped by role ──────────────────────────────────
    state_abbrevs = sorted(df["state"].dropna().unique().tolist())

    if role == "Sales Rep":
        # Hard-assigned territory — Texas (active pharma market, ~8,200 HCPs)
        st_val = "TX"
        sel_regions, region_states = [], []
        st.markdown("""
        <div style='background:rgba(255,255,255,0.06);border-radius:10px;padding:10px 14px;margin-bottom:0.5rem;border:1px solid rgba(255,255,255,0.08)'>
          <div style='font-size:0.58rem;font-weight:600;color:#8E8E93;text-transform:uppercase;
                      letter-spacing:0.1em;margin-bottom:4px'>Assigned Territory</div>
          <div style='font-size:0.88rem;font-weight:600;color:#F5F5F7'>Texas (TX)</div>
          <div style='font-size:0.62rem;color:#8E8E93;margin-top:2px'>
            Southwest Region · Territory TX-4821
          </div>
        </div>""", unsafe_allow_html=True)

    elif role == "Area Manager":
        # Hard-assigned to Texas — same territory as the Sales Rep they manage
        st_val = "TX"
        sel_regions, region_states = ["Southwest"], US_REGIONS["Southwest"]
        st.markdown("""
        <div style='background:rgba(255,255,255,0.06);border-radius:10px;padding:10px 14px;margin-bottom:0.5rem;border:1px solid rgba(255,255,255,0.08)'>
          <div style='font-size:0.58rem;font-weight:600;color:#8E8E93;text-transform:uppercase;
                      letter-spacing:0.1em;margin-bottom:4px'>Assigned Area</div>
          <div style='font-size:0.88rem;font-weight:600;color:#F5F5F7'>Texas (TX)</div>
          <div style='font-size:0.62rem;color:#8E8E93;margin-top:2px'>
            Southwest Region · Managing Sales Rep territory TX-4821
          </div>
        </div>""", unsafe_allow_html=True)

    elif role == "Regional Manager":
        # Hard-assigned to Southwest region — no toggle
        sel_regions  = ["Southwest"]
        region_states = US_REGIONS["Southwest"]   # AZ, NM, OK, TX
        st_val = None
        st.markdown(f"""
        <div style='background:rgba(255,255,255,0.06);border-radius:10px;padding:10px 14px;margin-bottom:0.5rem;border:1px solid rgba(255,255,255,0.08)'>
          <div style='font-size:0.58rem;font-weight:600;color:#8E8E93;text-transform:uppercase;
                      letter-spacing:0.1em;margin-bottom:4px'>Assigned Region</div>
          <div style='font-size:0.88rem;font-weight:600;color:#F5F5F7'>Southwest</div>
          <div style='font-size:0.62rem;color:#8E8E93;margin-top:2px'>
            {" · ".join(US_REGIONS["Southwest"])} · 4 states
          </div>
        </div>""", unsafe_allow_html=True)

    else:  # Head of Sales — national + optional deep dive
        sel_regions   = list(US_REGIONS.keys())
        region_states = []
        st_val        = None
        st.markdown("""
        <div style='background:rgba(255,255,255,0.06);border-radius:10px;padding:10px 14px;margin-bottom:0.5rem;border:1px solid rgba(255,255,255,0.08)'>
          <div style='font-size:0.58rem;font-weight:600;color:#8E8E93;text-transform:uppercase;
                      letter-spacing:0.1em;margin-bottom:4px'>Scope</div>
          <div style='font-size:0.88rem;font-weight:600;color:#F5F5F7'>National</div>
          <div style='font-size:0.62rem;color:#8E8E93;margin-top:2px'>All 5 regions · 50 states</div>
        </div>""", unsafe_allow_html=True)
        with st.expander("Deep Dive (optional)"):
            dive = st.selectbox("Drill into:", ["National (no filter)", "Region", "State"],
                                key="hos_dive", label_visibility="collapsed")
            if dive == "Region":
                dive_reg  = st.selectbox("Select Region:", list(US_REGIONS.keys()), key="hos_reg")
                sel_regions   = [dive_reg]
                region_states = US_REGIONS[dive_reg]
            elif dive == "State":
                hos_st_opts = [f"{state_full(s)} ({s})" for s in state_abbrevs]
                hos_st_sel  = st.selectbox("Select State:", hos_st_opts, key="hos_state")
                st_val        = hos_st_sel.split("(")[-1].rstrip(")")
                sel_regions   = []
                region_states = []

    # ── Territory / City filter (Sales Rep only) ──────────────────────────────
    city_val = None
    if role == "Sales Rep" and st_val:
        # Hard-assign to Houston — largest HCP market in Texas
        # Find the stored city name for Houston (CMS data may vary in casing)
        tx_cities = df[df["state"] == st_val]["city"].dropna()
        houston_match = [c for c in tx_cities.unique() if str(c).upper() == "HOUSTON"]
        rep_city_raw = houston_match[0] if houston_match else (
            df[df["state"] == st_val][df["segment"] == "High Value"]["city"].value_counts().index[0]
            if len(df[(df["state"] == st_val) & (df["segment"] == "High Value")]) > 0
            else tx_cities.value_counts().index[0]
        )
        city_val = rep_city_raw
        city_display = str(rep_city_raw).title()
        import hashlib
        tc = int(hashlib.md5(f"{st_val}{rep_city_raw}".encode()).hexdigest(),16) % 9000 + 1000
        st.markdown(f"""
        <div style='background:rgba(255,255,255,0.06);border-radius:10px;padding:10px 14px;margin-bottom:0.5rem;border:1px solid rgba(255,255,255,0.08)'>
          <div style='font-size:0.58rem;font-weight:600;color:#8E8E93;text-transform:uppercase;
                      letter-spacing:0.1em;margin-bottom:4px'>Assigned City Territory</div>
          <div style='font-size:0.88rem;font-weight:600;color:#F5F5F7'>{city_display}, TX</div>
          <div style='font-size:0.62rem;color:#8E8E93;margin-top:2px'>
            Territory Code: TX-{tc}
          </div>
        </div>""", unsafe_allow_html=True)
    elif role not in ("Sales Rep",):
        pass  # state handled above

    # Sort diabetes-core specialties to the top, others alphabetically below
    CORE_DIABETES_SPECS = [
        "Internal Medicine","Family Medicine","Endocrinology",
        "Cardiology","Nephrology","General Practice",
        "Geriatric Medicine","Preventive Medicine","Obstetrics & Gynecology",
        "Pediatrics","Nurse Practitioner","Physician Assistant",
    ]
    all_specs = sorted(df["specialty"].dropna().unique().tolist())
    top = [s for s in CORE_DIABETES_SPECS if s in all_specs]
    rest = [s for s in all_specs if s not in top]
    specs  = ["All Prescribing Specialties"] + top + (["─────────────"] if rest else []) + rest
    sel_sp = st.selectbox("Specialty", specs)
    sp_val = None if sel_sp in ("All Prescribing Specialties", "─────────────") else sel_sp
    st.markdown("""
    <div style='font-size:0.61rem;color:#7B9AC0;line-height:1.55;margin-top:-6px;padding:6px 2px 4px'>
      All specialties shown have active diabetes Rx volume in CMS Medicare Part D data.
      Cardiologists prescribe SGLT-2s for CV benefit; nephrologists prescribe for DKD;
      internists & GPs handle the majority of T2D volume.
    </div>""", unsafe_allow_html=True)

    seg_sel = st.multiselect("Segment",
        ["High Value","Growth","Maintenance","Deprioritise"],
        default=["High Value","Growth","Maintenance"])

    min_sc   = st.slider("Min Score", 0.0, 1.0, 0.5, 0.01)
    kol_only = st.toggle("KOL / Speaker Only", value=False)

    st.markdown("---")

    with st.expander("Score Methodology — ML Active"):
        # Build feature importance rows dynamically from trained model
        _imp_rows = "".join([
            f"<div style='display:flex;justify-content:space-between;margin-bottom:3px'>"
            f"<span style='color:#D1E8FF;font-size:0.65rem'>{feat}</span>"
            f"<span style='color:#A8C4E8;font-size:0.65rem;font-weight:700'>{pct:.1f}%</span>"
            f"</div>"
            f"<div style='background:#0A2860;border-radius:3px;height:4px;margin-bottom:6px'>"
            f"<div style='background:#4A90D9;width:{min(pct*2,100):.0f}%;height:4px;border-radius:3px'></div>"
            f"</div>"
            for feat, pct in sorted(ml_importances.items(), key=lambda x: -x[1])
        ])
        st.markdown(f"""
        <div style='font-size:0.72rem;color:#F5F5F7;line-height:1.7'>
          <div style='display:flex;align-items:center;gap:6px;margin-bottom:0.6rem'>
            <span style='background:#1A7A40;color:#FFFFFF;padding:2px 8px;border-radius:980px;
                         font-size:0.62rem;font-weight:700;letter-spacing:0.05em'>ML ACTIVE</span>
            <span style='font-weight:700;color:#FFFFFF;font-size:0.72rem'>GBR Scoring Model</span>
          </div>
          <div style='color:#8E8E93;font-size:0.66rem;margin-bottom:0.7rem;line-height:1.5'>
            Gradient Boosting Regressor trained to predict 2022 Rx volume from
            prior-year data + context signals. Normalised 0–1 as
            <strong style='color:#D1E8FF'>ML Score</strong>.
          </div>
          <div style='background:#0A2860;border-radius:8px;padding:8px 10px;margin-bottom:0.6rem'>
            <div style='color:#AEAEB2;font-size:0.62rem;font-weight:700;
                        text-transform:uppercase;letter-spacing:0.08em;margin-bottom:4px'>
              Model Stats
            </div>
            <div style='display:flex;justify-content:space-between'>
              <span style='color:#8E8E93;font-size:0.64rem'>Training R²</span>
              <span style='color:#34C759;font-weight:700;font-size:0.64rem'>{ml_r2:.3f}</span>
            </div>
            <div style='display:flex;justify-content:space-between'>
              <span style='color:#8E8E93;font-size:0.64rem'>Estimators</span>
              <span style='color:#D1E8FF;font-size:0.64rem'>150 trees · depth 3</span>
            </div>
            <div style='display:flex;justify-content:space-between'>
              <span style='color:#8E8E93;font-size:0.64rem'>Training rows</span>
              <span style='color:#D1E8FF;font-size:0.64rem'>~{len(df):,} HCPs</span>
            </div>
          </div>
          <div style='color:#AEAEB2;font-size:0.62rem;font-weight:700;
                      text-transform:uppercase;letter-spacing:0.08em;margin-bottom:6px'>
            Feature Importance
          </div>
          {_imp_rows}
          <div style='border-top:1px solid #0A3278;padding-top:0.5rem;margin-top:0.3rem'>
            <div style='color:#AEAEB2;font-size:0.62rem;font-weight:700;
                        text-transform:uppercase;letter-spacing:0.08em;margin-bottom:4px'>
              Rule Score (DB — for reference)
            </div>
            <div style='background:#0A2860;border-radius:6px;padding:7px 10px;
                        font-family:monospace;font-size:0.64rem;color:#8E8E93'>
              Vol×0.40 + Growth×0.40 + Pay×0.20
            </div>
          </div>
        </div>
        """, unsafe_allow_html=True)

    st.markdown("---")
    st.markdown("""
    <div style='font-size:0.66rem;color:#636366;line-height:2;padding:0.1rem 0'>
      <div style='color:#8E8E93;font-size:0.59rem;font-weight:700;text-transform:uppercase;
                  letter-spacing:0.1em;margin-bottom:0.3rem'>Data Sources</div>
      CMS Medicare Part D 2021–22<br>
      CMS Open Payments 2021–22<br>
      NPPES NPI Registry 2026
      <div style='color:#8E8E93;font-size:0.59rem;font-weight:700;text-transform:uppercase;
                  letter-spacing:0.1em;margin:0.75rem 0 0.3rem'>Pipeline</div>
      83M+ rows · PostgreSQL<br>
      227,455 HCPs scored
    </div>""", unsafe_allow_html=True)

# ── FILTER ─────────────────────────────────────────────────────────────────────
filt = df.copy()
# Geographic scope by role
if region_states:
    filt = filt[filt["state"].isin(region_states)]
if st_val:
    filt = filt[filt["state"] == st_val]
if city_val:
    filt = filt[filt["city"] == city_val]
if sp_val:   filt = filt[filt["specialty"] == sp_val]
if seg_sel:  filt = filt[filt["segment"].isin(seg_sel)]
filt = filt[filt["targeting_score"] >= min_sc]
if kol_only: filt = filt[filt["opinion_leader_payments"] > 0]
filt = filt.sort_values("targeting_score", ascending=False).reset_index(drop=True)

# ── DERIVED ANALYTICS COLUMNS ──────────────────────────────────────────────────
if len(filt) > 0:
    for _col, _vals in derive_analytics_columns(filt).items():
        filt[_col] = _vals


# ── VIEW DISPATCH ──────────────────────────────────────────────────────────────
from types import SimpleNamespace
from views import common as v_common, sales_rep as v_sales_rep, \
    action_cards as v_action_cards, main_tabs as v_main_tabs, \
    planner as v_planner, advanced_tabs as v_advanced_tabs

ctx = SimpleNamespace(
    df=df, filt=filt, drug_df=drug_df, role=role, rmeta=rmeta,
    st_val=st_val, city_val=city_val, sp_val=sp_val, kol_only=kol_only,
    sel_regions=sel_regions, region_states=region_states,
)

v_common.render(ctx)        # hero, KPI strip, segment legend, alert cards
v_sales_rep.render(ctx)     # Sales Rep only — renders its view then st.stop()s
v_action_cards.render(ctx)  # AM / RM / HOS top-10 action cards

# ── OUTER TABS ─────────────────────────────────────────────────────────────────
_planner_label = {
    "Area Manager":     "Area Planner",
    "Regional Manager": "Regional View",
    "Head of Sales":    "Executive View",
}.get(role, "Rep Planner")

tab6, tab1, tab2, tab3, tab4, tab5, tab7, tab8, tab9 = st.tabs([
    _planner_label,
    "Call List",
    "Market Intelligence",
    "Territory Map",
    "Opinion Leaders",
    "HCP Profile",
    "Predictive Analytics",
    "ROI Engine",
    "Influence Network",
])


ctx.tab1, ctx.tab2, ctx.tab3, ctx.tab4, ctx.tab5 = tab1, tab2, tab3, tab4, tab5
ctx.tab6, ctx.tab7, ctx.tab8, ctx.tab9 = tab6, tab7, tab8, tab9

v_main_tabs.render(ctx)      # tabs 1-5: calls, market, territory, KOLs, profile
v_planner.render(ctx)        # tab 6: role-aware planner
v_advanced_tabs.render(ctx)  # tabs 7-9: predictive, ROI, network

# ── FOOTER ─────────────────────────────────────────────────────────────────────
st.markdown("---")
st.markdown("""
<div style='text-align:center;color:#8E8E93;font-size:0.72rem;padding:0.5rem 0'>
  Built by <strong style='color:#1D1D1F'>Zoraawar Nandwal</strong> &nbsp;·&nbsp;
  Python · PostgreSQL · Streamlit · Plotly &nbsp;·&nbsp;
  CMS Medicare Part D + Open Payments 2021–2022 &nbsp;·&nbsp;
  <a href='https://github.com/zorawarsinghnandwal/hcp-targeting-diabetes-analytics'
     style='color:#003DA5;text-decoration:none;font-weight:500'>GitHub →</a>
</div>
""", unsafe_allow_html=True)
