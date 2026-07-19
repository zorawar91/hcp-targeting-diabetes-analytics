"""Outer tabs 1-5: Call List, Market Intelligence, Territory Map, Opinion Leaders, HCP Profile."""
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from datetime import datetime, timedelta
from constants import CDC_T2D_PREV, CHART_LAYOUT, SEG_BG, SEG_COLORS, state_full
from analytics import brand_recs, cadence_days, cadence_label, call_due_status, loyalty_tier, recommended_action, sim_calls, sim_last_call


def render(ctx):
    df, filt, drug_df, role, st_val, city_val, sp_val, sel_regions, region_states, terr_state, tab1, tab2, tab3, tab4, tab5 = ctx.df, ctx.filt, ctx.drug_df, ctx.role, ctx.st_val, ctx.city_val, ctx.sp_val, ctx.sel_regions, ctx.region_states, ctx.terr_state, ctx.tab1, ctx.tab2, ctx.tab3, ctx.tab4, ctx.tab5
    # ──────────────────────────────────────────────────────────────────────────────
    # TAB 1 — CALL LIST
    # ──────────────────────────────────────────────────────────────────────────────
    with tab1:
        col_main, col_side = st.columns([3, 2])

        with col_main:
            st.markdown('<div class="sec">Diabetes HCP Call List — ranked by targeting score</div>',
                        unsafe_allow_html=True)

            disp = filt.head(200).copy()
            disp["action"]     = disp.apply(recommended_action, axis=1)
            disp["state_full"] = disp["state"].apply(state_full)
            disp["_status"]    = disp.apply(lambda r: call_due_status(r)[0], axis=1)
            disp["_due"]       = disp.apply(lambda r: call_due_status(r)[1], axis=1)
            disp["call_status"]= disp.apply(lambda r: f"{call_due_status(r)[0]} · {call_due_status(r)[1]}", axis=1)

            show = disp[[
                "last_name","first_name","specialty","city","state_full",
                "fills_2022","yoy_growth_pct","targeting_score",
                "call_status","action","segment"
            ]].copy()
            show.columns = [
                "Last","First","Specialty","City","State",
                "Fills 2022","YoY %","Score",
                "Call Status","Next Action","Segment"
            ]
            show.index = range(1, len(show)+1)

            show["Fills 2022"] = show["Fills 2022"].apply(
                lambda x: f"{x:,.0f}" if pd.notna(x) else "—")
            show["YoY %"] = show["YoY %"].apply(
                lambda x: f"+{x:.1f}%" if pd.notna(x) and x >= 0
                else (f"{x:.1f}%" if pd.notna(x) else "—"))
            show["Score"] = show["Score"].apply(lambda x: f"{x:.3f}")

            def style_row(row):
                styles = [""] * len(row)
                seg = row.get("Segment","")
                seg_map = {
                    "High Value":   "background-color:#FFF0EF;color:#CC2200;font-weight:700",
                    "Growth":       "background-color:#EDFBF1;color:#1A7A35;font-weight:700",
                    "Maintenance":  "background-color:#FFF8ED;color:#CC7700;font-weight:600",
                    "Deprioritise": "background-color:#F5F5F7;color:#6E6E73",
                }
                if seg in seg_map:
                    idx = list(row.index).index("Segment")
                    styles[idx] = seg_map[seg]
                yoy = row.get("YoY %","")
                if "+" in str(yoy):
                    idx = list(row.index).index("YoY %")
                    styles[idx] = "color:#1A7A35;font-weight:600"
                elif str(yoy).startswith("-"):
                    idx = list(row.index).index("YoY %")
                    styles[idx] = "color:#CC2200;font-weight:600"
                idx = list(row.index).index("Next Action")
                styles[idx] = "color:#003DA5;font-weight:500"
                # Call status colour
                cs = str(row.get("Call Status",""))
                if "Overdue" in cs:
                    idx = list(row.index).index("Call Status")
                    styles[idx] = "color:#CC2200;font-weight:700"
                elif "Due Soon" in cs:
                    idx = list(row.index).index("Call Status")
                    styles[idx] = "color:#CC7700;font-weight:600"
                elif "On Track" in cs:
                    idx = list(row.index).index("Call Status")
                    styles[idx] = "color:#1A7A35;font-weight:500"
                return styles

            styled = show.style.apply(style_row, axis=1)
            st.dataframe(styled, use_container_width=True, height=520)

            csv_out = filt[["npi","last_name","first_name","credential","specialty",
                             "state","city","fills_2022","yoy_growth_pct",
                             "total_payment_usd","targeting_score","segment"]].copy()
            csv_out["state"] = csv_out["state"].apply(state_full)
            csv_out["action"] = filt.apply(recommended_action, axis=1)
            csv_out.columns = ["NPI","Last Name","First Name","Credential","Specialty",
                               "State","City","Fills 2022","YoY Growth %",
                               "Total Payments $","Targeting Score","Segment","Next Action"]
            st.download_button(
                f"⬇️  Export Call List — {terr_state} ({len(filt):,} HCPs)",
                csv_out.to_csv(index=False),
                f"call_list_{terr_state.lower().replace(' ','_')}_{datetime.now().strftime('%Y%m%d')}.csv",
                "text/csv", use_container_width=True
            )

        with col_side:
            st.markdown('<div class="sec">Segment Breakdown</div>', unsafe_allow_html=True)
            sd = filt["segment"].value_counts().reset_index()
            sd.columns = ["Segment","Count"]
            fig_d = px.pie(sd, names="Segment", values="Count",
                           color="Segment", color_discrete_map=SEG_COLORS, hole=0.6)
            fig_d.update_traces(textposition="outside", textinfo="label+percent", textfont_size=11)
            fig_d.update_layout(**CHART_LAYOUT, height=260, showlegend=False,
                                margin=dict(t=5,b=5,l=5,r=5))
            st.plotly_chart(fig_d, use_container_width=True)

            st.markdown('<div class="sec">Score Distribution</div>', unsafe_allow_html=True)
            fig_h = px.histogram(filt, x="targeting_score", color="segment",
                                 color_discrete_map=SEG_COLORS, nbins=25, barmode="stack",
                                 labels={"targeting_score":"Score","segment":"Segment"})
            fig_h.update_layout(**CHART_LAYOUT, height=200, showlegend=False,
                                margin=dict(t=5,b=5,l=5,r=5),
                                xaxis=dict(gridcolor="#F5F5F7"),
                                yaxis=dict(gridcolor="#F5F5F7"))
            st.plotly_chart(fig_h, use_container_width=True)

            st.markdown('<div class="sec">Top Specialties — Diabetes Prescribers</div>', unsafe_allow_html=True)
            ts = filt.groupby("specialty").size().reset_index(name="Count").nlargest(8,"Count")
            ts["specialty"] = ts["specialty"].apply(lambda x: x[:28] + "…" if len(str(x)) > 28 else x)
            fig_ts = px.bar(ts, x="Count", y="specialty", orientation="h",
                            color="Count", color_continuous_scale=["#D1E8FF","#003DA5"],
                            text="Count",
                            labels={"specialty":"","Count":"HCPs"})
            fig_ts.update_traces(texttemplate="%{text:,}", textposition="outside",
                                 textfont=dict(size=10, color="#6E6E73"))
            fig_ts.update_layout(**CHART_LAYOUT, height=290, coloraxis_showscale=False,
                                 margin=dict(t=5,b=5,l=10,r=50),
                                 xaxis=dict(gridcolor="#F5F5F7", showticklabels=False),
                                 yaxis=dict(gridcolor="#F5F5F7", autorange="reversed",
                                            tickfont=dict(size=11)))
            st.plotly_chart(fig_ts, use_container_width=True)

    # ──────────────────────────────────────────────────────────────────────────────
    # TAB 2 — MARKET INTELLIGENCE
    # ──────────────────────────────────────────────────────────────────────────────
    with tab2:
        # Diabetes drug class reference
        st.html("""
        <div style="background:#FFFFFF;border-radius:16px;padding:1.2rem 1.6rem;
                    margin-bottom:1.2rem;box-shadow:0 2px 8px rgba(0,0,0,0.05)">
          <div style="font-size:0.7rem;font-weight:700;color:#8E8E93;text-transform:uppercase;
                      letter-spacing:0.1em;margin-bottom:0.9rem">
            Diabetes Drug Class Reference — Oral & Injectable Antidiabetics (CMS Medicare Part D)
          </div>
          <div style="display:flex;gap:12px;flex-wrap:wrap">
            <div style="flex:1;min-width:150px;background:#EBF5FF;border-radius:12px;padding:10px 14px;
                        border-left:3px solid #003DA5">
              <div style="font-size:0.75rem;font-weight:700;color:#003DA5">GLP-1 Agonists</div>
              <div style="font-size:0.68rem;color:#3A3A3C;margin-top:3px">Ozempic · Mounjaro · Wegovy</div>
              <div style="font-size:0.65rem;color:#6E6E73;margin-top:2px">Fastest growing · Diabetes + obesity dual use</div>
            </div>
            <div style="flex:1;min-width:150px;background:#EDFBF1;border-radius:12px;padding:10px 14px;
                        border-left:3px solid #34C759">
              <div style="font-size:0.75rem;font-weight:700;color:#1A7A35">SGLT-2 Inhibitors</div>
              <div style="font-size:0.68rem;color:#3A3A3C;margin-top:3px">Jardiance · Farxiga · Invokana</div>
              <div style="font-size:0.65rem;color:#6E6E73;margin-top:2px">Cardio-renal protection · Second-line</div>
            </div>
            <div style="flex:1;min-width:150px;background:#FFF8ED;border-radius:12px;padding:10px 14px;
                        border-left:3px solid #FF9500">
              <div style="font-size:0.75rem;font-weight:700;color:#CC7700">DPP-4 Inhibitors</div>
              <div style="font-size:0.68rem;color:#3A3A3C;margin-top:3px">Januvia · Tradjenta · Onglyza</div>
              <div style="font-size:0.65rem;color:#6E6E73;margin-top:2px">Oral add-on · Low hypoglycaemia risk</div>
            </div>
            <div style="flex:1;min-width:150px;background:#FFF0EF;border-radius:12px;padding:10px 14px;
                        border-left:3px solid #FF3B30">
              <div style="font-size:0.75rem;font-weight:700;color:#CC2200">Sulfonylureas</div>
              <div style="font-size:0.68rem;color:#3A3A3C;margin-top:3px">Glipizide · Glimepiride · Glyburide</div>
              <div style="font-size:0.65rem;color:#6E6E73;margin-top:2px">Older class · Declining as GLP-1 grows</div>
            </div>
            <div style="flex:1;min-width:150px;background:#F5F0FF;border-radius:12px;padding:10px 14px;
                        border-left:3px solid #BF5AF2">
              <div style="font-size:0.75rem;font-weight:700;color:#7B2FBE">Biguanides</div>
              <div style="font-size:0.68rem;color:#3A3A3C;margin-top:3px">Metformin (generic)</div>
              <div style="font-size:0.65rem;color:#6E6E73;margin-top:2px">First-line standard of care · Highest volume</div>
            </div>
          </div>
        </div>
        """)

        # Key insight callout first
        if len(drug_df) > 0:
            try:
                yoy_tbl = drug_df.pivot(index="drug_class", columns="year",
                                        values="total_fills").reset_index()
                yoy_tbl.columns = ["Drug Class","Fills 2021","Fills 2022"]
                yoy_tbl["Growth %"] = ((yoy_tbl["Fills 2022"] - yoy_tbl["Fills 2021"])
                                       / yoy_tbl["Fills 2021"] * 100).round(1)
                top_class  = yoy_tbl.nlargest(1,"Growth %").iloc[0]
                top_pct    = top_class["Growth %"]
                top_name   = top_class["Drug Class"]
            except Exception:
                top_name, top_pct = "GLP-1 Agonists", 23.0

            # Territory-specific context for the drug trend insight
            _mi_terr_ctx = ""
            if role == "Sales Rep" and st_val:
                _n_growth = (filt["segment"] == "Growth").sum()
                _t2d      = CDC_T2D_PREV.get(st_val, 10.0)
                _mi_terr_ctx = (f"In {state_full(st_val)} (T2D prevalence {_t2d}%), "
                                f"{_n_growth:,} Growth HCPs in your territory are upgrade candidates — "
                                f"engage before competitors do.")
            elif role == "Area Manager" and st_val:
                _n_growth = (filt["segment"] == "Growth").sum()
                _t2d      = CDC_T2D_PREV.get(st_val, 10.0)
                _mi_terr_ctx = (f"Your team covers {state_full(st_val)} (T2D: {_t2d}%). "
                                f"{_n_growth:,} Growth HCPs across the Southwest are ready for the upgrade conversation.")
            elif role == "Regional Manager" and region_states:
                _n_growth = (filt["segment"] == "Growth").sum()
                _t2d_avg  = round(sum(CDC_T2D_PREV.get(s, 10.0) for s in region_states) / len(region_states), 1)
                _mi_terr_ctx = (f"Southwest region avg T2D prevalence {_t2d_avg}%. "
                                f"{_n_growth:,} Growth HCPs across AZ, NM, OK & TX are prime upgrade targets.")
            else:
                _mi_terr_ctx = ("Driven by dual diabetes + obesity indications. Prioritise Growth-segment "
                                "prescribers nationally before competitors establish relationships.")

            st.html(f"""
            <div style="background:#FFFFFF;border-radius:16px;padding:1.4rem 1.8rem;
                        margin-bottom:1.2rem;box-shadow:0 2px 8px rgba(0,0,0,0.05);
                        display:flex;align-items:center;gap:1.5rem">
              <div style="font-size:2.4rem;font-weight:900;color:#003DA5;
                          letter-spacing:-0.03em;flex-shrink:0">+{top_pct:.0f}%</div>
              <div>
                <div style="font-size:1rem;font-weight:700;color:#1D1D1F">
                  {top_name} is the fastest-growing diabetes drug class year-over-year
                </div>
                <div style="font-size:0.82rem;color:#6E6E73;margin-top:4px">
                  {_mi_terr_ctx}
                </div>
              </div>
            </div>
            """)

        col_l, col_r = st.columns([3,2])

        with col_l:
            st.markdown('<div class="sec">Diabetes Rx Trends by Drug Class (2021 → 2022)</div>',
                        unsafe_allow_html=True)
            fig_tr = px.line(drug_df, x="year", y="total_fills", color="drug_class",
                             markers=True, line_shape="spline",
                             color_discrete_sequence=["#003DA5","#34C759","#FF9500","#FF3B30","#BF5AF2"],
                             labels={"total_fills":"Total Rx Fills","drug_class":"Drug Class","year":"Year"})
            fig_tr.update_traces(line_width=3, marker_size=10)
            fig_tr.update_layout(**CHART_LAYOUT, height=340,
                                 margin=dict(t=5,b=5,l=5,r=5),
                                 xaxis=dict(tickvals=[2021,2022], gridcolor="#F5F5F7"),
                                 yaxis=dict(gridcolor="#F5F5F7"),
                                 legend=dict(orientation="h", y=-0.2))
            st.plotly_chart(fig_tr, use_container_width=True)

        with col_r:
            st.markdown('<div class="sec">2022 Diabetes Rx Market Share</div>', unsafe_allow_html=True)
            s22 = (drug_df[drug_df["year"]==2022]
                   .groupby("drug_class")["total_fills"].sum().reset_index())
            s22.columns = ["Drug Class","Fills"]
            fig_pie = px.pie(s22, names="Drug Class", values="Fills",
                             color_discrete_sequence=["#003DA5","#34C759","#FF9500","#FF3B30","#BF5AF2"],
                             hole=0.55)
            fig_pie.update_traces(textposition="outside", textinfo="percent+label", textfont_size=10)
            fig_pie.update_layout(**CHART_LAYOUT, height=260, showlegend=False,
                                  margin=dict(t=5,b=5,l=5,r=5))
            st.plotly_chart(fig_pie, use_container_width=True)

            st.markdown('<div class="sec">YoY Growth by Drug Class</div>', unsafe_allow_html=True)
            if len(drug_df) > 0:
                try:
                    y2 = drug_df.pivot(index="drug_class", columns="year",
                                       values="total_fills").reset_index()
                    y2.columns = ["Drug Class","Fills 2021","Fills 2022"]
                    y2["Growth"] = ((y2["Fills 2022"] - y2["Fills 2021"])
                                    / y2["Fills 2021"] * 100).round(1)
                    y2["Fills 2021"] = y2["Fills 2021"].apply(lambda x: f"{x/1e6:.1f}M")
                    y2["Fills 2022"] = y2["Fills 2022"].apply(lambda x: f"{x/1e6:.1f}M")
                    y2["Growth %"] = y2["Growth"].apply(
                        lambda x: f"+{x:.1f}%" if x > 0 else f"{x:.1f}%")
                    st.dataframe(y2[["Drug Class","Fills 2021","Fills 2022","Growth %"]]
                                 .sort_values("Growth", ascending=False),
                                 use_container_width=True, hide_index=True)
                except Exception:
                    pass

        st.markdown("---")
        st.markdown('<div class="sec">Avg YoY Rx Growth by Specialty — Top 20 Diabetes Specialties (min 50 HCPs)</div>',
                    unsafe_allow_html=True)
        sg = (df.groupby("specialty")
              .agg(avg_growth=("yoy_growth_pct","mean"), n=("npi","count"))
              .reset_index().dropna().query("n >= 50").nlargest(20,"avg_growth"))
        fig_sg = px.bar(sg, x="avg_growth", y="specialty", orientation="h",
                        text="avg_growth", color="avg_growth",
                        color_continuous_scale=["#D1E8FF","#003DA5"],
                        labels={"avg_growth":"Avg YoY Growth %","specialty":""})
        fig_sg.update_traces(texttemplate="%{text:.1f}%", textposition="outside")
        fig_sg.update_layout(**CHART_LAYOUT, height=420, coloraxis_showscale=False,
                             margin=dict(t=5,b=5,l=5,r=80),
                             xaxis=dict(gridcolor="#F5F5F7"),
                             yaxis=dict(autorange="reversed", gridcolor="#F5F5F7"))
        st.plotly_chart(fig_sg, use_container_width=True)

    # ──────────────────────────────────────────────────────────────────────────────
    # TAB 3 — TERRITORY
    # ──────────────────────────────────────────────────────────────────────────────
    with tab3:
        # ── Territory insight callout — persona-scoped ────────────────────────────
        def _terr_insight(role, st_val, city_val, region_states, filt_df, full_df):
            """Return (stat1_val, stat1_label, stat1_sub, stat2_val, stat2_label, stat2_sub, color1, color2)."""
            if role == "Sales Rep" and st_val and city_val:
                t2d   = CDC_T2D_PREV.get(st_val, 10.0)
                city_hcps  = filt_df[filt_df["city"].str.upper() == str(city_val).upper()] if city_val else filt_df
                hv_city    = (city_hcps["segment"] == "High Value").sum()
                total_city = len(city_hcps)
                fills_city = city_hcps["fills_2022"].sum()
                return (
                    f"{t2d}%",
                    f"T2D prevalence in {state_full(st_val)}",
                    f"CDC estimate — {hv_city:,} High Value HCPs in {str(city_val).title()} ready to engage",
                    f"{fills_city/1e3:.1f}K",
                    f"Diabetes Rx fills in {str(city_val).title()} (2022)",
                    f"{total_city:,} active diabetes prescribers in your city territory",
                    "#C0392B", "#003DA5"
                )
            elif role == "Area Manager" and st_val:
                t2d   = CDC_T2D_PREV.get(st_val, 10.0)
                sw_states = region_states or [st_val]
                sw_df  = full_df[full_df["state"].isin(sw_states)]
                hv_sw  = (sw_df["segment"] == "High Value").sum()
                top_st = sw_df.groupby("state").apply(lambda x: (x["segment"]=="High Value").sum()).idxmax()
                top_ct = sw_df[sw_df["state"]==top_st]
                top_ct_hv = (top_ct["segment"]=="High Value").sum()
                return (
                    f"{t2d}%",
                    f"T2D adult prevalence — {state_full(st_val)}",
                    f"Your anchor state · {hv_sw:,} High Value HCPs across {len(sw_states)} Southwest states",
                    f"{top_ct_hv:,}",
                    f"High Value HCPs in {state_full(top_st)} — top state in your area",
                    "Highest concentration of untapped prescribers in your area",
                    "#C0392B", "#003DA5"
                )
            elif role == "Regional Manager" and region_states:
                rm_df  = full_df[full_df["state"].isin(region_states)]
                hv_rm  = (rm_df["segment"] == "High Value").sum()
                fills_rm = rm_df["fills_2022"].sum()
                t2d_vals = [CDC_T2D_PREV.get(s, 10.0) for s in region_states]
                t2d_avg  = sum(t2d_vals) / len(t2d_vals)
                top_opp  = rm_df[rm_df["segment"]=="Growth"].groupby("state")["fills_2022"].sum().idxmax() if len(rm_df[rm_df["segment"]=="Growth"]) > 0 else region_states[0]
                opp_growth = (rm_df[(rm_df["state"]==top_opp) & (rm_df["segment"]=="Growth")]["fills_2022"].sum())
                return (
                    f"{hv_rm:,}",
                    f"High Value HCPs across the {sel_regions[0] if sel_regions else 'Southwest'} Region",
                    f"Avg T2D prevalence {t2d_avg:.1f}% · {fills_rm/1e6:.1f}M total Rx fills in region (2022)",
                    f"{opp_growth/1e3:.0f}K",
                    f"Growth segment fills in {state_full(top_opp)} — biggest regional opportunity",
                    "Prioritise Growth HCPs here before they cross the High Value threshold",
                    "#C0392B", "#1A7A40"
                )
            else:  # Head of Sales — national view
                sa_pre = full_df.groupby("state").agg(
                    high_value  =("segment", lambda x: (x=="High Value").sum()),
                    total_fills =("fills_2022","sum"),
                ).reset_index()
                top_hv   = sa_pre.nlargest(1,"high_value").iloc[0]
                top_fill = sa_pre.nlargest(1,"total_fills").iloc[0]
                return (
                    f"{int(top_hv['high_value']):,}",
                    f"High Value HCPs in {state_full(top_hv['state'])}",
                    "Largest concentration of priority-1 diabetes prescribers nationally",
                    f"{top_fill['total_fills']/1e6:.1f}M",
                    f"Diabetes Rx fills in {state_full(top_fill['state'])} (2022)",
                    "Highest total prescription volume of any US state",
                    "#C0392B", "#003DA5"
                )

        _ti = _terr_insight(role, st_val, city_val, region_states, filt, df)
        st.html(f"""
        <div style="background:#FFFFFF;border-radius:16px;padding:1.2rem 1.6rem;
                    margin-bottom:1.2rem;box-shadow:0 2px 8px rgba(0,0,0,0.05);
                    display:flex;gap:2.5rem;flex-wrap:wrap;align-items:center">
          <div style="display:flex;align-items:center;gap:1.2rem;flex:1;min-width:220px">
            <div style="font-size:2.2rem;font-weight:900;color:{_ti[6]};
                        letter-spacing:-0.03em;flex-shrink:0">{_ti[0]}</div>
            <div>
              <div style="font-size:0.95rem;font-weight:700;color:#1D1D1F">{_ti[1]}</div>
              <div style="font-size:0.78rem;color:#6E6E73;margin-top:3px">{_ti[2]}</div>
            </div>
          </div>
          <div style="width:1px;background:#F0F0F0;align-self:stretch"></div>
          <div style="display:flex;align-items:center;gap:1.2rem;flex:1;min-width:220px">
            <div style="font-size:2.2rem;font-weight:900;color:{_ti[7]};
                        letter-spacing:-0.03em;flex-shrink:0">{_ti[3]}</div>
            <div>
              <div style="font-size:0.95rem;font-weight:700;color:#1D1D1F">{_ti[4]}</div>
              <div style="font-size:0.78rem;color:#6E6E73;margin-top:3px">{_ti[5]}</div>
            </div>
          </div>
        </div>
        """)

        ctrl, _ = st.columns([2,3])
        with ctrl:
            map_metric = st.selectbox("View by:", [
                "High Value HCPs",
                "Growth Opportunity HCPs",
                "Total Rx Fills 2022",
                "Avg Targeting Score",
            ])

        sa = df.groupby("state").agg(
            total_hcps  =("npi","count"),
            high_value  =("segment", lambda x: (x=="High Value").sum()),
            growth      =("segment", lambda x: (x=="Growth").sum()),
            total_fills =("fills_2022","sum"),
            avg_score   =("targeting_score","mean"),
        ).reset_index()

        mcol = {
            "High Value HCPs":         "high_value",
            "Growth Opportunity HCPs": "growth",
            "Total Rx Fills 2022":     "total_fills",
            "Avg Targeting Score":     "avg_score",
        }[map_metric]

        # Add full state name for hover
        sa["State Name"] = sa["state"].apply(state_full)

        fig_map = px.choropleth(
            sa, locations="state", locationmode="USA-states",
            color=mcol, scope="usa",
            color_continuous_scale=["#D1E8FF","#003DA5"],
            hover_name="State Name",
            hover_data={
                "high_value": True, "growth": True,
                "total_hcps": True, "avg_score": ":.3f", "state": False,
            },
            labels={"high_value":"High Value","growth":"Growth",
                    "total_hcps":"Total HCPs","avg_score":"Avg Score",
                    "total_fills":"Total Fills", mcol: map_metric}
        )
        fig_map.update_layout(
            height=480,
            geo=dict(bgcolor="#F5F5F7", lakecolor="#F5F5F7",
                     landcolor="#F0F0F0", showlakes=False),
            paper_bgcolor="#F5F5F7",
            margin=dict(t=5,b=5,l=5,r=5),
            coloraxis_colorbar=dict(title=dict(text=map_metric)),
            font=dict(color="#1D1D1F")
        )
        st.plotly_chart(fig_map, use_container_width=True)

        ca, cb, cc = st.columns(3)
        with ca:
            st.markdown('<div class="sec">Top States — High Value Diabetes HCPs</div>', unsafe_allow_html=True)
            t = sa.nlargest(10,"high_value")[["State Name","high_value","growth","total_hcps"]]
            t.columns = ["State","High Value","Growth","Total HCPs"]
            st.dataframe(t, use_container_width=True, hide_index=True)
        with cb:
            st.markdown('<div class="sec">Top States — Rx Volume</div>', unsafe_allow_html=True)
            t2 = sa.nlargest(10,"total_fills")[["State Name","total_fills","high_value","avg_score"]].copy()
            t2["total_fills"] = t2["total_fills"].apply(lambda x: f"{x/1e6:.1f}M")
            t2["avg_score"]   = t2["avg_score"].apply(lambda x: f"{x:.3f}")
            t2.columns = ["State","Total Fills","High Value","Avg Score"]
            st.dataframe(t2, use_container_width=True, hide_index=True)
        with cc:
            st.markdown('<div class="sec">Top States — Growth Opportunity</div>', unsafe_allow_html=True)
            t3 = sa.nlargest(10,"growth")[["State Name","growth","high_value","avg_score"]].copy()
            t3["avg_score"] = t3["avg_score"].apply(lambda x: f"{x:.3f}")
            t3.columns = ["State","Growth HCPs","High Value","Avg Score"]
            st.dataframe(t3, use_container_width=True, hide_index=True)

    # ──────────────────────────────────────────────────────────────────────────────
    # TAB 4 — OPINION LEADERS
    # ──────────────────────────────────────────────────────────────────────────────
    with tab4:
        kol_df = df[df["opinion_leader_payments"] > 0].copy()
        if st_val: kol_df = kol_df[kol_df["state"]     == st_val]
        if sp_val: kol_df = kol_df[kol_df["specialty"] == sp_val]
        kol_df = kol_df.sort_values("total_payment_usd", ascending=False)

        # Insight callout
        if len(kol_df) > 0:
            top_kol = kol_df.iloc[0]
            st.html(f"""
            <div style="background:#FFFFFF;border-radius:16px;padding:1.2rem 1.6rem;
                        margin-bottom:1.2rem;box-shadow:0 2px 8px rgba(0,0,0,0.05);
                        display:flex;align-items:center;gap:1.2rem">
              <div style="font-size:1.9rem;font-weight:900;color:#FF9500;
                          letter-spacing:-0.02em;flex-shrink:0">
                ${kol_df['total_payment_usd'].max():,.0f}
              </div>
              <div>
                <div style="font-size:0.95rem;font-weight:700;color:#1D1D1F">
                  Highest industry payment — {top_kol.get('first_name','')} {top_kol.get('last_name','')},
                  {top_kol.get('specialty','')}
                </div>
                <div style="font-size:0.8rem;color:#6E6E73;margin-top:3px">
                  {state_full(top_kol.get('state',''))} &nbsp;·&nbsp;
                  {len(kol_df):,} diabetes KOLs identified &nbsp;·&nbsp;
                  {(kol_df['segment']=='High Value').sum():,} are High Value diabetes prescribers
                </div>
              </div>
            </div>
            """)

        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Total KOLs",      f"{len(kol_df):,}")
        m2.metric("Avg Payment",     f"${kol_df['total_payment_usd'].mean():,.0f}" if len(kol_df) else "—")
        m3.metric("Max KOL Payment", f"${kol_df['total_payment_usd'].max():,.0f}"  if len(kol_df) else "—")
        m4.metric("High Value KOLs", f"{(kol_df['segment']=='High Value').sum():,}")

        st.markdown("---")
        col_kl, col_kc = st.columns([3,2])

        with col_kl:
            st.markdown('<div class="sec">Diabetes KOLs — Speaker Bureau & Advisory Board Candidates</div>',
                        unsafe_allow_html=True)
            kd = kol_df.head(100)[[
                "last_name","first_name","credential","specialty","state","city",
                "opinion_leader_payments","total_payment_usd","fills_2022","targeting_score","segment"
            ]].copy()
            kd["state"] = kd["state"].apply(state_full)
            kd.columns = ["Last","First","Cred","Specialty","State","City",
                          "Speaker Events","Total $","Fills 2022","Score","Segment"]
            kd["Total $"]    = kd["Total $"].apply(lambda x: f"${x:,.0f}")
            kd["Fills 2022"] = kd["Fills 2022"].apply(lambda x: f"{x:,.0f}" if pd.notna(x) else "—")
            kd["Score"]      = kd["Score"].apply(lambda x: f"{x:.3f}")
            sk = kd.style.map(lambda v: {
                "High Value":  "background-color:#FFF0EF;color:#CC2200;font-weight:700",
                "Growth":      "background-color:#EDFBF1;color:#1A7A35;font-weight:700",
                "Maintenance": "background-color:#FFF8ED;color:#CC7700",
            }.get(v,""), subset=["Segment"])
            st.dataframe(sk, use_container_width=True, height=440)

        with col_kc:
            st.markdown('<div class="sec">Industry Payments by Specialty</div>',
                        unsafe_allow_html=True)
            ksp = (kol_df.groupby("specialty")
                   .agg(total_pay=("total_payment_usd","sum"))
                   .reset_index().nlargest(12,"total_pay"))
            fig_kol = px.bar(ksp, x="total_pay", y="specialty",
                             orientation="h", text="total_pay",
                             color="total_pay",
                             color_continuous_scale=["#D1E8FF","#003DA5"],
                             labels={"total_pay":"Total Payments ($)","specialty":""})
            fig_kol.update_traces(texttemplate="$%{text:,.0f}", textposition="outside")
            fig_kol.update_layout(**CHART_LAYOUT, height=400, coloraxis_showscale=False,
                                  margin=dict(t=5,b=5,l=5,r=120),
                                  xaxis=dict(gridcolor="#F5F5F7"),
                                  yaxis=dict(autorange="reversed", gridcolor="#F5F5F7"))
            st.plotly_chart(fig_kol, use_container_width=True)

            st.markdown("""
            <div class="insight">
            💡 <strong>Medical Affairs priority:</strong> KOLs with both high Rx volume and
            speaker/advisory engagement are priority candidates for Phase IV investigator
            programmes and brand ambassador initiatives.
            </div>""", unsafe_allow_html=True)

    # ──────────────────────────────────────────────────────────────────────────────
    # TAB 5 — HCP PROFILE
    # ──────────────────────────────────────────────────────────────────────────────
    with tab5:
        if len(filt) == 0:
            st.warning("No HCPs match the current filters.")
        else:
            st.markdown(
                '<div class="sec">HCP Profile Drilldown — filter in the sidebar, then select any HCP</div>',
                unsafe_allow_html=True)

            top_n = filt.head(200).reset_index(drop=True)

            # Two-column picker: name search col + quick-stats col
            pick_col, stat_col = st.columns([3, 2])
            with pick_col:
                labels = [
                    f"{'🔴' if r['segment']=='High Value' else '🟢' if r['segment']=='Growth' else '🟠' if r['segment']=='Maintenance' else '⚫'}  "
                    f"Dr {r['last_name']}, {str(r['first_name'])[:1]}.  {r['credential'] or ''}  —  "
                    f"{str(r['specialty'])[:30]}  ·  Score {r['targeting_score']:.3f}"
                    for _, r in top_n.iterrows()
                ]
                sel_idx = st.selectbox(
                    "Select HCP (type to search by name or specialty):",
                    range(len(labels)),
                    format_func=lambda i: labels[i],
                    key="profile_sel"
                )
            hcp = top_n.iloc[sel_idx]
            with stat_col:
                seg_  = hcp.get("segment","")
                sc_c  = SEG_COLORS.get(seg_,"#8E8E93")
                sc_bg = SEG_BG.get(seg_,"#F5F5F7")
                fills_ = hcp.get("fills_2022", None)
                yoy_   = hcp.get("yoy_growth_pct", None)
                st.html(f"""
                <div style="background:#F5F5F7;border-radius:12px;padding:10px 14px;
                            margin-top:4px;display:flex;gap:16px;flex-wrap:wrap">
                  <div><div style="font-size:0.6rem;color:#8E8E93;font-weight:700;text-transform:uppercase">Segment</div>
                    <span style="background:{sc_bg};color:{sc_c};padding:2px 9px;border-radius:980px;
                                 font-size:0.72rem;font-weight:700">{seg_}</span></div>
                  <div><div style="font-size:0.6rem;color:#8E8E93;font-weight:700;text-transform:uppercase">Score</div>
                    <div style="font-size:0.9rem;font-weight:700;color:#1D1D1F">{hcp.get('targeting_score',0):.3f}</div></div>
                  <div><div style="font-size:0.6rem;color:#8E8E93;font-weight:700;text-transform:uppercase">Fills 2022</div>
                    <div style="font-size:0.9rem;font-weight:700;color:#1D1D1F">{f"{fills_:,.0f}" if pd.notna(fills_) else "—"}</div></div>
                  <div><div style="font-size:0.6rem;color:#8E8E93;font-weight:700;text-transform:uppercase">YoY</div>
                    <div style="font-size:0.9rem;font-weight:700;color:{'#1A7A35' if pd.notna(yoy_) and yoy_>=0 else '#CC2200'}">{f"+{yoy_:.1f}%" if pd.notna(yoy_) and yoy_>=0 else (f"{yoy_:.1f}%" if pd.notna(yoy_) else "—")}</div></div>
                </div>
                """)

            # Derived
            tier, tier_color, tier_bg = loyalty_tier(hcp, df)
            seg_col_  = SEG_COLORS.get(str(hcp.get("segment","")), "#8E8E93")
            seg_bg_   = SEG_BG.get(str(hcp.get("segment","")), "#F5F5F7")
            is_kol    = float(hcp.get("opinion_leader_payments",0) or 0) > 0
            first_n   = str(hcp.get("first_name","") or "")
            last_n    = str(hcp.get("last_name","")  or "")
            cred      = str(hcp.get("credential","") or "")
            spec      = str(hcp.get("specialty","")  or "N/A")
            city_s    = str(hcp.get("city","")  or "")
            state_s   = state_full(hcp.get("state",""))
            npi_s     = str(int(hcp.get("npi",0) or 0))
            score     = float(hcp.get("targeting_score",0) or 0)
            vd        = int(hcp.get("volume_decile",5)  or 5)
            gd        = int(hcp.get("growth_decile",5)  or 5)
            fills     = hcp.get("fills_2022",None)
            yoy_v     = hcp.get("yoy_growth_pct",None)
            total_pay = float(hcp.get("total_payment_usd",0) or 0)
            kol_pay   = float(hcp.get("opinion_leader_payments",0) or 0)
            initials  = f"{first_n[:1]}{last_n[:1]}".upper() or "HC"
            score_pct = score * 100
            cred_str  = f", {cred}" if cred else ""
            action    = recommended_action(hcp)
            seg_label = str(hcp.get("segment",""))

            seg_badge  = f'<span class="badge" style="background:{seg_bg_};color:{seg_col_}">{seg_label.upper()}</span>'
            tier_badge = f'<span class="badge" style="background:{tier_bg};color:{tier_color};border:1px solid {tier_color}30">{tier.upper()}</span>'
            kol_badge  = '<span class="badge" style="background:#FFF8ED;color:#CC7700">&#11088; KOL / SPEAKER</span>' if is_kol else ""

            # Profile card
            st.html(f"""
            <div style="background:#FFFFFF;border-radius:18px;padding:1.8rem 2rem;
                        margin-bottom:1.2rem;position:relative;overflow:hidden;
                        box-shadow:0 4px 16px rgba(0,0,0,0.07)">
              <div style="position:absolute;left:0;top:0;bottom:0;width:4px;background:{seg_col_}"></div>
              <div style="display:flex;align-items:flex-start;gap:1.4rem;padding-left:0.5rem">
                <div style="width:68px;height:68px;border-radius:50%;
                            background:linear-gradient(135deg,#003DA5,#40AAFF);
                            display:flex;align-items:center;justify-content:center;
                            font-size:1.5rem;font-weight:800;color:white;flex-shrink:0">
                  {initials}
                </div>
                <div style="flex:1;min-width:0">
                  <div style="font-size:1.3rem;font-weight:700;color:#1D1D1F;
                              letter-spacing:-0.02em">{first_n} {last_n}{cred_str}</div>
                  <div style="color:#6E6E73;font-size:0.86rem;margin-top:3px">
                    {spec} &nbsp;&middot;&nbsp; {city_s}, {state_s}
                  </div>
                  <div style="color:#8E8E93;font-size:0.7rem;margin-top:2px;
                              font-family:monospace">NPI: {npi_s}</div>
                  <div style="margin-top:0.6rem">{seg_badge}{tier_badge}{kol_badge}</div>
                  <div style="margin-top:0.7rem;font-size:0.78rem;color:#003DA5;font-weight:600">
                    &#8594; {action}
                  </div>
                </div>
                <div style="text-align:center;background:#F5F5F7;border-radius:14px;
                            padding:1rem 1.4rem;min-width:150px;flex-shrink:0">
                  <div style="font-size:0.58rem;font-weight:700;color:#8E8E93;
                              text-transform:uppercase;letter-spacing:0.1em">Targeting Score</div>
                  <div style="font-size:2.6rem;font-weight:800;color:{seg_col_};
                              line-height:1.1;margin:4px 0">{score:.3f}</div>
                  <div style="background:#E5E5EA;border-radius:4px;height:6px;
                              margin:6px 0;overflow:hidden">
                    <div style="background:{seg_col_};width:{score_pct:.0f}%;
                                height:100%;border-radius:4px"></div>
                  </div>
                  <div style="font-size:0.62rem;color:#6E6E73">
                    Vol D{vd}/10 &nbsp;&middot;&nbsp; Grwth D{gd}/10
                  </div>
                  <div style="font-size:0.6rem;color:#8E8E93;margin-top:2px">
                    Rank #{sel_idx+1} of {len(filt):,}
                  </div>
                </div>
              </div>
            </div>
            """)

            # KPI row
            pm1, pm2, pm3, pm4, pm5 = st.columns(5)
            fills_str = f"{int(fills):,}" if pd.notna(fills) else "—"
            yoy_str   = (f"+{yoy_v:.1f}%" if yoy_v >= 0 else f"{yoy_v:.1f}%") if pd.notna(yoy_v) else "—"
            pm1.metric("Rx Fills 2022",  fills_str)
            pm2.metric("YoY Rx Growth",  yoy_str)
            pm3.metric("Total Payments", f"${total_pay:,.0f}" if total_pay > 0 else "No record")
            pm4.metric("Speaker Events", f"{int(kol_pay)} events" if kol_pay > 0 else "None")
            pm5.metric("Loyalty Tier",   tier)

            st.markdown("---")
            col_recs, col_gauge = st.columns([3,2])

            with col_recs:
                st.markdown('<div class="sec">Brand Priority Recommendations</div>',
                            unsafe_allow_html=True)
                recs_df = brand_recs(hcp)
                st.dataframe(recs_df.style.map(
                    lambda v: "color:#003DA5;font-weight:600" if "Detail" in str(v)
                    else ("color:#CC2200;font-weight:600" if "Defend" in str(v)
                    else ("color:#CC7700;font-weight:600" if "Advisory" in str(v) else "")),
                    subset=["Action"]
                ), use_container_width=True, hide_index=True, height=200)

            with col_gauge:
                st.markdown('<div class="sec">Score Components</div>', unsafe_allow_html=True)
                fig_comp = go.Figure()
                fig_comp.add_trace(go.Bar(
                    x=["Volume\nDecile","Growth\nDecile","Payment\nScore","Composite"],
                    y=[vd/10, gd/10, min(total_pay/50000,1.0), score],
                    marker_color=["#003DA5","#34C759","#FF9500", seg_col_],
                    text=[f"{v:.2f}" for v in [vd/10, gd/10, min(total_pay/50000,1.0), score]],
                    textposition="outside", textfont=dict(size=12, color="#1D1D1F"),
                ))
                fig_comp.update_layout(
                    **CHART_LAYOUT, height=220,
                    margin=dict(t=30,b=5,l=5,r=5),
                    yaxis=dict(range=[0,1.2], gridcolor="#F5F5F7", tickformat=".1f"),
                    xaxis=dict(gridcolor="rgba(0,0,0,0)"), showlegend=False,
                )
                st.plotly_chart(fig_comp, use_container_width=True)

            st.markdown("---")
            col_calls, col_brief = st.columns([3,2])

            with col_calls:
                st.markdown(
                    '<div class="sec">Simulated Call History '
                    '<span style="font-size:0.6rem;color:#8E8E93;font-weight:400;'
                    'text-transform:none">— illustrative, based on prescribing profile</span></div>',
                    unsafe_allow_html=True)
                calls_df = sim_calls(hcp.get("npi",42))
                st.dataframe(
                    calls_df.style.map(
                        lambda v: "color:#003DA5;font-weight:600" if "F2F" in str(v) or "P2P" in str(v)
                        else ("color:#34C759;font-weight:600" if "Virtual" in str(v) else ""),
                        subset=["Type"]
                    ),
                    use_container_width=True, hide_index=True
                )

            with col_brief:
                growth_word = "accelerating" if gd >= 8 else ("stable" if gd >= 5 else "declining")
                action_detail = (
                    f"As a KOL with <strong>${total_pay:,.0f}</strong> in industry engagements, "
                    "prioritise advisory board and speaker programme outreach."
                    if is_kol else
                    f"<strong>{action}</strong> on next territory visit."
                )
                priority_label = {
                    "High Value":   "🔴 MUST CALL — High Value HCP",
                    "Growth":       "🟢 SCHEDULE — Growth opportunity",
                    "Maintenance":  "🟡 MAINTAIN — Scheduled cadence",
                    "Deprioritise": "⚪ LOW PRIORITY",
                }.get(seg_label, "")

                # Visit schedule card
                p_status, p_detail, p_st_c, p_st_bg = call_due_status(hcp)
                last_c   = sim_last_call(hcp.get("npi",0))
                next_c   = last_c + timedelta(days=cadence_days(hcp))
                cad_lbl  = cadence_label(hcp)
                st.html(f"""
                <div style="background:#FFFFFF;border-radius:14px;padding:1rem 1.4rem;
                            margin:0.6rem 0;box-shadow:0 2px 8px rgba(0,0,0,0.05)">
                  <div style="font-size:0.65rem;font-weight:700;color:#8E8E93;
                              text-transform:uppercase;letter-spacing:0.1em;margin-bottom:0.6rem">
                    Visit Schedule
                  </div>
                  <div style="display:flex;gap:20px;flex-wrap:wrap">
                    <div>
                      <div style="font-size:0.6rem;color:#AEAEB2;font-weight:700;text-transform:uppercase">Last Contact</div>
                      <div style="font-size:0.9rem;font-weight:700;color:#1D1D1F">{last_c.strftime('%-d %b %Y')}</div>
                    </div>
                    <div>
                      <div style="font-size:0.6rem;color:#AEAEB2;font-weight:700;text-transform:uppercase">Next Due</div>
                      <div style="font-size:0.9rem;font-weight:700;color:{p_st_c}">{next_c.strftime('%-d %b %Y')}</div>
                    </div>
                    <div>
                      <div style="font-size:0.6rem;color:#AEAEB2;font-weight:700;text-transform:uppercase">Cadence</div>
                      <div style="font-size:0.9rem;font-weight:700;color:#1D1D1F">{cad_lbl}</div>
                    </div>
                    <div>
                      <div style="font-size:0.6rem;color:#AEAEB2;font-weight:700;text-transform:uppercase">Status</div>
                      <span style="background:{p_st_bg};color:{p_st_c};padding:3px 10px;
                                   border-radius:980px;font-size:0.72rem;font-weight:700">{p_status} · {p_detail}</span>
                    </div>
                  </div>
                </div>""")

                st.markdown(f"""
                <div class="insight" style="margin-top:0.2rem">
                <strong>Rep Action Brief</strong><br><br>
                <strong>{first_n} {last_n}</strong> is a <strong>{tier}</strong> prescriber
                with {growth_word} Rx trajectory (Vol D{vd}/10, Growth D{gd}/10).<br><br>
                {action_detail}<br><br>
                <strong>{priority_label}</strong>
                </div>
                """, unsafe_allow_html=True)

                profile_csv = pd.DataFrame([{
                    "NPI": npi_s, "Name": f"{first_n} {last_n}", "Credential": cred,
                    "Specialty": spec, "City": city_s, "State": state_s,
                    "Fills 2022": fills, "YoY Growth %": yoy_v,
                    "Volume Decile": vd, "Growth Decile": gd,
                    "Total Payments": total_pay, "Speaker Events": kol_pay,
                    "Targeting Score": score, "Segment": seg_label,
                    "Loyalty Tier": tier, "Next Action": action,
                }])
                st.markdown("<div style='margin-top:0.8rem'></div>", unsafe_allow_html=True)
                st.download_button(
                    "⬇️  Export HCP Profile",
                    profile_csv.to_csv(index=False),
                    f"hcp_profile_{last_n.lower()}_{npi_s[-4:]}.csv",
                    "text/csv", use_container_width=True
                )

