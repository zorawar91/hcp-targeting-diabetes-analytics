"""Outer tab 6: role-aware planner (Area / Regional / Executive)."""
import pandas as pd
import plotly.express as px
import streamlit as st
from datetime import datetime
from constants import CDC_T2D_PREV, CHART_LAYOUT, REV_PER_FILL, SEG_COLORS, US_REGIONS, state_full
from analytics import call_due_status, sim_last_call


def render(ctx):
    df, drug_df, role, tab6 = ctx.df, ctx.drug_df, ctx.role, ctx.tab6
    # ──────────────────────────────────────────────────────────────────────────────
    # TAB 6 — REP PLANNER (role-aware)
    # ──────────────────────────────────────────────────────────────────────────────

    # US regions for Area / Regional views
    with tab6:

        # ══════════════════════════════════════════════════════════════════════════
        # AREA / REGIONAL / HOS PLANNER (Sales Rep handled above with st.stop())
        # ══════════════════════════════════════════════════════════════════════════
        if role == "Area Manager":
            # ── Hard-assigned: Texas territory ────────────────────────────────────
            am_state = "TX"
            am_filt  = df[df["state"] == am_state].copy().sort_values("targeting_score", ascending=False)
            now_am   = datetime.now()

            # ── Helper: priority label (no analyst score shown) ───────────────────
            def am_priority_label(score):
                if score >= 0.72: return ("Priority 1", "#003DA5", "#EBF5FF")
                if score >= 0.50: return ("Priority 2", "#B45309", "#FFFBEB")
                return ("Priority 3", "#6E6E73", "#F5F5F7")

            # ── Helper: pre-call brief for AM personal accounts ───────────────────
            def am_precall_brief(row):
                seg    = row.get("segment", "")
                growth = float(row.get("yoy_growth_pct", 0) or 0)
                fills  = int(row.get("fills_2022", 0) or 0)
                kol    = float(row.get("opinion_leader_payments", 0) or 0)
                parts  = []
                if kol > 0:
                    parts.append(f"KOL — ${kol:,.0f} in advisory/speaker payments. Lead with partnership language, not a product pitch.")
                if seg == "High Value":
                    parts.append(f"Top prescriber ({fills:,} fills). Protect the relationship — confirm access frequency and ask about patient management gaps.")
                elif seg == "Growth":
                    parts.append(f"Rising prescriber (+{growth:.1f}% YoY). Reinforce momentum and discuss broadening patient criteria.")
                elif seg == "Maintenance":
                    parts.append(f"Established volume ({fills:,} fills) but growth flat. Explore what would shift additional patients to your brand.")
                if growth < -5 and seg == "High Value":
                    parts.append(f"Declining trend ({growth:.1f}% YoY) — priority intervention. Understand root cause before this call.")
                if not parts:
                    parts.append("Confirm prescribing preferences and leave materials on new patient support programs.")
                return " ".join(parts)

            # ── Simulated rep assignments (NPI mod 5) ─────────────────────────────
            _REP_NAMES = {0: "A. Smith", 1: "J. Johnson", 2: "K. Williams", 3: "M. Brown", 4: "L. Davis"}
            am_filt = am_filt.copy()
            am_filt["_rep"] = am_filt["npi"].apply(lambda n: _REP_NAMES[int(n) % 5])

            # ── 4 focused tabs ────────────────────────────────────────────────────
            am_t1, am_t2, am_t3, am_t4 = st.tabs(["My Team", "Territory Gaps", "Strategic Accounts", "Territory Health"])

            # ══════════════════════════════════════════════════════════════════════
            # TAB 1 — MY TEAM: rep-by-rep performance scorecard
            # ══════════════════════════════════════════════════════════════════════
            with am_t1:
                st.markdown('<div class="sec">Team Performance — Texas</div>', unsafe_allow_html=True)

                team_rows = []
                for rep_name in _REP_NAMES.values():
                    rep_df = am_filt[am_filt["_rep"] == rep_name]
                    if not len(rep_df): continue
                    hv_df        = rep_df[rep_df["segment"] == "High Value"]
                    called_30d   = sum(1 for _, r in rep_df.head(150).iterrows()
                                       if (now_am - sim_last_call(r.get("npi", 0))).days <= 30)
                    hv_covered   = sum(1 for _, r in hv_df.head(50).iterrows()
                                       if (now_am - sim_last_call(r.get("npi", 0))).days <= 28)
                    overdue      = sum(1 for _, r in rep_df.head(100).iterrows()
                                       if call_due_status(r)[0] == "Overdue")
                    cov_pct      = round(called_30d / max(len(rep_df), 1) * 100)
                    hv_cov_pct   = round(hv_covered / max(len(hv_df), 1) * 100)
                    status_text  = "On Track" if cov_pct >= 80 else ("At Risk" if cov_pct >= 60 else "Behind")
                    status_icon  = "✓" if cov_pct >= 80 else ("⚠" if cov_pct >= 60 else "✕")
                    team_rows.append({
                        "rep": rep_name, "hcps": len(rep_df), "hv": len(hv_df),
                        "calls": called_30d, "cov": cov_pct, "hv_cov": hv_cov_pct,
                        "overdue": overdue, "status": status_text, "icon": status_icon,
                    })

                for row in sorted(team_rows, key=lambda x: x["cov"]):
                    cov = row["cov"]
                    bg  = "#F0FFF4" if cov >= 80 else ("#FFFBEB" if cov >= 60 else "#FFF5F5")
                    bd  = "#34C759" if cov >= 80 else ("#FF9500" if cov >= 60 else "#FF3B30")
                    tc  = "#1A7F38" if cov >= 80 else ("#92400E" if cov >= 60 else "#C62828")
                    st.markdown(f"""
                    <div style="border:1px solid {bd};border-radius:10px;padding:14px 18px;
                                margin-bottom:10px;background:{bg};">
                      <div style="display:flex;justify-content:space-between;align-items:center;">
                        <span style="font-weight:600;font-size:15px;color:#1D1D1F;">{row['rep']}</span>
                        <span style="font-size:13px;font-weight:600;color:{tc};">{row['icon']} {row['status']}</span>
                      </div>
                      <div style="display:flex;gap:28px;margin-top:8px;font-size:13px;color:#3C3C43;">
                        <span><b>{row['calls']}</b> calls this month</span>
                        <span><b>{row['cov']}%</b> coverage</span>
                        <span><b>{row['hv_cov']}%</b> HV coverage</span>
                        <span><b>{row['hv']}</b> HV accounts</span>
                        <span style="color:#FF3B30;"><b>{row['overdue']}</b> overdue</span>
                      </div>
                    </div>""", unsafe_allow_html=True)

                # Coverage bar chart
                if team_rows:
                    team_chart_df = pd.DataFrame(
                        [{"Rep": r["rep"], "Coverage %": r["cov"]} for r in team_rows]
                    ).sort_values("Coverage %")
                    fig_team = px.bar(team_chart_df, x="Rep", y="Coverage %",
                                      color="Coverage %",
                                      color_continuous_scale=["#FF3B30", "#FF9500", "#34C759"],
                                      text="Coverage %",
                                      labels={"Rep": "", "Coverage %": "Coverage %"})
                    fig_team.update_traces(texttemplate="%{text:.0f}%", textposition="outside")
                    fig_team.add_hline(y=85, line_dash="dot", line_color="#8E8E93",
                                       annotation_text="85% target", annotation_position="top right")
                    fig_team.update_layout(**CHART_LAYOUT, height=260, coloraxis_showscale=False,
                                           margin=dict(t=10, b=5, l=5, r=20),
                                           yaxis=dict(range=[0, 110], gridcolor="#F5F5F7"),
                                           xaxis=dict(gridcolor="#F5F5F7"))
                    st.plotly_chart(fig_team, use_container_width=True)

            # ══════════════════════════════════════════════════════════════════════
            # TAB 2 — TERRITORY GAPS: uncovered priority accounts
            # ══════════════════════════════════════════════════════════════════════
            with am_t2:
                st.markdown('<div class="sec">Uncovered Priority Accounts — Texas</div>', unsafe_allow_html=True)

                gap_rows = []
                for _, r in am_filt.head(300).iterrows():
                    status_g, detail_g, _, _ = call_due_status(r)
                    days_since = (now_am - sim_last_call(r.get("npi", 0))).days
                    if status_g == "Overdue" or days_since > 30:
                        plbl, _, _ = am_priority_label(r.get("targeting_score", 0))
                        gap_rows.append({
                            "_score":         r.get("targeting_score", 0),
                            "Rep":            r.get("_rep", ""),
                            "Last":           r.get("last_name", ""),
                            "First":          r.get("first_name", ""),
                            "Specialty":      r.get("specialty", ""),
                            "City":           r.get("city", ""),
                            "Segment":        r.get("segment", ""),
                            "Priority":       plbl,
                            "Days Since Call": days_since,
                            "Status":         detail_g,
                        })

                if gap_rows:
                    gap_df = pd.DataFrame(gap_rows).sort_values("_score", ascending=False)

                    g1, g2, g3 = st.columns(3)
                    g1.metric("Uncovered HCPs", f"{len(gap_df):,}")
                    g2.metric("Priority 1 at Risk", f"{(gap_df['Priority']=='Priority 1').sum():,}")
                    g3.metric("Avg Days Dark", f"{round(gap_df['Days Since Call'].mean())}d")

                    disp_gap = gap_df[["Rep","Last","First","Specialty","City","Segment","Priority","Days Since Call","Status"]].copy()
                    disp_gap.index = range(1, len(disp_gap)+1)
                    st.dataframe(disp_gap, use_container_width=True, hide_index=False)

                    st.markdown("""<div style="background:#FFF5F5;border:1px solid #FFCDD2;border-radius:8px;
                                padding:12px 16px;margin-top:8px;font-size:13px;color:#C62828;">
                                Priority 1 accounts going dark risk competitive switching.
                                Reassign or personally visit the highest-value accounts above.
                                </div>""", unsafe_allow_html=True)
                else:
                    st.success("No territory gaps — all HCPs contacted within cadence.")

            # ══════════════════════════════════════════════════════════════════════
            # TAB 3 — STRATEGIC ACCOUNTS: accounts for personal AM investment
            # ══════════════════════════════════════════════════════════════════════
            with am_t3:
                st.markdown('<div class="sec">Accounts for Personal Investment</div>', unsafe_allow_html=True)
                st.markdown("""<div style="font-size:13px;color:#6E6E73;margin-bottom:16px;">
                    KOLs and high-value accounts where your direct relationship carries more weight than a rep visit.
                    </div>""", unsafe_allow_html=True)

                strat = am_filt[
                    (am_filt["opinion_leader_payments"] > 0) |
                    (
                        (am_filt["segment"] == "High Value") &
                        (am_filt["yoy_growth_pct"].notna()) &
                        (am_filt["yoy_growth_pct"] < -3)
                    )
                ].copy().head(20)

                if len(strat) == 0:
                    st.info("No strategic accounts identified for this territory.")
                else:
                    for _, row in strat.iterrows():
                        npi      = row.get("npi", 0)
                        score    = row.get("targeting_score", 0)
                        seg      = row.get("segment", "")
                        plbl, pc, pbg = am_priority_label(score)
                        is_kol   = float(row.get("opinion_leader_payments", 0) or 0) > 0
                        kol_pay  = float(row.get("opinion_leader_payments", 0) or 0)
                        growth   = float(row.get("yoy_growth_pct", 0) or 0)
                        days_ago = (now_am - sim_last_call(npi)).days
                        brief    = am_precall_brief(row)

                        kol_tag = ' <span style="background:#F0F4FF;color:#003DA5;border-radius:4px;padding:2px 7px;font-size:11px;font-weight:600;">KOL</span>' if is_kol else ""
                        decline_tag = f' <span style="background:#FFF5F5;color:#C62828;border-radius:4px;padding:2px 7px;font-size:11px;font-weight:600;">Declining {growth:.1f}%</span>' if growth < -3 else ""

                        with st.expander(
                            f"Dr. {row.get('last_name','')} {row.get('first_name','')} — "
                            f"{row.get('specialty','')} · {row.get('city','')}",
                            expanded=False
                        ):
                            sc1, sc2, sc3 = st.columns(3)
                            sc1.metric("Segment", seg)
                            sc2.metric("Priority", plbl)
                            sc3.metric("Last Contact", f"{days_ago}d ago")

                            tags_html = ""
                            if is_kol:
                                tags_html += f'<span style="background:#F0F4FF;color:#003DA5;border-radius:5px;padding:3px 10px;font-size:12px;font-weight:600;margin-right:6px;">KOL — ${kol_pay:,.0f} advisory payments</span>'
                            if growth < -3:
                                tags_html += f'<span style="background:#FFF5F5;color:#C62828;border-radius:5px;padding:3px 10px;font-size:12px;font-weight:600;">Declining {growth:.1f}% YoY</span>'
                            if tags_html:
                                st.markdown(f'<div style="margin:6px 0;">{tags_html}</div>', unsafe_allow_html=True)

                            st.markdown(
                                f'<div style="background:#F9F9F9;border-radius:8px;padding:12px 14px;'
                                f'margin-top:10px;font-size:13px;color:#3C3C43;line-height:1.6;">{brief}</div>',
                                unsafe_allow_html=True
                            )
                            st.markdown(
                                f'<div style="font-size:12px;color:#6E6E73;margin-top:8px;">'
                                f'Assigned Rep: {row.get("_rep","")}</div>',
                                unsafe_allow_html=True
                            )

            # ══════════════════════════════════════════════════════════════════════
            # TAB 4 — TERRITORY HEALTH: monthly/quarterly overview
            # ══════════════════════════════════════════════════════════════════════
            with am_t4:
                q_am = (now_am.month - 1) // 3 + 1
                st.markdown(f'<div class="sec">Territory Health — Texas · Q{q_am}</div>', unsafe_allow_html=True)

                hv_count   = (am_filt["segment"] == "High Value").sum()
                total_am   = len(am_filt)
                called_30d = sum(1 for _, r in am_filt.head(300).iterrows()
                                 if (now_am - sim_last_call(r.get("npi", 0))).days <= 30)
                cov_pct_am = round(called_30d / max(total_am, 1) * 100)
                overdue_am = sum(1 for _, r in am_filt.head(300).iterrows()
                                 if call_due_status(r)[0] == "Overdue")

                h1, h2, h3, h4 = st.columns(4)
                h1.metric("Total HCPs", f"{total_am:,}")
                h2.metric("High Value", f"{hv_count:,}", f"{hv_count/max(total_am,1)*100:.0f}% of territory")
                h3.metric("Monthly Coverage", f"{cov_pct_am}%",
                          "Target met" if cov_pct_am >= 85 else "Below 85% target")
                h4.metric("Overdue Calls", f"{overdue_am:,}")

                hl, hr = st.columns(2)
                with hl:
                    st.markdown('<div class="sec">Segment Mix</div>', unsafe_allow_html=True)
                    seg_counts = am_filt["segment"].value_counts().reset_index()
                    seg_counts.columns = ["Segment", "Count"]
                    fig_seg = px.pie(seg_counts, names="Segment", values="Count", hole=0.6,
                                     color="Segment", color_discrete_map=SEG_COLORS)
                    fig_seg.update_traces(textinfo="percent+label", textfont_size=12)
                    fig_seg.update_layout(**CHART_LAYOUT, height=260, showlegend=False,
                                          margin=dict(t=10, b=10, l=10, r=10))
                    st.plotly_chart(fig_seg, use_container_width=True)

                with hr:
                    st.markdown('<div class="sec">At-Risk — High Value, Declining Rx</div>', unsafe_allow_html=True)
                    risk_th = am_filt[
                        (am_filt["segment"] == "High Value") &
                        (am_filt["yoy_growth_pct"].notna()) &
                        (am_filt["yoy_growth_pct"] < 0)
                    ].head(8).copy()
                    if len(risk_th):
                        risk_th["YoY %"]    = risk_th["yoy_growth_pct"].apply(lambda x: f"{x:.1f}%")
                        risk_th["Rep"]      = risk_th["_rep"]
                        risk_th["Priority"] = risk_th["targeting_score"].apply(lambda s: am_priority_label(s)[0])
                        r2 = risk_th[["last_name","first_name","city","YoY %","Rep","Priority"]].copy()
                        r2.columns = ["Last","First","City","YoY %","Rep","Priority"]
                        r2.index = range(1, len(r2)+1)
                        st.dataframe(r2, use_container_width=True, hide_index=False)
                    else:
                        st.success("No at-risk HV accounts.")

                st.markdown('<div class="sec">Conversion Targets — Growth → High Value</div>', unsafe_allow_html=True)
                conv_th = am_filt[
                    (am_filt["segment"] == "Growth") &
                    (am_filt["volume_decile"] >= 7)
                ].head(10).copy()
                if len(conv_th):
                    conv_th["Priority"] = conv_th["targeting_score"].apply(lambda s: am_priority_label(s)[0])
                    conv_th["Rep"]      = conv_th["_rep"]
                    conv2 = conv_th[["last_name","first_name","specialty","city","Priority","Rep"]].copy()
                    conv2.columns = ["Last","First","Specialty","City","Priority","Rep"]
                    conv2.index = range(1, len(conv2)+1)
                    st.dataframe(conv2, use_container_width=True, hide_index=False)
                else:
                    st.info("No near-threshold Growth HCPs in this territory.")

        # ══════════════════════════════════════════════════════════════════════════
        # REGIONAL MANAGER — Monthly · Quarterly (multi-region)
        # ══════════════════════════════════════════════════════════════════════════
        elif role == "Regional Manager":
            # ── Hard-assigned: Southwest region (AZ, NM, OK, TX) ─────────────────
            rm_states = US_REGIONS["Southwest"]
            rm_filt   = df[df["state"].isin(rm_states)].copy().sort_values("targeting_score", ascending=False)
            now_rm    = datetime.now()
            _AM_MAP   = {"TX": "S. Patel", "AZ": "R. Garcia", "NM": "L. Chen", "OK": "M. Torres"}

            def rm_priority_label(score):
                if score >= 0.72: return ("Priority 1", "#003DA5", "#EBF5FF")
                if score >= 0.50: return ("Priority 2", "#B45309", "#FFFBEB")
                return ("Priority 3", "#6E6E73", "#F5F5F7")

            rm_t1, rm_t2, rm_t3, rm_t4 = st.tabs(["My AMs", "Regional Trends", "KOL Intelligence", "White Space"])

            # ══════════════════════════════════════════════════════════════════════
            # TAB 1 — MY AMs: area manager performance scorecard
            # ══════════════════════════════════════════════════════════════════════
            with rm_t1:
                st.markdown('<div class="sec">Area Manager Scorecards — Southwest Region</div>', unsafe_allow_html=True)

                am_score_rows = []
                for state_code, am_name in _AM_MAP.items():
                    sdf = rm_filt[rm_filt["state"] == state_code]
                    if not len(sdf): continue
                    hv_df      = sdf[sdf["segment"] == "High Value"]
                    called_30d = sum(1 for _, r in sdf.head(200).iterrows()
                                     if (now_rm - sim_last_call(r.get("npi",0))).days <= 30)
                    hv_covered = sum(1 for _, r in hv_df.head(80).iterrows()
                                     if (now_rm - sim_last_call(r.get("npi",0))).days <= 28)
                    overdue    = sum(1 for _, r in sdf.head(150).iterrows()
                                     if call_due_status(r)[0] == "Overdue")
                    cov_pct    = round(called_30d / max(len(sdf), 1) * 100)
                    hv_cov_pct = round(hv_covered / max(len(hv_df), 1) * 100)
                    status     = "On Track" if cov_pct >= 80 else ("At Risk" if cov_pct >= 60 else "Behind")
                    icon       = "✓" if cov_pct >= 80 else ("⚠" if cov_pct >= 60 else "✕")
                    am_score_rows.append({
                        "am": am_name, "state": state_code, "hcps": len(sdf),
                        "hv": len(hv_df), "calls": called_30d,
                        "cov": cov_pct, "hv_cov": hv_cov_pct,
                        "overdue": overdue, "status": status, "icon": icon,
                    })

                for row in sorted(am_score_rows, key=lambda x: x["cov"]):
                    bg = "#F0FFF4" if row["cov"] >= 80 else ("#FFFBEB" if row["cov"] >= 60 else "#FFF5F5")
                    bd = "#34C759" if row["cov"] >= 80 else ("#FF9500" if row["cov"] >= 60 else "#FF3B30")
                    tc = "#1A7F38" if row["cov"] >= 80 else ("#92400E" if row["cov"] >= 60 else "#C62828")
                    st.markdown(f"""
                    <div style="border:1px solid {bd};border-radius:10px;padding:14px 18px;
                                margin-bottom:10px;background:{bg};">
                      <div style="display:flex;justify-content:space-between;align-items:center;">
                        <div>
                          <span style="font-weight:600;font-size:15px;color:#1D1D1F;">{row['am']}</span>
                          <span style="font-size:12px;color:#6E6E73;margin-left:8px;">{row['state']} Territory · {row['hcps']:,} HCPs</span>
                        </div>
                        <span style="font-size:13px;font-weight:600;color:{tc};">{row['icon']} {row['status']}</span>
                      </div>
                      <div style="display:flex;gap:28px;margin-top:8px;font-size:13px;color:#3C3C43;">
                        <span><b>{row['calls']}</b> calls this month</span>
                        <span><b>{row['cov']}%</b> coverage</span>
                        <span><b>{row['hv_cov']}%</b> HV coverage</span>
                        <span><b>{row['hv']}</b> HV accounts</span>
                        <span style="color:#FF3B30;"><b>{row['overdue']}</b> overdue</span>
                      </div>
                    </div>""", unsafe_allow_html=True)

                if am_score_rows:
                    am_chart_df = pd.DataFrame([
                        {"AM": r["am"], "Coverage %": r["cov"], "HV Coverage %": r["hv_cov"]}
                        for r in am_score_rows
                    ])
                    am_melt = am_chart_df.melt(id_vars="AM", var_name="Metric", value_name="Value")
                    fig_am_cov = px.bar(am_melt, x="AM", y="Value", color="Metric", barmode="group",
                                        color_discrete_map={"Coverage %": "#003DA5", "HV Coverage %": "#FF3B30"},
                                        labels={"AM": "", "Value": "%", "Metric": ""})
                    fig_am_cov.add_hline(y=85, line_dash="dot", line_color="#8E8E93",
                                         annotation_text="85% target", annotation_position="top right")
                    fig_am_cov.update_layout(**CHART_LAYOUT, height=260, coloraxis_showscale=False,
                                             margin=dict(t=10, b=5, l=5, r=20),
                                             yaxis=dict(range=[0, 110], gridcolor="#F5F5F7"),
                                             xaxis=dict(gridcolor="#F5F5F7"),
                                             legend=dict(orientation="h", y=-0.25))
                    st.plotly_chart(fig_am_cov, use_container_width=True)

            # ══════════════════════════════════════════════════════════════════════
            # TAB 2 — REGIONAL TRENDS: YoY, segment migration signal
            # ══════════════════════════════════════════════════════════════════════
            with rm_t2:
                q_rm = (now_rm.month - 1) // 3 + 1
                st.markdown(f'<div class="sec">Regional Trends — Southwest · Q{q_rm}</div>', unsafe_allow_html=True)

                trend_rows = []
                for state_code in rm_states:
                    sdf = rm_filt[rm_filt["state"] == state_code]
                    if not len(sdf): continue
                    avg_yoy          = float(sdf["yoy_growth_pct"].dropna().mean()) if len(sdf["yoy_growth_pct"].dropna()) > 0 else 0
                    rising_hcps      = len(sdf[(sdf["segment"] == "High Value") & (sdf["yoy_growth_pct"] > 10)])
                    declining_hcps   = len(sdf[(sdf["segment"] == "Maintenance") &
                                                (sdf["yoy_growth_pct"].notna()) &
                                                (sdf["yoy_growth_pct"] < -5)])
                    trend_rows.append({
                        "State":          state_full(state_code),
                        "Code":           state_code,
                        "AM":             _AM_MAP.get(state_code, "—"),
                        "Total HCPs":     len(sdf),
                        "High Value":     (sdf["segment"] == "High Value").sum(),
                        "Growth":         (sdf["segment"] == "Growth").sum(),
                        "Avg YoY %":      round(avg_yoy, 1),
                        "Rising HCPs":    rising_hcps,
                        "Declining HCPs": declining_hcps,
                        "Net Migration":  rising_hcps - declining_hcps,
                    })

                if trend_rows:
                    tr_df = pd.DataFrame(trend_rows)

                    fig_yoy = px.bar(tr_df, x="State", y="Avg YoY %",
                                     color="Avg YoY %",
                                     color_continuous_scale=["#FF3B30", "#FF9500", "#34C759"],
                                     text="Avg YoY %",
                                     labels={"State": "", "Avg YoY %": "Avg Rx YoY Growth %"})
                    fig_yoy.update_traces(texttemplate="%{text:.1f}%", textposition="outside")
                    fig_yoy.add_hline(y=0, line_color="#8E8E93", line_width=1)
                    fig_yoy.update_layout(**CHART_LAYOUT, height=260, coloraxis_showscale=False,
                                          margin=dict(t=10, b=5, l=5, r=20),
                                          yaxis=dict(gridcolor="#F5F5F7"),
                                          xaxis=dict(gridcolor="#F5F5F7"))
                    st.plotly_chart(fig_yoy, use_container_width=True)

                    st.markdown('<div class="sec">Segment Migration Signal</div>', unsafe_allow_html=True)
                    st.markdown("""<div style="font-size:13px;color:#6E6E73;margin-bottom:12px;">
                        Rising = HV HCPs compounding at >10% YoY. Declining = Maintenance HCPs bleeding at &gt;5% YoY loss.
                        Net Migration tells you if territory quality is improving or eroding — a leading indicator for next quarter's Rx.
                        </div>""", unsafe_allow_html=True)

                    for _, tr in tr_df.iterrows():
                        net     = int(tr["Net Migration"])
                        net_col = "#34C759" if net > 0 else ("#FF3B30" if net < 0 else "#8E8E93")
                        net_str = f"+{net}" if net >= 0 else str(net)
                        st.markdown(f"""
                        <div style="border:1px solid #E5E7EB;border-radius:8px;padding:12px 16px;
                                    margin-bottom:8px;background:#FAFAFA;">
                          <div style="display:flex;justify-content:space-between;align-items:center;">
                            <div>
                              <span style="font-weight:600;font-size:14px;color:#1D1D1F;">{tr['State']}</span>
                              <span style="font-size:12px;color:#6E6E73;margin-left:6px;">{tr['AM']}</span>
                            </div>
                            <span style="font-size:14px;font-weight:700;color:{net_col};">Net {net_str} accounts</span>
                          </div>
                          <div style="display:flex;gap:24px;margin-top:8px;font-size:13px;color:#3C3C43;">
                            <span style="color:#34C759;"><b>{tr['Rising HCPs']}</b> rising</span>
                            <span style="color:#FF3B30;"><b>{tr['Declining HCPs']}</b> declining</span>
                            <span><b>{tr['Avg YoY %']}%</b> avg YoY</span>
                            <span><b>{tr['High Value']}</b> HV accounts</span>
                          </div>
                        </div>""", unsafe_allow_html=True)

            # ══════════════════════════════════════════════════════════════════════
            # TAB 3 — KOL INTELLIGENCE: engagement gap detection
            # ══════════════════════════════════════════════════════════════════════
            with rm_t3:
                st.markdown('<div class="sec">KOL Engagement Intelligence — Southwest Region</div>', unsafe_allow_html=True)
                st.markdown("""<div style="font-size:13px;color:#6E6E73;margin-bottom:16px;">
                    KOLs receiving advisory/speaker payments but showing declining Rx signal a competitive threat.
                    Your investment isn't converting to prescribing behaviour — these accounts need your personal attention.
                    </div>""", unsafe_allow_html=True)

                kols_rm = rm_filt[rm_filt["opinion_leader_payments"] > 0].copy()
                if len(kols_rm) > 0:
                    kols_rm["State"]        = kols_rm["state"].apply(state_full)
                    kols_rm["AM"]           = kols_rm["state"].apply(lambda s: _AM_MAP.get(s, "—"))
                    kols_rm["YoY %"]        = kols_rm["yoy_growth_pct"].apply(
                        lambda x: f"{x:.1f}%" if pd.notna(x) else "—")
                    kols_rm["_yoy_num"]     = kols_rm["yoy_growth_pct"].fillna(0)
                    kols_rm["Priority"]     = kols_rm["targeting_score"].apply(lambda s: rm_priority_label(s)[0])
                    kols_rm["KOL Payments"] = kols_rm["opinion_leader_payments"].apply(lambda x: f"${x:,.0f}")
                    kols_rm["Rx Trend"]     = kols_rm["_yoy_num"].apply(
                        lambda x: "Declining" if x < -3 else ("Stable" if x < 5 else "Growing"))

                    concern_kols = kols_rm[kols_rm["_yoy_num"] < -3].sort_values("_yoy_num")
                    healthy_kols = kols_rm[kols_rm["_yoy_num"] >= -3].sort_values("_yoy_num", ascending=False)

                    if len(concern_kols) > 0:
                        st.markdown(f"""<div style="background:#FFF5F5;border:1px solid #FFCDD2;border-radius:8px;
                                    padding:12px 16px;margin-bottom:16px;font-size:13px;color:#C62828;">
                                    <b>{len(concern_kols)} KOL engagement gap{'s' if len(concern_kols)>1 else ''} detected</b>
                                    — advisory investment not converting to Rx growth.
                                    Likely competitor influence. Escalate or personally re-engage.
                                    </div>""", unsafe_allow_html=True)
                        ck = concern_kols[["last_name","first_name","specialty","State","AM",
                                            "KOL Payments","YoY %","Priority","Rx Trend"]].copy()
                        ck.columns = ["Last","First","Specialty","State","AM","KOL Payments","YoY %","Priority","Rx Trend"]
                        ck.index = range(1, len(ck)+1)
                        st.markdown('<div class="sec" style="color:#C62828;">Engagement Gaps — Investigate</div>', unsafe_allow_html=True)
                        st.dataframe(ck, use_container_width=True, hide_index=False)

                    if len(healthy_kols) > 0:
                        hk = healthy_kols[["last_name","first_name","specialty","State","AM",
                                            "KOL Payments","YoY %","Priority","Rx Trend"]].head(15).copy()
                        hk.columns = ["Last","First","Specialty","State","AM","KOL Payments","YoY %","Priority","Rx Trend"]
                        hk.index = range(1, len(hk)+1)
                        st.markdown('<div class="sec">Active KOLs — Healthy Engagement</div>', unsafe_allow_html=True)
                        st.dataframe(hk, use_container_width=True, hide_index=False)
                else:
                    st.info("No KOL data available for this region.")

            # ══════════════════════════════════════════════════════════════════════
            # TAB 4 — WHITE SPACE: T2D prevalence vs HCP penetration
            # ══════════════════════════════════════════════════════════════════════
            with rm_t4:
                st.markdown('<div class="sec">White Space Analysis — Expansion Signal</div>', unsafe_allow_html=True)
                st.markdown("""<div style="font-size:13px;color:#6E6E73;margin-bottom:16px;">
                    States with high T2D prevalence but low HCP coverage are underserved markets.
                    Quadrant: top-left = highest priority for resource re-allocation.
                    </div>""", unsafe_allow_html=True)

                ws_rows = []
                for state_code in rm_states:
                    sdf     = rm_filt[rm_filt["state"] == state_code]
                    t2d     = CDC_T2D_PREV.get(state_code, 10.0)
                    called  = sum(1 for _, r in sdf.head(200).iterrows()
                                  if (now_rm - sim_last_call(r.get("npi",0))).days <= 30)
                    cov_pct = round(called / max(min(len(sdf),200), 1) * 100)
                    penetration = round(len(sdf) / max(t2d, 1), 1)
                    opportunity = "High" if (t2d >= 11 and cov_pct < 75) else \
                                  ("Medium" if (t2d >= 10 and cov_pct < 85) else "Covered")
                    ws_rows.append({
                        "State":           state_full(state_code),
                        "Code":            state_code,
                        "AM":              _AM_MAP.get(state_code, "—"),
                        "T2D Prev %":      t2d,
                        "HCPs":            len(sdf),
                        "HV HCPs":         (sdf["segment"] == "High Value").sum(),
                        "Coverage %":      cov_pct,
                        "HCPs / 1% T2D":   penetration,
                        "Opportunity":     opportunity,
                    })

                ws_df = pd.DataFrame(ws_rows).sort_values("T2D Prev %", ascending=False)

                high_opp = ws_df[ws_df["Opportunity"] == "High"]
                if len(high_opp) > 0:
                    st.markdown(f"""<div style="background:#FFFBEB;border:1px solid #FDE68A;border-radius:8px;
                                padding:12px 16px;margin-bottom:16px;font-size:13px;color:#92400E;">
                                <b>{len(high_opp)} high-opportunity state{'s' if len(high_opp)>1 else ''}</b>
                                — T2D prevalence ≥11% with coverage below 75%.
                                Present to Head of Sales for resource re-allocation discussion.
                                </div>""", unsafe_allow_html=True)

                fig_ws = px.scatter(
                    ws_df, x="T2D Prev %", y="Coverage %",
                    size="HCPs", color="Opportunity", text="Code",
                    color_discrete_map={"High": "#FF3B30", "Medium": "#FF9500", "Covered": "#34C759"},
                    labels={"T2D Prev %": "T2D Prevalence %", "Coverage %": "HCP Coverage %"}
                )
                fig_ws.update_traces(textposition="top center", textfont_size=12)
                fig_ws.add_hline(y=85, line_dash="dot", line_color="#8E8E93",
                                 annotation_text="85% coverage target", annotation_position="top right")
                fig_ws.add_vline(x=11, line_dash="dot", line_color="#FF9500",
                                 annotation_text="High T2D threshold", annotation_position="top left")
                fig_ws.update_layout(**CHART_LAYOUT, height=300,
                                     margin=dict(t=20, b=20, l=20, r=20),
                                     xaxis=dict(gridcolor="#F5F5F7"),
                                     yaxis=dict(range=[0, 110], gridcolor="#F5F5F7"))
                st.plotly_chart(fig_ws, use_container_width=True)

                ws_disp = ws_df[["State","AM","T2D Prev %","HCPs","HV HCPs","Coverage %","HCPs / 1% T2D","Opportunity"]].copy()
                ws_disp.index = range(1, len(ws_disp)+1)
                st.dataframe(ws_disp, use_container_width=True, hide_index=False)

        # ══════════════════════════════════════════════════════════════════════════
        # HEAD OF SALES — National executive view
        # ══════════════════════════════════════════════════════════════════════════
        else:
            now_hos = datetime.now()
            q_hos   = (now_hos.month - 1) // 3 + 1

            hos_t1, hos_t2, hos_t3, hos_t4 = st.tabs([
                "National Scorecard", "Franchise Accounts", "Brand Intelligence", "Strategic Priorities"
            ])

            # ══════════════════════════════════════════════════════════════════════
            # TAB 1 — NATIONAL SCORECARD: region × region dashboard
            # ══════════════════════════════════════════════════════════════════════
            with hos_t1:
                st.markdown(f'<div class="sec">National Scorecard — Q{q_hos} {now_hos.year}</div>', unsafe_allow_html=True)

                nat_total  = len(df)
                nat_hv     = (df["segment"] == "High Value").sum()
                nat_kols   = (df["opinion_leader_payments"] > 0).sum()
                nat_growth = float(df["yoy_growth_pct"].dropna().mean())
                n1, n2, n3, n4 = st.columns(4)
                n1.metric("National HCPs",       f"{nat_total:,}")
                n2.metric("High Value Accounts", f"{nat_hv:,}", f"{nat_hv/nat_total*100:.1f}% of portfolio")
                n3.metric("National KOLs",       f"{nat_kols:,}")
                n4.metric("Avg Rx Growth",       f"{nat_growth:.1f}%", "YoY")

                st.markdown('<div class="sec" style="margin-top:16px;">Region Dashboard</div>', unsafe_allow_html=True)

                scorecard_rows = []
                for reg, rstates in US_REGIONS.items():
                    rdf = df[df["state"].isin(rstates)]
                    if not len(rdf): continue
                    hv_n       = (rdf["segment"] == "High Value").sum()
                    total_n    = len(rdf)
                    called     = sum(1 for _, r in rdf.head(400).iterrows()
                                     if (now_hos - sim_last_call(r.get("npi",0))).days <= 30)
                    hv_cov_n   = sum(1 for _, r in rdf[rdf["segment"]=="High Value"].head(150).iterrows()
                                     if (now_hos - sim_last_call(r.get("npi",0))).days <= 28)
                    cov_pct    = round(called / max(min(total_n, 400), 1) * 100)
                    hv_cov_pct = round(hv_cov_n / max(min(hv_n, 150), 1) * 100)
                    overdue    = sum(1 for _, r in rdf.head(300).iterrows()
                                     if call_due_status(r)[0] == "Overdue")
                    avg_yoy    = float(rdf["yoy_growth_pct"].dropna().mean()) if len(rdf["yoy_growth_pct"].dropna())>0 else 0
                    status     = "On Track" if cov_pct >= 80 else ("At Risk" if cov_pct >= 65 else "Behind")
                    icon       = "✓" if cov_pct >= 80 else ("⚠" if cov_pct >= 65 else "✕")
                    scorecard_rows.append({
                        "region": reg, "states": len(rstates), "hcps": total_n,
                        "hv": hv_n, "cov": cov_pct, "hv_cov": hv_cov_pct,
                        "overdue": overdue, "avg_yoy": round(avg_yoy, 1),
                        "status": status, "icon": icon,
                    })

                for row in sorted(scorecard_rows, key=lambda x: x["cov"]):
                    bg = "#F0FFF4" if row["cov"] >= 80 else ("#FFFBEB" if row["cov"] >= 65 else "#FFF5F5")
                    bd = "#34C759" if row["cov"] >= 80 else ("#FF9500" if row["cov"] >= 65 else "#FF3B30")
                    tc = "#1A7F38" if row["cov"] >= 80 else ("#92400E" if row["cov"] >= 65 else "#C62828")
                    yoy_col  = "#34C759" if row["avg_yoy"] > 0 else "#FF3B30"
                    yoy_sign = "+" if row["avg_yoy"] >= 0 else ""
                    st.markdown(f"""
                    <div style="border:1px solid {bd};border-radius:10px;padding:14px 18px;
                                margin-bottom:10px;background:{bg};">
                      <div style="display:flex;justify-content:space-between;align-items:center;">
                        <div>
                          <span style="font-weight:600;font-size:15px;color:#1D1D1F;">{row['region']}</span>
                          <span style="font-size:12px;color:#6E6E73;margin-left:8px;">{row['states']} states · {row['hcps']:,} HCPs</span>
                        </div>
                        <span style="font-size:13px;font-weight:600;color:{tc};">{row['icon']} {row['status']}</span>
                      </div>
                      <div style="display:flex;gap:28px;margin-top:8px;font-size:13px;color:#3C3C43;">
                        <span><b>{row['cov']}%</b> coverage</span>
                        <span><b>{row['hv_cov']}%</b> HV coverage</span>
                        <span><b>{row['hv']:,}</b> HV accounts</span>
                        <span style="color:#FF3B30;"><b>{row['overdue']}</b> overdue</span>
                        <span style="color:{yoy_col};"><b>{yoy_sign}{row['avg_yoy']}%</b> avg YoY</span>
                      </div>
                    </div>""", unsafe_allow_html=True)

                if scorecard_rows:
                    sc_df = pd.DataFrame(scorecard_rows)
                    fig_sc = px.bar(
                        sc_df.melt(id_vars="region", value_vars=["cov","hv_cov"],
                                   var_name="Metric", value_name="Value"),
                        x="region", y="Value", color="Metric", barmode="group",
                        color_discrete_map={"cov": "#003DA5", "hv_cov": "#FF3B30"},
                        labels={"region": "", "Value": "%", "Metric": ""}
                    )
                    fig_sc.for_each_trace(lambda t: t.update(name="Overall Coverage %" if t.name=="cov" else "HV Coverage %"))
                    fig_sc.add_hline(y=85, line_dash="dot", line_color="#8E8E93",
                                     annotation_text="85% target", annotation_position="top right")
                    fig_sc.update_layout(**CHART_LAYOUT, height=260,
                                         margin=dict(t=10, b=5, l=5, r=20),
                                         yaxis=dict(range=[0, 110], gridcolor="#F5F5F7"),
                                         xaxis=dict(gridcolor="#F5F5F7"),
                                         legend=dict(orientation="h", y=-0.25))
                    st.plotly_chart(fig_sc, use_container_width=True)

            # ══════════════════════════════════════════════════════════════════════
            # TAB 2 — FRANCHISE ACCOUNTS: top 50 prescribers nationally
            # ══════════════════════════════════════════════════════════════════════
            with hos_t2:
                st.markdown('<div class="sec">Franchise Accounts — Top 50 Prescribers Nationally</div>', unsafe_allow_html=True)
                st.markdown("""<div style="font-size:13px;color:#6E6E73;margin-bottom:16px;">
                    These accounts drive disproportionate Rx volume. Any that go dark or show declining trend
                    represent concentrated revenue risk. Every franchise account should be in active relationship.
                    </div>""", unsafe_allow_html=True)

                franchise = df.nlargest(50, "fills_2022").copy()
                franchise["State"]        = franchise["state"].apply(state_full)
                franchise["Region"]       = franchise["state"].apply(
                    lambda s: next((r for r, sts in US_REGIONS.items() if s in sts), "—"))
                franchise["KOL"]          = franchise["opinion_leader_payments"].apply(
                    lambda x: "Yes" if float(x or 0) > 0 else "No")
                franchise["YoY %"]        = franchise["yoy_growth_pct"].apply(
                    lambda x: f"{x:.1f}%" if pd.notna(x) else "—")
                franchise["_yoy_num"]     = franchise["yoy_growth_pct"].fillna(0)
                franchise["Trend"]        = franchise["_yoy_num"].apply(
                    lambda x: "Declining" if x < -3 else ("Stable" if x < 5 else "Growing"))
                franchise["Fills 2022"]   = franchise["fills_2022"].apply(lambda x: f"{int(x):,}")
                franchise["Last Contact"] = franchise["npi"].apply(
                    lambda n: f"{(now_hos - sim_last_call(n)).days}d ago")

                at_risk_fr = franchise[franchise["_yoy_num"] < -3]
                if len(at_risk_fr) > 0:
                    st.markdown(f"""<div style="background:#FFF5F5;border:1px solid #FFCDD2;border-radius:8px;
                                padding:12px 16px;margin-bottom:16px;font-size:13px;color:#C62828;">
                                <b>{len(at_risk_fr)} franchise account{'s' if len(at_risk_fr)>1 else ''}</b>
                                in top 50 showing declining Rx — highest concentration of revenue risk nationally.
                                </div>""", unsafe_allow_html=True)

                fr_disp = franchise[["last_name","first_name","specialty","State","Region",
                                      "Fills 2022","YoY %","Trend","KOL","Last Contact"]].copy()
                fr_disp.columns = ["Last","First","Specialty","State","Region",
                                    "Fills 2022","YoY %","Trend","KOL","Last Contact"]
                fr_disp.index = range(1, len(fr_disp)+1)
                st.dataframe(fr_disp, use_container_width=True, hide_index=False)

                reg_fr = franchise.groupby("Region").size().reset_index(name="Franchise Accounts")
                fig_fr = px.bar(reg_fr, x="Region", y="Franchise Accounts",
                                color_discrete_sequence=["#003DA5"], text="Franchise Accounts",
                                labels={"Region": "", "Franchise Accounts": "# in Top 50"})
                fig_fr.update_traces(textposition="outside")
                fig_fr.update_layout(**CHART_LAYOUT, height=240,
                                      margin=dict(t=10, b=5, l=5, r=20),
                                      yaxis=dict(gridcolor="#F5F5F7"),
                                      xaxis=dict(gridcolor="#F5F5F7"))
                st.plotly_chart(fig_fr, use_container_width=True)

            # ══════════════════════════════════════════════════════════════════════
            # TAB 3 — BRAND INTELLIGENCE: drug class performance
            # ══════════════════════════════════════════════════════════════════════
            with hos_t3:
                st.markdown('<div class="sec">Brand Intelligence — Drug Class Performance</div>', unsafe_allow_html=True)
                st.markdown("""<div style="font-size:13px;color:#6E6E73;margin-bottom:16px;">
                    National Rx volume and prescriber trends by drug class.
                    YoY momentum shows where market growth is concentrating — and where to focus commercial investment.
                    </div>""", unsafe_allow_html=True)

                if len(drug_df) > 0:
                    try:
                        yoy_pivot = drug_df.pivot(index="drug_class", columns="year",
                                                  values="total_fills").reset_index()
                        yoy_pivot.columns.name = None
                        if 2021 in yoy_pivot.columns and 2022 in yoy_pivot.columns:
                            yoy_pivot["YoY Growth %"] = ((yoy_pivot[2022] - yoy_pivot[2021]) /
                                                          yoy_pivot[2021].replace(0, 1) * 100).round(1)
                            cols_bi = st.columns(min(len(yoy_pivot), 3))
                            for i, (_, rb) in enumerate(yoy_pivot.iterrows()):
                                yoy_bi = float(rb.get("YoY Growth %", 0))
                                with cols_bi[i % len(cols_bi)]:
                                    st.metric(rb["drug_class"],
                                              f"{int(rb[2022]):,} fills",
                                              f"{'+' if yoy_bi>=0 else ''}{yoy_bi:.1f}% YoY")
                    except Exception:
                        pass

                    st.markdown('<div class="sec" style="margin-top:16px;">Rx Volume Trend</div>', unsafe_allow_html=True)
                    fig_tr = px.line(drug_df, x="year", y="total_fills", color="drug_class",
                                     markers=True,
                                     labels={"year":"Year","total_fills":"Total Fills","drug_class":"Drug Class"},
                                     color_discrete_sequence=["#003DA5","#34C759","#FF9500","#FF3B30","#8E8E93"])
                    fig_tr.update_layout(**CHART_LAYOUT, height=300,
                                         margin=dict(t=10, b=5, l=5, r=20),
                                         xaxis=dict(gridcolor="#F5F5F7", dtick=1),
                                         yaxis=dict(gridcolor="#F5F5F7"),
                                         legend=dict(orientation="h", y=-0.3))
                    st.plotly_chart(fig_tr, use_container_width=True)

                    st.markdown('<div class="sec">Prescriber Base Growth</div>', unsafe_allow_html=True)
                    fig_pr = px.bar(drug_df, x="year", y="prescribers", color="drug_class",
                                    barmode="group",
                                    labels={"year":"Year","prescribers":"Prescribers","drug_class":"Drug Class"},
                                    color_discrete_sequence=["#003DA5","#34C759","#FF9500","#FF3B30","#8E8E93"])
                    fig_pr.update_layout(**CHART_LAYOUT, height=280,
                                         margin=dict(t=10, b=5, l=5, r=20),
                                         xaxis=dict(gridcolor="#F5F5F7", dtick=1),
                                         yaxis=dict(gridcolor="#F5F5F7"),
                                         legend=dict(orientation="h", y=-0.3))
                    st.plotly_chart(fig_pr, use_container_width=True)
                else:
                    st.info("Drug trend data not available in this environment.")

            # ══════════════════════════════════════════════════════════════════════
            # TAB 4 — STRATEGIC PRIORITIES: risk + opportunity split panel
            # ══════════════════════════════════════════════════════════════════════
            with hos_t4:
                st.markdown('<div class="sec">Strategic Priorities — Risk & Opportunity</div>', unsafe_allow_html=True)

                sp_l, sp_r = st.columns(2)

                with sp_l:
                    st.markdown("""<div style="font-size:13px;font-weight:700;color:#C62828;margin-bottom:8px;">
                        Revenue at Risk — HV Accounts, Declining Rx</div>""", unsafe_allow_html=True)

                    risk_nat = df[
                        (df["segment"] == "High Value") &
                        (df["yoy_growth_pct"].notna()) &
                        (df["yoy_growth_pct"] < -5)
                    ].copy().nlargest(15, "fills_2022")

                    if len(risk_nat) > 0:
                        risk_nat["Region"] = risk_nat["state"].apply(
                            lambda s: next((r for r, sts in US_REGIONS.items() if s in sts), "—"))
                        risk_nat["YoY %"] = risk_nat["yoy_growth_pct"].apply(lambda x: f"{x:.1f}%")
                        risk_nat["Fills"] = risk_nat["fills_2022"].apply(lambda x: f"{int(x):,}")
                        risk_nat["Est. At Risk"] = risk_nat["fills_2022"].apply(
                            lambda x: f"${int(x * REV_PER_FILL):,}")
                        rn = risk_nat[["last_name","first_name","Region","Fills","YoY %","Est. At Risk"]].copy()
                        rn.columns = ["Last","First","Region","Fills","YoY %","Est. At Risk"]
                        rn.index = range(1, len(rn)+1)
                        st.dataframe(rn, use_container_width=True, hide_index=False)
                        total_risk = int(risk_nat["fills_2022"].sum() * REV_PER_FILL)
                        st.markdown(f"""<div style="background:#FFF5F5;border:1px solid #FFCDD2;border-radius:6px;
                                    padding:10px 14px;font-size:13px;color:#C62828;margin-top:6px;">
                                    Est. revenue at risk from these {len(risk_nat)} accounts: <b>${total_risk:,}</b>
                                    </div>""", unsafe_allow_html=True)
                    else:
                        st.success("No critically declining HV accounts nationally.")

                with sp_r:
                    st.markdown("""<div style="font-size:13px;font-weight:700;color:#1A7F38;margin-bottom:8px;">
                        Growth Opportunity — New Entrant Prescribers</div>""", unsafe_allow_html=True)
                    st.markdown("""<div style="font-size:12px;color:#6E6E73;margin-bottom:10px;">
                        HCPs with high Rx growth but low historical volume — new prescribers ramping up.
                        Catch them early before competitors establish the relationship.
                        </div>""", unsafe_allow_html=True)

                    new_entrants = df[
                        (df["growth_decile"] >= 8) &
                        (df["fills_2021"].notna()) &
                        (df["fills_2021"] <= 50) &
                        (df["fills_2022"] >= 20)
                    ].copy().nlargest(15, "yoy_growth_pct")

                    if len(new_entrants) > 0:
                        new_entrants["Region"] = new_entrants["state"].apply(
                            lambda s: next((r for r, sts in US_REGIONS.items() if s in sts), "—"))
                        new_entrants["YoY %"]    = new_entrants["yoy_growth_pct"].apply(
                            lambda x: f"+{x:.1f}%" if pd.notna(x) else "—")
                        new_entrants["Fills '21"] = new_entrants["fills_2021"].apply(lambda x: f"{int(x):,}")
                        new_entrants["Fills '22"] = new_entrants["fills_2022"].apply(lambda x: f"{int(x):,}")
                        ne = new_entrants[["last_name","first_name","specialty","Region",
                                            "Fills '21","Fills '22","YoY %"]].copy()
                        ne.columns = ["Last","First","Specialty","Region","Fills '21","Fills '22","YoY %"]
                        ne.index = range(1, len(ne)+1)
                        st.dataframe(ne, use_container_width=True, hide_index=False)
                        st.markdown(f"""<div style="background:#F0FFF4;border:1px solid #BBF7D0;border-radius:6px;
                                    padding:10px 14px;font-size:13px;color:#1A7F38;margin-top:6px;">
                                    {len(new_entrants)} new entrant prescribers identified nationally.
                                    </div>""", unsafe_allow_html=True)

                    st.markdown('<div class="sec" style="margin-top:16px;">Top Underserved Markets</div>', unsafe_allow_html=True)
                    ws_nat_rows = []
                    for state_code, t2d_prev in CDC_T2D_PREV.items():
                        sdf_nat = df[df["state"] == state_code]
                        if not len(sdf_nat): continue
                        called_nat = sum(1 for _, r in sdf_nat.head(100).iterrows()
                                         if (now_hos - sim_last_call(r.get("npi",0))).days <= 30)
                        cov_nat = round(called_nat / max(min(len(sdf_nat),100), 1) * 100)
                        ws_nat_rows.append({
                            "State": state_full(state_code),
                            "T2D Prev %": t2d_prev,
                            "HCPs": len(sdf_nat),
                            "Coverage %": cov_nat,
                            "_gap": t2d_prev - (cov_nat / 10),
                        })
                    ws_nat_df   = pd.DataFrame(ws_nat_rows).nlargest(10, "_gap")
                    ws_nat_disp = ws_nat_df[["State","T2D Prev %","HCPs","Coverage %"]].copy()
                    ws_nat_disp.index = range(1, len(ws_nat_disp)+1)
                    st.dataframe(ws_nat_disp, use_container_width=True, hide_index=False)


    # ══════════════════════════════════════════════════════════════════════════════
    # TAB 7 — PREDICTIVE ANALYTICS
    # ══════════════════════════════════════════════════════════════════════════════
