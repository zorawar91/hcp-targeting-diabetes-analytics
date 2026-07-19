"""Global CSS injected once at app start."""
APP_CSS = """
<style>
  #MainMenu, footer, header { visibility: hidden; }

  /* ── Sidebar: locked open ── */
  [data-testid="stAppViewContainer"] {
    display: flex !important; flex-wrap: nowrap !important; overflow: visible !important;
  }
  section[data-testid="stSidebar"] {
    flex: 0 0 22rem !important; min-width: 22rem !important; max-width: 22rem !important;
    width: 22rem !important; transform: translateX(0) !important; transition: none !important;
    display: flex !important; flex-direction: column !important;
    visibility: visible !important; overflow-y: auto !important;
    overflow-x: hidden !important; position: relative !important;
  }
  section[data-testid="stSidebar"] > div { min-width: 22rem !important; width: 22rem !important; }
  button[data-testid="stSidebarCollapseButton"], [data-testid="collapsedControl"],
  [data-testid="stSidebarCollapsedControl"], button[title="Collapse sidebar"],
  button[title="Close sidebar"], button[aria-label="Collapse sidebar"],
  button[aria-label="Close sidebar"] { display: none !important; }

  /* ── Layout ── */
  [data-testid="stMainBlockContainer"] {
    padding-top: 1.5rem !important; padding-left: 2rem !important;
    padding-right: 2rem !important; max-width: 100% !important;
  }
  html, body, [class*="css"] {
    font-family: -apple-system, BlinkMacSystemFont, "SF Pro Text",
                 "Helvetica Neue", Arial, sans-serif !important;
    -webkit-font-smoothing: antialiased !important;
    -moz-osx-font-smoothing: grayscale !important;
    font-size: 14px !important;
    color: #1D1D1F !important;
  }
  p, span, div, label { line-height: 1.6 !important; }
  h1, h2, h3 { letter-spacing: -0.02em !important; font-weight: 600 !important; }

  /* ── Page background — near-white, not blue ── */
  .stApp { background: #F5F5F7; }

  /* ── Sidebar — Apple dark charcoal ── */
  .stSidebar {
    background: #1C1C1E !important;
    border-right: 1px solid rgba(255,255,255,0.06) !important;
  }
  .stSidebar * { color: #F5F5F7 !important; }
  .stSidebar [data-testid="stSelectbox"] div,
  .stSidebar [data-testid="stSelectbox"] span,
  .stSidebar [data-testid="stSelectbox"] p,
  .stSidebar [data-baseweb="select"] div,
  .stSidebar [data-baseweb="select"] span,
  .stSidebar [data-baseweb="select"] input,
  .stSidebar [data-testid="stMultiSelect"] div,
  .stSidebar [data-testid="stMultiSelect"] span {
    color: #F5F5F7 !important; background-color: transparent !important;
  }
  .stSidebar [data-baseweb="select"] > div:first-child {
    background-color: rgba(255,255,255,0.07) !important;
    border-color: rgba(255,255,255,0.1) !important; border-radius: 10px !important;
  }
  .stSidebar [data-baseweb="popover"] * { color: #1D1D1F !important; }
  .stSidebar .stSelectbox label, .stSidebar .stSlider label, .stSidebar .stMultiSelect label {
    color: #8E8E93 !important; font-size: 0.65rem !important; font-weight: 600 !important;
    text-transform: uppercase !important; letter-spacing: 0.1em !important;
  }
  .stSidebar hr { border-color: rgba(255,255,255,0.07) !important; margin: 0.8rem 0 !important; }
  .stSidebar [data-testid="stToggle"] {
    margin-top: 0.8rem !important; padding: 0.5rem 0 0.2rem !important;
    border-top: 1px solid rgba(255,255,255,0.07) !important;
  }
  .stSidebar [data-testid="stToggle"] p,
  .stSidebar [data-testid="stToggle"] label {
    font-size: 0.78rem !important; font-weight: 500 !important;
    text-transform: none !important; letter-spacing: 0 !important; color: #EBEBF5 !important;
  }
  .stSidebar [data-testid="stSlider"] { padding-bottom: 0.6rem !important; }

  /* Sidebar buttons */
  .stSidebar .stButton > button {
    background: rgba(255,255,255,0.08) !important; color: #F5F5F7 !important;
    border: 1px solid rgba(255,255,255,0.1) !important; border-radius: 10px !important;
    font-weight: 500 !important; font-size: 0.82rem !important;
    transition: all 0.18s ease !important;
  }
  .stSidebar .stButton > button:hover {
    background: rgba(255,255,255,0.13) !important; color: #FFFFFF !important;
    border-color: rgba(255,255,255,0.18) !important;
  }

  /* Sidebar expander — keep dark on toggle */
  .stSidebar [data-testid="stExpander"],
  .stSidebar [data-testid="stExpander"] summary,
  .stSidebar [data-testid="stExpander"] details > summary,
  .stSidebar .streamlit-expanderHeader {
    background: rgba(255,255,255,0.06) !important;
    color: #EBEBF5 !important;
    border: 1px solid rgba(255,255,255,0.08) !important;
    border-radius: 8px !important;
  }
  .stSidebar [data-testid="stExpander"] summary:hover,
  .stSidebar .streamlit-expanderHeader:hover {
    background: rgba(255,255,255,0.10) !important;
  }
  .stSidebar [data-testid="stExpander"] svg {
    fill: #EBEBF5 !important;
  }

  /* ── KPI metric cards ──
     "stMetric" is the current test id; "metric-container" kept for old builds */
  div[data-testid="stMetric"], div[data-testid="metric-container"] {
    background: #FFFFFF; border-radius: 14px; padding: 1.1rem 1.3rem;
    box-shadow: 0 1px 3px rgba(0,0,0,0.05), 0 1px 2px rgba(0,0,0,0.03);
    border: 1px solid rgba(0,0,0,0.04);
    transition: box-shadow 0.2s ease, transform 0.2s ease;
    cursor: default;
  }
  div[data-testid="stMetric"]:hover, div[data-testid="metric-container"]:hover {
    box-shadow: 0 6px 20px rgba(0,0,0,0.09), 0 2px 6px rgba(0,0,0,0.04) !important;
    transform: translateY(-2px) !important;
  }
  div[data-testid="stMetric"] label, div[data-testid="metric-container"] label,
  div[data-testid="stMetric"] [data-testid="stMetricLabel"] p {
    color: #6B7280 !important; font-size: 0.68rem !important;
    font-weight: 600 !important; text-transform: uppercase !important; letter-spacing: 0.07em !important;
  }
  div[data-testid="stMetric"] div[data-testid="stMetricValue"],
  div[data-testid="metric-container"] div[data-testid="stMetricValue"] {
    font-size: 1.75rem !important; font-weight: 700 !important;
    color: #111827 !important; letter-spacing: -0.025em !important;
  }
  div[data-testid="stMetric"] [data-testid="stMetricDelta"],
  div[data-testid="metric-container"] [data-testid="stMetricDelta"] {
    font-size: 0.72rem !important;
  }

  /* ── Section labels — minimal, no heavy border ── */
  .sec {
    font-size: 0.6rem; font-weight: 700; color: #6B7280;
    text-transform: uppercase; letter-spacing: 0.14em;
    margin-bottom: 0.85rem; padding-bottom: 0.4rem;
    border-bottom: 1px solid rgba(0,0,0,0.06);
  }

  /* ── Tabs — near-invisible pill container ── */
  .stTabs [data-baseweb="tab-list"] {
    background: rgba(0,0,0,0.04); border-radius: 12px;
    padding: 3px; gap: 2px; border: none;
    box-shadow: none; margin-bottom: 1.2rem;
  }
  .stTabs [data-baseweb="tab"] {
    background: transparent; color: #6B7280;
    border-radius: 10px; font-weight: 500; font-size: 0.82rem;
    padding: 0.45rem 1rem;
    transition: background 0.15s ease, color 0.15s ease;
  }
  .stTabs [data-baseweb="tab"]:hover {
    background: rgba(255,255,255,0.65) !important; color: #111827 !important;
  }
  .stTabs [aria-selected="true"] {
    background: #FFFFFF !important; color: #001F5B !important;
    font-weight: 600 !important;
    box-shadow: 0 1px 4px rgba(0,0,0,0.1) !important;
  }

  /* ── Insight strip — minimal ── */
  .insight {
    background: rgba(0,31,91,0.03); border: none;
    border-left: 2px solid rgba(0,61,165,0.3); border-radius: 8px;
    padding: 0.85rem 1.1rem; font-size: 0.8rem;
    color: #374151; line-height: 1.65; margin-top: 1rem;
  }
  .insight strong { color: #001F5B; }

  /* ── Download button ── */
  .stDownloadButton > button {
    background: #001F5B !important; color: white !important;
    border: none !important; border-radius: 8px !important;
    font-weight: 600 !important; font-size: 0.82rem !important;
    width: 100%; padding: 0.55rem 1.2rem !important;
    transition: opacity 0.15s ease, transform 0.15s ease !important;
  }
  .stDownloadButton > button:hover {
    opacity: 0.85 !important; transform: translateY(-1px) !important;
  }

  /* ── Tables — clean, no heavy shadows ── */
  .stDataFrame {
    border-radius: 12px !important; border: 1px solid rgba(0,0,0,0.05) !important;
    box-shadow: 0 1px 3px rgba(0,0,0,0.04) !important; overflow: hidden !important;
  }

  /* ── Expander — subtle ── */
  .streamlit-expanderHeader {
    font-size: 0.78rem !important; font-weight: 500 !important;
    color: #6B7280 !important; border-radius: 8px !important;
  }

  /* ── Profile badges ── */
  .badge {
    display: inline-block; padding: 2px 10px; border-radius: 980px;
    font-size: 0.65rem; font-weight: 600; letter-spacing: 0.02em;
    margin-right: 4px; margin-top: 4px;
  }

  /* ── Smooth global interaction feel ── */
  button, [role="tab"], .stSelectbox, .stMultiSelect, .stSlider {
    transition: opacity 0.15s ease !important;
  }
  button:not([data-testid="stSidebarCollapseButton"]):hover { opacity: 0.88; }
</style>
"""
