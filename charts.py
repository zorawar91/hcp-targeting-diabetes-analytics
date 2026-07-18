"""Plotly figure builders."""
import numpy as np
import plotly.graph_objects as go

from constants import SEG_COLORS, CHART_LAYOUT


def build_network_fig(net_df, label=""):
    """Plotly force-directed-style HCP influence network."""
    net_df = net_df.head(120).copy().reset_index(drop=True)
    specs  = net_df["specialty"].dropna().unique()
    n_sp   = max(len(specs), 1)
    spec_angle = {s: i * 2 * np.pi / n_sp for i, s in enumerate(specs)}

    xs, ys = [], []
    for _, row in net_df.iterrows():
        seed = int(str(int(row.get("npi", 0) or 0))[-6:]) % (2**31)
        rng  = np.random.RandomState(seed)
        ang  = spec_angle.get(row.get("specialty", ""), 0) + rng.uniform(-0.4, 0.4)
        r    = 0.4 + rng.random() * 0.6
        xs.append(r * np.cos(ang)); ys.append(r * np.sin(ang))
    net_df["_x"] = xs; net_df["_y"] = ys

    edge_x, edge_y = [], []
    for sp in list(specs)[:10]:
        grp = net_df[net_df["specialty"] == sp].nlargest(min(6, len(net_df[net_df["specialty"]==sp])), "targeting_score")
        idxs = grp.index.tolist()
        for i in range(len(idxs)):
            for j in range(i+1, min(i+3, len(idxs))):
                r1, r2 = net_df.loc[idxs[i]], net_df.loc[idxs[j]]
                edge_x += [r1["_x"], r2["_x"], None]
                edge_y += [r1["_y"], r2["_y"], None]

    fig = go.Figure()
    fig.add_trace(go.Scatter(x=edge_x, y=edge_y, mode="lines",
                             line=dict(width=0.7, color="#C8DCFF"),
                             hoverinfo="none", showlegend=False))
    for seg, color in SEG_COLORS.items():
        sd = net_df[net_df["segment"] == seg]
        if sd.empty: continue
        fig.add_trace(go.Scatter(
            x=sd["_x"], y=sd["_y"], mode="markers",
            name=seg, marker=dict(size=sd["targeting_score"]*18+5, color=color,
                                  opacity=0.82, line=dict(width=1, color="#FFF")),
            hovertemplate="<b>Dr %{customdata[0]}</b><br>%{customdata[1]}<br>Score: %{customdata[2]:.3f}<extra></extra>",
            customdata=sd[["last_name","specialty","targeting_score"]].values
        ))
    fig.update_layout(**CHART_LAYOUT, height=480,
                      xaxis=dict(showgrid=False, zeroline=False, showticklabels=False),
                      yaxis=dict(showgrid=False, zeroline=False, showticklabels=False),
                      margin=dict(l=10,r=10,t=30,b=10),
                      legend=dict(orientation="h", y=1.04, x=0),
                      title=dict(text=label, font=dict(size=11, color="#4B6A96"), x=0))
    return fig
