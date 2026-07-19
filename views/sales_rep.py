"""Sales Rep dedicated view: today's priorities + rep tabs. Ends with st.stop()."""
import pandas as pd
import plotly.express as px
import streamlit as st
from datetime import datetime, timedelta
from constants import CALL_CADENCE_DAYS, CHART_LAYOUT, SEG_BG, SEG_COLORS, state_full
from analytics import call_due_status, recommended_action, sim_last_call


def render(ctx):
    df, filt, role, st_val, sp_val, kol_only = ctx.df, ctx.filt, ctx.role, ctx.st_val, ctx.sp_val, ctx.kol_only
    # ── TODAY'S PRIORITIES (Sales Rep only — tactical field view) ─────────────────
    if role == "Sales Rep":
     st.markdown("<div style='height:1rem'></div>", unsafe_allow_html=True)
     st.markdown('<div class="sec">Today\'s Top 5 — Highest Priority Diabetes Prescribers to Contact</div>',
                 unsafe_allow_html=True)

     if len(filt) == 0:
         st.info("No HCPs match your current filters.")
     else:
         top5 = filt.head(5)
         cols = st.columns(5)
         for i, (col, (_, row)) in enumerate(zip(cols, top5.iterrows())):
            seg    = row.get("segment", "Deprioritise")
            sc_    = SEG_COLORS.get(seg, "#8E8E93")
            sc_bg  = SEG_BG.get(seg, "#F5F5F7")
            name   = f"Dr {row.get('last_name','')}, {str(row.get('first_name',''))[:1]}."
            spec   = str(row.get("specialty",""))[:28]
            loc    = f"{str(row.get('city','')).title()}, {state_full(row.get('state',''))}"
            score    = float(row.get("targeting_score", 0))
            ml_score = float(row.get("ml_targeting_score", 0))
            action   = recommended_action(row)
            kol_mk   = " ⭐" if float(row.get("opinion_leader_payments", 0) or 0) > 0 else ""
            yoy_v    = row.get("yoy_growth_pct", None)
            yoy_s    = (f"+{yoy_v:.0f}% YoY" if yoy_v >= 0 else f"{yoy_v:.0f}% YoY") if pd.notna(yoy_v) else ""

            with col:
                st.html(f"""
                <div style="background:#FFFFFF;border-radius:14px;padding:14px 16px;
                            height:100%;
                            box-shadow:0 1px 3px rgba(0,0,0,0.05);
                            border:1px solid rgba(0,0,0,0.05);border-top:2px solid {sc_}">
                  <div style="font-size:0.6rem;font-weight:700;color:#8E8E93;
                              text-transform:uppercase;letter-spacing:0.1em;margin-bottom:8px">
                    Priority #{i+1}
                  </div>
                  <div style="font-size:0.9rem;font-weight:700;color:#1D1D1F;line-height:1.2">
                    {name}{kol_mk}
                  </div>
                  <div style="font-size:0.72rem;color:#6E6E73;margin-top:3px">{spec}</div>
                  <div style="font-size:0.68rem;color:#8E8E93;margin-top:1px">{loc}</div>
                  <div style="display:flex;gap:5px;margin:10px 0 8px;flex-wrap:wrap">
                    <span style="background:{sc_bg};color:{sc_};padding:2px 9px;border-radius:980px;
                                 font-size:0.63rem;font-weight:700">{seg}</span>
                    <span style="background:#E3EEFB;color:#003DA5;padding:2px 9px;border-radius:980px;
                                 font-size:0.63rem;font-weight:700">ML {ml_score:.3f}</span>
                    <span style="background:#F5F5F7;color:#6E6E73;padding:2px 9px;border-radius:980px;
                                 font-size:0.63rem">Rule {score:.3f}</span>
                    {f'<span style="background:#F5F5F7;color:#6E6E73;padding:2px 9px;border-radius:980px;font-size:0.63rem">{yoy_s}</span>' if yoy_s else ''}
                  </div>
                  <div style="font-size:0.72rem;color:#003DA5;font-weight:600;
                              margin-top:4px;line-height:1.4">
                    &#8594; {action}
                  </div>
                </div>
                """)

    st.markdown("<div style='height:0.5rem'></div>", unsafe_allow_html=True)

    # ── TABS ───────────────────────────────────────────────────────────────────────
    # ── SALES REP — dedicated view, no outer tabs ─────────────────────────────────
    if role == "Sales Rep":
        # ── Session state for call logging ────────────────────────────────────
        if "called_npis" not in st.session_state:
            st.session_state.called_npis = set()

        # ── Base pool ─────────────────────────────────────────────────────────
        _rep_base = df[df["state"] == st_val].copy() if st_val else df.copy()
        if sp_val:   _rep_base = _rep_base[_rep_base["specialty"] == sp_val]
        if kol_only: _rep_base = _rep_base[_rep_base["opinion_leader_payments"] > 0]
        rep_filt = _rep_base.sort_values("targeting_score", ascending=False).reset_index(drop=True)

        now   = datetime.now()
        today = now.date()
        terr  = state_full(st_val) if st_val else "All States"

        # ── Helper: human priority label ──────────────────────────────────────
        def priority_label(score):
            if score >= 0.72: return ("Priority 1", "#003DA5", "#EBF5FF")
            if score >= 0.50: return ("Priority 2", "#B45309", "#FFFBEB")
            return ("Priority 3", "#6E6E73", "#F5F5F7")

        # ── Helper: pre-call briefing from Rx pattern ─────────────────────────
        def precall_brief(row):
            seg    = row.get("segment","")
            growth = float(row.get("yoy_growth_pct", 0) or 0)
            fills  = int(row.get("fills_2022", 0) or 0)
            vd     = int(row.get("volume_decile", 0) or 0)
            gd     = int(row.get("growth_decile", 0) or 0)
            kol    = float(row.get("opinion_leader_payments", 0) or 0)
            spec   = str(row.get("specialty","")).lower()

            if kol > 0:
                return (f"KOL with ${kol:,.0f} in speaker / advisory fees. "
                        "Open with programme invitation or upcoming advisory board. "
                        "Reinforce scientific partnership — do not lead with product pitch.")
            if seg == "High Value":
                if growth > 10:
                    return (f"High-volume prescriber with {growth:+.0f}% YoY growth — actively expanding. "
                            "Defend current Rx share. Probe for any competitive detailing. "
                            "Reinforce outcomes data and patient convenience advantages.")
                elif growth < -5:
                    return (f"High-volume prescriber but volume declining {growth:.0f}% YoY — at risk. "
                            "Identify the reason: formulary change, competitive switch, or patient mix shift. "
                            "Priority: restore confidence, offer clinical support resources.")
                else:
                    return (f"Established high-value prescriber, stable volume ({fills:,} fills). "
                            "Relationship maintenance visit. Bring updated payer coverage data "
                            "and check for any patient access issues.")
            if seg == "Growth":
                return (f"Growing prescriber — {growth:+.0f}% YoY, {fills:,} fills. "
                        "Still in the early-adoption phase. Lead with GLP-1 cardiovascular "
                        "outcomes and SGLT2 renal benefit data. Ask about current patient "
                        "referral pathway for T2D intensification.")
            if seg == "Maintenance":
                return (f"Reliable mid-tier prescriber ({fills:,} fills, flat growth). "
                        "Quick relationship touch — 10 min max. Leave updated samples "
                        "and check formulary tier status. Watch for growth signals.")
            return ("Introductory visit. Establish relationship, understand their T2D "
                    "patient profile and current prescribing preference before pitching.")

        # ── Territory header ──────────────────────────────────────────────────
        calls_logged = len(st.session_state.called_npis)
        hv_n   = int((rep_filt["segment"]=="High Value").sum())
        gr_n   = int((rep_filt["segment"]=="Growth").sum())
        ov_n   = sum(1 for _,r in rep_filt.head(200).iterrows() if call_due_status(r)[0]=="Overdue")
        due_n  = sum(1 for _,r in rep_filt.head(200).iterrows() if call_due_status(r)[0]=="Due Soon")

        st.html(f"""
        <div style="background:#FFFFFF;border-radius:16px;padding:1.1rem 1.5rem;
                    margin-bottom:1rem;box-shadow:0 1px 4px rgba(0,0,0,0.05);
                    border:1px solid rgba(0,0,0,0.04)">
          <div style="font-size:0.62rem;font-weight:700;color:#003DA5;text-transform:uppercase;
                      letter-spacing:0.12em;margin-bottom:0.4rem">
            Sales Rep · {terr} Territory · {now.strftime("%A, %-d %B %Y")}
          </div>
          <div style="display:flex;gap:2.5rem;flex-wrap:wrap">
            <div><div style="font-size:1.6rem;font-weight:800;color:#1D1D1F;letter-spacing:-0.03em">{len(rep_filt):,}</div>
              <div style="font-size:0.68rem;color:#6E6E73">Territory HCPs</div></div>
            <div><div style="font-size:1.6rem;font-weight:800;color:#003DA5;letter-spacing:-0.03em">{hv_n:,}</div>
              <div style="font-size:0.68rem;color:#6E6E73">High Value</div></div>
            <div><div style="font-size:1.6rem;font-weight:800;color:#34C759;letter-spacing:-0.03em">{gr_n:,}</div>
              <div style="font-size:0.68rem;color:#6E6E73">Growth</div></div>
            <div><div style="font-size:1.6rem;font-weight:800;color:#FF3B30;letter-spacing:-0.03em">{ov_n:,}</div>
              <div style="font-size:0.68rem;color:#6E6E73">Overdue Calls</div></div>
            <div><div style="font-size:1.6rem;font-weight:800;color:#FF9500;letter-spacing:-0.03em">{due_n:,}</div>
              <div style="font-size:0.68rem;color:#6E6E73">Due Soon</div></div>
            <div><div style="font-size:1.6rem;font-weight:800;color:#1A7A40;letter-spacing:-0.03em">{calls_logged}</div>
              <div style="font-size:0.68rem;color:#6E6E73">Logged Today</div></div>
          </div>
        </div>
        """)

        rep_tab1, rep_tab2, rep_tab3 = st.tabs(["Today's Calls", "My HCPs", "My Stats"])

        # ══════════════════════════════════════════════════════════════════════
        # TAB A — TODAY'S CALLS + OPPORTUNITIES
        # ══════════════════════════════════════════════════════════════════════
        with rep_tab1:

            # ── Today's call plan ─────────────────────────────────────────────
            hv_calls  = rep_filt[rep_filt["segment"]=="High Value"].head(3)
            gr_calls  = rep_filt[rep_filt["segment"]=="Growth"].head(3)
            if len(gr_calls) < 2:
                gr_calls = pd.concat([
                    gr_calls,
                    rep_filt[rep_filt["segment"]=="Maintenance"].head(2 - len(gr_calls))
                ]).reset_index(drop=True)
            kol_call = rep_filt[rep_filt["opinion_leader_payments"]>0].head(1)
            if len(kol_call)==0:
                kol_call = rep_filt[rep_filt["segment"]=="Maintenance"].head(1)
            total_today = len(hv_calls) + len(gr_calls) + len(kol_call)

            # ── Alert: HV HCPs with zero visits this month ───────────────────────
            mo_start     = now.replace(day=1)
            hv_pool_al   = rep_filt[rep_filt["segment"]=="High Value"].head(80)
            hv_zero_mo   = hv_pool_al[~hv_pool_al["npi"].apply(
                lambda n: sim_last_call(n) >= mo_start)]
            if len(hv_zero_mo) > 0:
                names_str = ", ".join(
                    f"Dr {r['last_name']}" for _,r in hv_zero_mo.head(3).iterrows()
                ) + (f" +{len(hv_zero_mo)-3} more" if len(hv_zero_mo)>3 else "")
                st.html(f"""
                <div style="background:#FEF2F2;border-radius:12px;padding:12px 16px;
                            margin-bottom:1rem;border-left:4px solid #FF3B30">
                  <div style="font-size:0.72rem;font-weight:700;color:#C0392B">
                    {len(hv_zero_mo)} High Value HCPs not visited this month
                  </div>
                  <div style="font-size:0.7rem;color:#6E6E73;margin-top:3px">
                    {names_str} — schedule before month end to protect Rx share.
                  </div>
                </div>""")

            st.markdown(f'<div class="sec">Today\'s Call Plan &nbsp;·&nbsp; {total_today} visits · route ordered by city</div>',
                        unsafe_allow_html=True)

            # Build full day list in route order (group by city to minimise driving)
            all_today = pd.concat([hv_calls, gr_calls, kol_call]).drop_duplicates(subset="npi")
            all_today = all_today.sort_values("city").reset_index(drop=True)

            for stop_i, (_, row) in enumerate(all_today.iterrows()):
                npi        = str(row.get("npi",""))
                seg        = row.get("segment","")
                sc_c       = SEG_COLORS.get(seg,"#8E8E93")
                sc_bg      = SEG_BG.get(seg,"#F5F5F7")
                status, detail, st_c, st_bg = call_due_status(row)
                p_label, p_color, p_bg = priority_label(float(row.get("targeting_score",0)))
                ml_sc      = float(row.get("ml_targeting_score", 0))
                brief      = precall_brief(row)
                kol_flag   = "  ·  KOL" if row.get("opinion_leader_payments",0)>0 else ""
                already    = npi in st.session_state.called_npis
                card_bg    = "#F0FDF4" if already else "#FFFFFF"
                done_badge = ('<span style="background:#EDFBF1;color:#1A7A40;padding:2px 9px;'
                             'border-radius:980px;font-size:0.63rem;font-weight:700">Called</span>'
                             if already else "")

                left, right = st.columns([5, 1])
                with left:
                    st.html(f"""
                    <div style="background:{card_bg};border-radius:14px;padding:14px 16px;
                                border-left:4px solid {p_color};
                                box-shadow:0 2px 8px rgba(0,0,0,0.05);margin-bottom:4px">
                      <div style="display:flex;align-items:center;gap:8px;margin-bottom:4px">
                        <span style="font-size:0.62rem;font-weight:700;color:#8E8E93">
                          STOP {stop_i+1}
                        </span>
                        <span style="background:{p_bg};color:{p_color};padding:2px 9px;
                          border-radius:980px;font-size:0.63rem;font-weight:700">{p_label}</span>
                        <span style="background:{sc_bg};color:{sc_c};padding:2px 9px;
                          border-radius:980px;font-size:0.63rem;font-weight:700">{seg}</span>
                        <span style="background:#E3EEFB;color:#003DA5;padding:2px 9px;
                          border-radius:980px;font-size:0.63rem;font-weight:700">ML {ml_sc:.3f}</span>
                        {done_badge}
                      </div>
                      <div style="font-size:0.92rem;font-weight:700;color:#1D1D1F">
                        Dr {row.get("last_name","")}, {str(row.get("first_name",""))[:1]}.
                        <span style="font-weight:400;color:#8E8E93;font-size:0.75rem">
                          {row.get("credential","") or ""}{kol_flag}
                        </span>
                      </div>
                      <div style="font-size:0.72rem;color:#6E6E73;margin-top:2px">
                        {str(row.get("specialty",""))[:35]} &nbsp;·&nbsp;
                        {str(row.get("city","")).title()}, {row.get("state","")}
                        &nbsp;·&nbsp; <span style="color:{st_c};font-weight:600">{status} — {detail}</span>
                      </div>
                      <div style="margin-top:10px;padding:9px 12px;background:#F5F7FF;
                                  border-radius:9px;font-size:0.72rem;color:#374151;line-height:1.6">
                        <span style="font-weight:700;color:#003DA5">Pre-call brief: </span>{brief}
                      </div>
                    </div>""")
                with right:
                    btn_label = "Called" if already else "Mark Called"
                    if st.button(btn_label, key=f"call_{npi}_{stop_i}",
                                 disabled=already,
                                 use_container_width=True):
                        st.session_state.called_npis.add(npi)
                        st.rerun()

            st.markdown("---")

            # ── Opportunities: Growth HCPs not contacted in 30+ days ──────────
            st.markdown('<div class="sec">Opportunities — Growth HCPs Not Contacted in 30+ Days</div>',
                        unsafe_allow_html=True)
            st.html("""<div style="font-size:0.74rem;color:#6E6E73;margin-bottom:0.8rem">
              These HCPs show strong prescribing growth but haven't been visited recently.
              They are the highest-conversion targets in your territory right now.
            </div>""")

            opps = rep_filt[rep_filt["segment"]=="Growth"].copy()
            opps["_days_since"] = opps["npi"].apply(
                lambda n: (now - sim_last_call(n)).days)
            opps = opps[opps["_days_since"] >= 30].sort_values(
                ["_days_since","targeting_score"], ascending=[False,False]).head(6)

            if len(opps) > 0:
                o_cols = st.columns(min(3, len(opps)))
                for i, (_, row) in enumerate(opps.iterrows()):
                    days_since = int(row["_days_since"])
                    urgency    = "#FF3B30" if days_since > 60 else "#FF9500"
                    p_label, p_color, p_bg = priority_label(float(row.get("targeting_score",0)))
                    with o_cols[i % 3]:
                        st.html(f"""
                        <div style="background:#FFFFFF;border-radius:14px;padding:13px 15px;
                                    border-left:4px solid {urgency};
                                    box-shadow:0 2px 8px rgba(0,0,0,0.06);margin-bottom:10px">
                          <div style="font-size:0.88rem;font-weight:700;color:#1D1D1F">
                            Dr {row.get("last_name","")}, {str(row.get("first_name",""))[:1]}.
                          </div>
                          <div style="font-size:0.7rem;color:#6E6E73">
                            {str(row.get("specialty",""))[:30]} · {str(row.get("city","")).title()}
                          </div>
                          <div style="margin:8px 0;font-size:0.72rem;font-weight:700;color:{urgency}">
                            {days_since} days since last visit
                          </div>
                          <div style="font-size:0.7rem;color:#003DA5;font-weight:600">
                            → {recommended_action(row)}
                          </div>
                          <div style="font-size:0.63rem;color:#8E8E93;margin-top:3px">
                            Growth segment · {p_label}
                          </div>
                        </div>""")
            else:
                st.success("All Growth HCPs contacted within the last 30 days.")

        # ══════════════════════════════════════════════════════════════════════
        # TAB B — MY HCPs (full territory list + inline profile)
        # ══════════════════════════════════════════════════════════════════════
        with rep_tab2:
            st.markdown('<div class="sec">My Territory HCPs — ' + terr + '</div>',
                        unsafe_allow_html=True)

            # Filter controls
            fc1, fc2, fc3 = st.columns([2,2,1])
            with fc1:
                search_q = st.text_input("Search by name", placeholder="e.g. Smith", label_visibility="collapsed")
            with fc2:
                seg_filter = st.multiselect("Segment", ["High Value","Growth","Maintenance","Deprioritise"],
                                            default=["High Value","Growth","Maintenance"],
                                            label_visibility="collapsed")
            with fc3:
                show_kol = st.checkbox("KOL only", value=False)

            hcp_view = rep_filt.copy()
            if search_q:
                hcp_view = hcp_view[
                    hcp_view["last_name"].str.contains(search_q, case=False, na=False) |
                    hcp_view["first_name"].str.contains(search_q, case=False, na=False)
                ]
            if seg_filter:
                hcp_view = hcp_view[hcp_view["segment"].isin(seg_filter)]
            if show_kol:
                hcp_view = hcp_view[hcp_view["opinion_leader_payments"]>0]

            hcp_view["_status"]   = hcp_view.apply(lambda r: call_due_status(r)[0], axis=1)
            hcp_view["_days"]     = hcp_view["npi"].apply(lambda n: (now - sim_last_call(n)).days)
            hcp_view["_action"]   = hcp_view.apply(recommended_action, axis=1)
            hcp_view["_priority"] = hcp_view["targeting_score"].apply(
                lambda s: priority_label(float(s))[0])
            hcp_view["_called"]   = hcp_view["npi"].apply(
                lambda n: "Yes" if str(n) in st.session_state.called_npis else "—")

            disp = hcp_view[["last_name","first_name","specialty","city","segment",
                              "_priority","_status","_days","_called","_action"]].copy().head(100)
            disp.columns = ["Last","First","Specialty","City","Segment",
                            "Priority","Call Status","Days Since Visit","Called Today","Next Action"]
            disp.index = range(1, len(disp)+1)
            st.dataframe(disp, use_container_width=True, hide_index=False)

            st.html(f"<div style='font-size:0.68rem;color:#8E8E93;margin-top:4px'>"
                    f"Showing {len(disp)} of {len(hcp_view):,} HCPs in territory</div>")

            # Inline HCP profile
            st.markdown('<div class="sec">HCP Profile — click to explore</div>',
                        unsafe_allow_html=True)
            hcp_options = hcp_view.apply(
                lambda r: f"Dr {r['last_name']}, {str(r['first_name'])[:1]}. — {r['specialty']} · {str(r['city']).title()}",
                axis=1).tolist()
            sel_idx = st.selectbox("Select an HCP", range(len(hcp_options)),
                                   format_func=lambda i: hcp_options[i],
                                   label_visibility="collapsed") if hcp_options else None

            if sel_idx is not None:
                pr = hcp_view.iloc[sel_idx]
                seg      = pr.get("segment","")
                sc_c     = SEG_COLORS.get(seg,"#8E8E93")
                sc_bg    = SEG_BG.get(seg,"#F5F5F7")
                status, detail, st_c, st_bg = call_due_status(pr)
                p_label, p_color, p_bg = priority_label(float(pr.get("targeting_score",0)))
                fills    = int(pr.get("fills_2022",0) or 0)
                growth   = float(pr.get("yoy_growth_pct",0) or 0)
                pay      = float(pr.get("total_payment_usd",0) or 0)
                op       = float(pr.get("opinion_leader_payments",0) or 0)
                brief    = precall_brief(pr)
                days_ago = int((now - sim_last_call(pr.get("npi",0))).days)
                npi_str  = str(pr.get("npi",""))
                called   = npi_str in st.session_state.called_npis

                # Card + pre-call brief
                st.html(f"""
                <div style="background:#FFFFFF;border-radius:14px;padding:16px 18px;
                            border-left:4px solid {p_color};
                            box-shadow:0 2px 8px rgba(0,0,0,0.06);margin-bottom:10px">
                  <div style="display:flex;align-items:center;gap:8px;margin-bottom:6px">
                    <span style="background:{p_bg};color:{p_color};padding:2px 9px;
                      border-radius:980px;font-size:0.63rem;font-weight:700">{p_label}</span>
                    <span style="background:{sc_bg};color:{sc_c};padding:2px 9px;
                      border-radius:980px;font-size:0.63rem;font-weight:700">{seg}</span>
                    <span style="background:{st_bg};color:{st_c};padding:2px 9px;
                      border-radius:980px;font-size:0.63rem;font-weight:700">{status} — {detail}</span>
                    {"<span style='background:#FFF8ED;color:#CC7700;padding:2px 9px;border-radius:980px;font-size:0.63rem;font-weight:700'>KOL</span>" if op>0 else ""}
                  </div>
                  <div style="font-size:1rem;font-weight:700;color:#1D1D1F">
                    Dr {pr.get("last_name","")}, {str(pr.get("first_name",""))[:1]}.
                    {pr.get("credential","") or ""}
                  </div>
                  <div style="font-size:0.73rem;color:#6E6E73;margin:3px 0 10px">
                    {pr.get("specialty","")} &nbsp;·&nbsp;
                    {str(pr.get("city","")).title()}, {pr.get("state","")}
                    &nbsp;·&nbsp; Last visit: {days_ago} days ago
                  </div>
                  <div style="display:grid;grid-template-columns:1fr 1fr 1fr;gap:10px;margin-bottom:12px">
                    <div style="background:#F5F7FF;border-radius:9px;padding:10px 12px">
                      <div style="font-size:0.62rem;color:#8E8E93;font-weight:600;
                                  text-transform:uppercase;letter-spacing:0.08em">Prescriptions</div>
                      <div style="font-size:1rem;font-weight:800;color:#1D1D1F;margin-top:2px">
                        {fills:,}
                      </div>
                      <div style="font-size:0.65rem;color:{'#34C759' if growth>0 else '#FF3B30'};font-weight:600">
                        {growth:+.1f}% vs last year
                      </div>
                    </div>
                    <div style="background:#F5F7FF;border-radius:9px;padding:10px 12px">
                      <div style="font-size:0.62rem;color:#8E8E93;font-weight:600;
                                  text-transform:uppercase;letter-spacing:0.08em">KOL Engagement</div>
                      <div style="font-size:1rem;font-weight:800;color:#1D1D1F;margin-top:2px">
                        ${pay:,.0f}
                      </div>
                      <div style="font-size:0.65rem;color:#8E8E93">
                        {"Active KOL — speaker / advisory" if op>0 else "No engagement history"}
                      </div>
                    </div>
                    <div style="background:#F5F7FF;border-radius:9px;padding:10px 12px">
                      <div style="font-size:0.62rem;color:#8E8E93;font-weight:600;
                                  text-transform:uppercase;letter-spacing:0.08em">Next Action</div>
                      <div style="font-size:0.78rem;font-weight:700;color:#003DA5;margin-top:4px;
                                  line-height:1.4">
                        {recommended_action(pr)}
                      </div>
                    </div>
                  </div>
                  <div style="padding:10px 14px;background:#F0F4FF;border-radius:9px;
                              font-size:0.73rem;color:#374151;line-height:1.65">
                    <span style="font-weight:700;color:#003DA5">Pre-call brief: </span>{brief}
                  </div>
                </div>""")

                if not called:
                    if st.button("Mark as Called", key=f"profile_call_{npi_str}",
                                 use_container_width=False):
                        st.session_state.called_npis.add(npi_str)
                        st.rerun()
                else:
                    st.success("Called today — logged.")

                p3 = None  # suppress unused reference below
                with st.expander("Full engagement history"):
                    pay = float(pr.get("total_payment_usd",0) or 0)
                    op  = float(pr.get("opinion_leader_payments",0) or 0)
                    pc  = int(pr.get("payment_count",0) or 0)
                    st.html(f"""
                    <div style="background:#FFFFFF;border-radius:14px;padding:16px;
                                box-shadow:0 2px 8px rgba(0,0,0,0.06)">
                      <div style="display:flex;flex-direction:column;gap:8px">
                        <div style="display:flex;justify-content:space-between">
                          <span style="font-size:0.73rem;color:#374151">Total Industry Payments</span>
                          <span style="font-size:0.73rem;font-weight:700;color:#1D1D1F">${pay:,.0f}</span>
                        </div>
                        <div style="display:flex;justify-content:space-between">
                          <span style="font-size:0.73rem;color:#374151">Speaker / Advisory Fees</span>
                          <span style="font-size:0.73rem;font-weight:700;color:#1D1D1F">${op:,.0f}</span>
                        </div>
                        <div style="display:flex;justify-content:space-between">
                          <span style="font-size:0.73rem;color:#374151">Payment Events</span>
                          <span style="font-size:0.73rem;font-weight:700;color:#1D1D1F">{pc}</span>
                        </div>
                        <div style="display:flex;justify-content:space-between">
                          <span style="font-size:0.73rem;color:#374151">Last Visit</span>
                          <span style="font-size:0.73rem;font-weight:700;color:#1D1D1F">
                            {int((now - sim_last_call(pr.get("npi",0))).days)} days ago
                          </span>
                        </div>
                        <div style="display:flex;justify-content:space-between">
                          <span style="font-size:0.73rem;color:#374151">Next Visit Due</span>
                          <span style="font-size:0.73rem;font-weight:700;color:{st_c}">
                            {detail}
                          </span>
                        </div>
                      </div>
                    </div>""")

        # ══════════════════════════════════════════════════════════════════════
        # TAB C — MY STATS (Monthly + Quarterly)
        # ══════════════════════════════════════════════════════════════════════
        with rep_tab3:

            # ── Shared calculations ────────────────────────────────────────────
            sample     = rep_filt.head(300)
            month_start = now.replace(day=1)
            q          = (now.month - 1) // 3
            q_start    = now.replace(month=q*3+1, day=1)
            days_in_mo = (now.replace(month=now.month%12+1, day=1) - timedelta(days=1)).day
            days_left  = days_in_mo - now.day

            def _days_in_window(npi, since_date):
                last = sim_last_call(npi)
                return last >= since_date

            mo_contacted = sum(1 for _,r in sample.iterrows()
                               if _days_in_window(r.get("npi",0), month_start))
            q_contacted  = sum(1 for _,r in sample.iterrows()
                               if _days_in_window(r.get("npi",0), q_start))
            mo_target    = min(len(sample), 80)   # ~80 unique HCPs/month target
            q_target     = min(len(sample), 220)
            mo_pct       = min(100, round(mo_contacted / max(mo_target,1) * 100))
            q_pct        = min(100, round(q_contacted  / max(q_target,1)  * 100))

            # HV with zero visits this quarter — biggest risk flag
            hv_pool    = rep_filt[rep_filt["segment"]=="High Value"].head(100)
            hv_zero_q  = hv_pool[~hv_pool["npi"].apply(lambda n: _days_in_window(n, q_start))]

            # ── Monthly section ────────────────────────────────────────────────
            st.markdown(f'<div class="sec">Monthly Performance — {now.strftime("%B %Y")}</div>',
                        unsafe_allow_html=True)

            m1, m2, m3, m4, m5 = st.columns(5)
            m1.metric("HCPs Contacted", f"{mo_contacted:,}", f"of {mo_target} target")
            m2.metric("Coverage", f"{mo_pct}%",
                      delta=f"{'On track' if mo_pct>=70 else 'Behind pace'}")
            m3.metric("Days Remaining", str(days_left))
            m4.metric("Calls Still Needed", str(max(0, mo_target - mo_contacted)))
            m5.metric("Overdue HCPs", str(ov_n))

            # Segment coverage bar chart
            seg_cov = []
            for sn, cad in CALL_CADENCE_DAYS.items():
                sd = rep_filt[rep_filt["segment"]==sn]
                if not len(sd): continue
                ct = sum(1 for _,r in sd.head(150).iterrows()
                         if (now - sim_last_call(r.get("npi",0))).days <= cad)
                seg_cov.append({"Segment": sn,
                                "Coverage %": round(ct / min(len(sd),150) * 100),
                                "Target": 85})
            if seg_cov:
                sc_df = pd.DataFrame(seg_cov)
                fig_mo = px.bar(sc_df, x="Coverage %", y="Segment", orientation="h",
                                color="Segment", color_discrete_map=SEG_COLORS,
                                text="Coverage %",
                                labels={"Coverage %":"Coverage %","Segment":""})
                fig_mo.update_traces(texttemplate="%{text}%", textposition="outside")
                fig_mo.add_vline(x=85, line_dash="dot", line_color="#8E8E93",
                                 annotation_text="85% target", annotation_position="top right")
                fig_mo.update_layout(**CHART_LAYOUT, height=200, showlegend=False,
                                     margin=dict(t=5,b=5,l=5,r=70),
                                     xaxis=dict(range=[0,115],gridcolor="#F5F5F7"),
                                     yaxis=dict(autorange="reversed",gridcolor="#F5F5F7"))
                st.plotly_chart(fig_mo, use_container_width=True)

            st.markdown("---")

            # ── Quarterly section ──────────────────────────────────────────────
            q_names = ["Q1","Q2","Q3","Q4"]
            st.markdown(f'<div class="sec">Quarterly Review — {q_names[q]} {now.year}</div>',
                        unsafe_allow_html=True)

            q1, q2, q3, q4 = st.columns(4)
            q1.metric("HCPs Contacted QTD", f"{q_contacted:,}", f"of {q_target} target")
            q2.metric("QTD Coverage",        f"{q_pct}%")
            q3.metric("High Value HCPs",     f"{hv_n:,}")
            q4.metric("HV Not Visited QTD",  f"{len(hv_zero_q):,}",
                      delta="-" if len(hv_zero_q)>0 else "All covered",
                      delta_color="inverse")

            # Risk flag: HV HCPs with zero QTD visits
            if len(hv_zero_q) > 0:
                st.html(f"""
                <div style="background:#FEF2F2;border-radius:12px;padding:12px 16px;
                            margin:10px 0;border-left:3px solid #FF3B30">
                  <div style="font-size:0.72rem;font-weight:700;color:#C0392B;margin-bottom:4px">
                    {len(hv_zero_q)} High Value HCPs not visited this quarter — schedule immediately
                  </div>
                  <div style="font-size:0.7rem;color:#6E6E73">
                    These are your highest-priority accounts. Missing them this quarter
                    risks losing Rx share to competitors.
                  </div>
                </div>""")
                risk_disp = hv_zero_q[["last_name","first_name","specialty","city",
                                        "targeting_score","fills_2022"]].copy().head(10)
                risk_disp["city"] = risk_disp["city"].apply(lambda x: str(x).title())
                risk_disp.columns = ["Last","First","Specialty","City","Score","2022 Fills"]
                risk_disp["Score"] = risk_disp["Score"].apply(lambda x: f"{x:.3f}")
                risk_disp["2022 Fills"] = risk_disp["2022 Fills"].apply(lambda x: f"{int(x):,}")
                risk_disp.index = range(1, len(risk_disp)+1)
                st.dataframe(risk_disp, use_container_width=True, hide_index=False)
            else:
                st.success("All High Value HCPs visited this quarter.")

    # ══════════════════════════════════════════════════════════════════════════
    # AREA MANAGER — Weekly · Monthly · Quarterly (1 region)
    # ══════════════════════════════════════════════════════════════════════════
        st.stop()


