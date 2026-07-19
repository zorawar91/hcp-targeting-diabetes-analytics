"""Shared header: hero card, KPI strip, segment legend, alert cards."""
import numpy as np
import streamlit as st
from datetime import datetime
from constants import state_full


def render(ctx):
    filt, st_val, sel_regions, city_val, sp_val, role, rmeta = ctx.filt, ctx.st_val, ctx.sel_regions, ctx.city_val, ctx.sp_val, ctx.role, ctx.rmeta
    # ── HERO ───────────────────────────────────────────────────────────────────────
    terr_state = state_full(st_val) if st_val else ("·".join(sel_regions) if sel_regions else "National")
    terr_city  = f" · {str(city_val).title()}" if city_val else ""
    terr_spec  = sp_val or "All Specialties"
    st.markdown(f"""
    <div style='background:#FFFFFF;border-radius:16px;padding:1.3rem 1.8rem;
                margin-bottom:1rem;box-shadow:0 1px 3px rgba(0,0,0,0.05);
                border:1px solid rgba(0,0,0,0.04)'>
      <div style='display:flex;align-items:center;gap:0.85rem'>
        <div style='width:40px;height:40px;background:#003DA5;border-radius:10px;
                    display:flex;align-items:center;justify-content:center;
                    font-size:1.2rem;flex-shrink:0'>🎯</div>
        <div style='flex:1'>
          <div style='font-size:1.3rem;font-weight:700;color:#001F5B;
                      letter-spacing:-0.02em;line-height:1.1'>
            HCP Targeting &amp; Commercial Intelligence — Diabetes Portfolio
          </div>
          <div style='font-size:0.78rem;color:#4B6A96;margin-top:3px'>
            {terr_state}{terr_city} &nbsp;·&nbsp; {terr_spec} &nbsp;·&nbsp; {datetime.now().strftime('%d %B %Y')}
          </div>
        </div>
        <div style='text-align:right;flex-shrink:0'>
          <div style='font-size:0.6rem;font-weight:700;color:#7B9AC0;text-transform:uppercase;
                      letter-spacing:0.1em'>Role</div>
          <div style='font-size:0.88rem;font-weight:700;color:#003DA5;margin-top:2px'>
            {rmeta["icon"]} {role}
          </div>
        </div>
      </div>
    </div>""", unsafe_allow_html=True)

    # ── KPIs ───────────────────────────────────────────────────────────────────────
    sc     = filt["segment"].value_counts()
    hv_n   = sc.get("High Value",  0)
    gr_n   = sc.get("Growth",      0)
    avg_s  = filt["targeting_score"].mean()
    kols_n = (filt["opinion_leader_payments"] > 0).sum()

    k1, k2, k3, k4, k5 = st.columns(5)
    k1.metric("Diabetes Prescribers",   f"{len(filt):,}")
    k2.metric("🔴 High Value",          f"{hv_n:,}")
    k3.metric("🟢 Growth Opportunity",  f"{gr_n:,}")
    k4.metric("Avg Targeting Score",    f"{avg_s:.3f}" if len(filt) > 0 and not np.isnan(avg_s) else "—")
    k5.metric("⭐ KOLs / Speakers",     f"{kols_n:,}")

    # ── SEGMENT LEGEND + DATA FRESHNESS ───────────────────────────────────────────
    st.html("""
    <div style="display:flex;align-items:center;justify-content:space-between;
                flex-wrap:wrap;gap:8px;margin:0.6rem 0 0.2rem">
      <div style="display:flex;gap:8px;flex-wrap:wrap;align-items:center">
        <span style="font-size:0.62rem;font-weight:700;color:#8E8E93;
                     text-transform:uppercase;letter-spacing:0.08em;margin-right:4px">
          Segment Key
        </span>
        <span style="background:#FFF0EF;color:#CC2200;padding:3px 11px;border-radius:980px;
                     font-size:0.65rem;font-weight:700;border:1px solid #FFCDD9">
          🔴 High Value — Vol ≥ D8 &amp; Growth ≥ D8
        </span>
        <span style="background:#EDFBF1;color:#1A7A35;padding:3px 11px;border-radius:980px;
                     font-size:0.65rem;font-weight:700;border:1px solid #C3F2D0">
          🟢 Growth — Growth ≥ D8, Vol &lt; D8
        </span>
        <span style="background:#FFF8ED;color:#CC7700;padding:3px 11px;border-radius:980px;
                     font-size:0.65rem;font-weight:700;border:1px solid #FFE4B2">
          🟠 Maintenance — Vol ≥ D8, Growth &lt; D8
        </span>
        <span style="background:#F5F5F7;color:#6E6E73;padding:3px 11px;border-radius:980px;
                     font-size:0.65rem;font-weight:600;border:1px solid #E5E5EA">
          ⚫ Deprioritise — below D8 on both
        </span>
      </div>
      <div style="font-size:0.62rem;color:#6E6E73;white-space:nowrap">
        📅 Data: CMS Medicare Part D 2021–2022 · Open Payments 2022 · NPPES NPI Registry
      </div>
    </div>
    """)

    # ── ALERT CARDS ───────────────────────────────────────────────────────────────
    at_risk = filt[
        (filt["segment"] == "High Value") &
        (filt["yoy_growth_pct"].notna()) &
        (filt["yoy_growth_pct"] < 0)
    ].head(3)

    breakthrough = filt[
        (filt["segment"] == "Growth") &
        (filt["volume_decile"] >= 7)
    ].head(3)

    # ── Segment pulse for fallback card ───────────────────────────────────────────
    _seg_vc   = filt["segment"].value_counts()
    _hv_n     = _seg_vc.get("High Value",   0)
    _gr_n     = _seg_vc.get("Growth",       0)
    _ma_n     = _seg_vc.get("Maintenance",  0)
    _dp_n     = _seg_vc.get("Deprioritise", 0)
    _total_n  = max(len(filt), 1)
    _top_spec = filt["specialty"].value_counts().index[0] if len(filt) > 0 else "—"
    _top_spec_n = filt["specialty"].value_counts().iloc[0] if len(filt) > 0 else 0
    _kol_n    = int((filt["opinion_leader_payments"] > 0).sum())

    # ── Build card inner content separately, render in one flex row ───────────────
    if len(at_risk) > 0:
        _at_risk_names = ", ".join(f"Dr {r['last_name']}" for _, r in at_risk.iterrows())
        _left_bg    = "#FFF0EF"
        _left_border= "#FF3B30"
        _left_shadow= ""
        _left_inner = f"""
          <div style="font-size:0.65rem;font-weight:700;color:#FF3B30;
                      text-transform:uppercase;letter-spacing:0.1em">
            ⚠️ At Risk — High Value HCPs with Declining Rx
          </div>
          <div style="font-size:0.88rem;font-weight:700;color:#1D1D1F;margin-top:5px">
            {len(at_risk)} High Value prescribers showing negative YoY growth
          </div>
          <div style="font-size:0.75rem;color:#6E6E73;margin-top:3px">
            {_at_risk_names} — defend Rx share before competitors move in
          </div>"""
    else:
        _left_bg    = "#FFFFFF"
        _left_border= "#003DA5"
        _left_shadow= "box-shadow:0 1px 6px rgba(0,31,91,0.07);"
        _left_inner = f"""
          <div style="font-size:0.65rem;font-weight:700;color:#003DA5;
                      text-transform:uppercase;letter-spacing:0.1em;margin-bottom:8px">
            📊 Territory Segment Pulse
          </div>
          <div style="display:flex;gap:14px;align-items:center;flex-wrap:wrap">
            <div style="text-align:center">
              <div style="font-size:1.3rem;font-weight:700;color:#FF3B30">{_hv_n:,}</div>
              <div style="font-size:0.6rem;color:#8E8E93;font-weight:600;text-transform:uppercase">High Value</div>
            </div>
            <div style="text-align:center">
              <div style="font-size:1.3rem;font-weight:700;color:#34C759">{_gr_n:,}</div>
              <div style="font-size:0.6rem;color:#8E8E93;font-weight:600;text-transform:uppercase">Growth</div>
            </div>
            <div style="text-align:center">
              <div style="font-size:1.3rem;font-weight:700;color:#FF9500">{_ma_n:,}</div>
              <div style="font-size:0.6rem;color:#8E8E93;font-weight:600;text-transform:uppercase">Maintenance</div>
            </div>
            <div style="text-align:center">
              <div style="font-size:1.3rem;font-weight:700;color:#8E8E93">{_dp_n:,}</div>
              <div style="font-size:0.6rem;color:#8E8E93;font-weight:600;text-transform:uppercase">Deprioritise</div>
            </div>
            <div style="border-left:1px solid #E5E5EA;padding-left:14px">
              <div style="font-size:0.72rem;color:#4B6A96;line-height:1.6">
                Top specialty: <strong style="color:#001F5B">{_top_spec}</strong>
                ({_top_spec_n:,} HCPs)<br>
                ⭐ <strong style="color:#001F5B">{_kol_n}</strong> KOLs / Speakers in view
              </div>
            </div>
          </div>"""

    if len(breakthrough) > 0:
        _bt_names    = ", ".join(f"Dr {r['last_name']}" for _, r in breakthrough.iterrows())
        _right_bg    = "#EDFBF1"
        _right_border= "#34C759"
        _right_shadow= ""
        _right_inner = f"""
          <div style="font-size:0.65rem;font-weight:700;color:#1A7A35;
                      text-transform:uppercase;letter-spacing:0.1em">
            🚀 About to Break Through — Growth HCPs near Vol D8
          </div>
          <div style="font-size:0.88rem;font-weight:700;color:#1D1D1F;margin-top:5px">
            {len(breakthrough)} Growth HCPs at Vol D7 — one push from High Value
          </div>
          <div style="font-size:0.75rem;color:#6E6E73;margin-top:3px">
            {_bt_names} — prioritise now to convert segment
          </div>"""
    else:
        _actionable  = _hv_n + _gr_n
        _pct         = round(100 * _actionable / _total_n)
        _right_bg    = "#FFFFFF"
        _right_border= "#34C759"
        _right_shadow= "box-shadow:0 1px 6px rgba(0,31,91,0.07);"
        _right_inner = f"""
          <div style="font-size:0.65rem;font-weight:700;color:#1A7A35;
                      text-transform:uppercase;letter-spacing:0.1em;margin-bottom:5px">
            ✅ Territory Coverage — Actionable HCPs
          </div>
          <div style="font-size:0.88rem;font-weight:700;color:#1D1D1F;margin-top:5px">
            {_actionable:,} of {_total_n:,} HCPs ({_pct}%) are High Value or Growth
          </div>
          <div style="font-size:0.75rem;color:#6E6E73;margin-top:3px">
            {_hv_n:,} to defend · {_gr_n:,} to convert — no breakthrough candidates near D8 yet
          </div>"""

    # Single st.html() flex row — both cards always stretch to the same height
    st.html(f"""
    <div style="display:flex;gap:10px;align-items:stretch;margin-bottom:0.5rem">
      <div style="flex:1;border-radius:12px;padding:1rem 1.2rem;
                  border-top:2px solid {_left_border};background:#FFFFFF;
                  box-shadow:0 1px 3px rgba(0,0,0,0.05);border:1px solid rgba(0,0,0,0.05);
                  border-top:2px solid {_left_border}">
        {_left_inner}
      </div>
      <div style="flex:1;border-radius:12px;padding:1rem 1.2rem;
                  border-top:2px solid {_right_border};background:#FFFFFF;
                  box-shadow:0 1px 3px rgba(0,0,0,0.05);border:1px solid rgba(0,0,0,0.05);
                  border-top:2px solid {_right_border}">
        {_right_inner}
      </div>
    </div>
    """)


    ctx.terr_state = terr_state
