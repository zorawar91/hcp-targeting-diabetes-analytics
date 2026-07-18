"""Static constants: geography, colours, cadences, market data, roles."""
# ── STATE NAMES ────────────────────────────────────────────────────────────────
STATE_NAMES = {
    "AL":"Alabama","AK":"Alaska","AZ":"Arizona","AR":"Arkansas","CA":"California",
    "CO":"Colorado","CT":"Connecticut","DE":"Delaware","FL":"Florida","GA":"Georgia",
    "HI":"Hawaii","ID":"Idaho","IL":"Illinois","IN":"Indiana","IA":"Iowa",
    "KS":"Kansas","KY":"Kentucky","LA":"Louisiana","ME":"Maine","MD":"Maryland",
    "MA":"Massachusetts","MI":"Michigan","MN":"Minnesota","MS":"Mississippi",
    "MO":"Missouri","MT":"Montana","NE":"Nebraska","NV":"Nevada","NH":"New Hampshire",
    "NJ":"New Jersey","NM":"New Mexico","NY":"New York","NC":"North Carolina",
    "ND":"North Dakota","OH":"Ohio","OK":"Oklahoma","OR":"Oregon","PA":"Pennsylvania",
    "RI":"Rhode Island","SC":"South Carolina","SD":"South Dakota","TN":"Tennessee",
    "TX":"Texas","UT":"Utah","VT":"Vermont","VA":"Virginia","WA":"Washington",
    "WV":"West Virginia","WI":"Wisconsin","WY":"Wyoming","DC":"District of Columbia",
    "PR":"Puerto Rico","GU":"Guam","VI":"Virgin Islands",
}

def state_full(abbrev):
    return STATE_NAMES.get(str(abbrev).upper(), str(abbrev))

# ── CONSTANTS ──────────────────────────────────────────────────────────────────
SEG_COLORS = {
    "High Value":   "#C0392B",
    "Growth":       "#1A7A40",
    "Maintenance":  "#B45309",
    "Deprioritise": "#6B7280",
}
SEG_BG = {
    "High Value":   "#FEF2F2",
    "Growth":       "#F0FDF4",
    "Maintenance":  "#FFFBEB",
    "Deprioritise": "#F9FAFB",
}

IQVIA_BLUE = "#003DA5"

US_REGIONS = {
    "Northeast": ["CT","ME","MA","NH","RI","VT","NY","NJ","PA","DC","MD","DE"],
    "Southeast": ["AL","AR","FL","GA","KY","LA","MS","NC","SC","TN","VA","WV"],
    "Midwest":   ["IL","IN","IA","KS","MI","MN","MO","NE","ND","OH","SD","WI"],
    "Southwest": ["AZ","NM","OK","TX"],
    "West":      ["AK","CA","CO","HI","ID","MT","NV","OR","UT","WA","WY"],
}

CHART_LAYOUT = dict(
    paper_bgcolor="#FFFFFF", plot_bgcolor="#FFFFFF",
    font=dict(color="#374151",
              family='-apple-system,BlinkMacSystemFont,"SF Pro Display","Helvetica Neue",sans-serif'),
    hoverlabel=dict(bgcolor="#FFFFFF", bordercolor="#E5E7EB",
                    font=dict(size=12, color="#111827")),
)
# Reusable axis style — merge into update_layout calls individually
_AXIS = dict(gridcolor="#F3F4F6", linecolor="#F3F4F6",
             tickfont=dict(size=11, color="#9CA3AF"))

# ── CALL CADENCE ───────────────────────────────────────────────────────────────
CALL_CADENCE_DAYS = {
    "High Value":   28,   # Every 4 weeks  — defend Rx share
    "Growth":       42,   # Every 6 weeks  — convert & grow
    "Maintenance":  84,   # Every 12 weeks — keep warm
    "Deprioritise": 180,  # Every 6 months — minimal touch
}
KOL_CADENCE_DAYS = 21    # Every 3 weeks  — speaker / advisory board
# ── ADVANCED ANALYTICS HELPERS ─────────────────────────────────────────────────

# CDC age-adjusted T2D prevalence by state (%) — 2022
CDC_T2D_PREV = {
    "AL":13.8,"AK":7.1,"AZ":10.8,"AR":13.2,"CA":9.5,"CO":7.5,"CT":9.4,
    "DE":10.3,"FL":11.7,"GA":12.1,"HI":8.7,"ID":8.8,"IL":11.0,"IN":12.1,
    "IA":9.1,"KS":10.5,"KY":14.0,"LA":13.6,"ME":9.9,"MD":10.1,"MA":8.7,
    "MI":11.6,"MN":8.0,"MS":14.8,"MO":11.6,"MT":7.4,"NE":9.2,"NV":10.7,
    "NH":9.2,"NJ":10.0,"NM":11.3,"NY":10.5,"NC":11.6,"ND":8.5,"OH":12.0,
    "OK":13.2,"OR":8.6,"PA":11.2,"RI":10.0,"SC":13.1,"SD":9.0,"TN":13.8,
    "TX":11.4,"UT":7.9,"VT":8.2,"VA":10.2,"WA":8.6,"WV":15.0,"WI":9.5,
    "WY":7.8,"DC":10.5,
}

CALL_COST_USD   = 180   # estimated cost per field sales call
REV_PER_FILL    = 45    # net revenue per branded Rx fill (USD)

# ── PERSONA ROLE STATE ─────────────────────────────────────────────────────────
ROLES = {
    "Sales Rep":         {"icon":"👤","scope":"Territory · City-level",    "desc":"Your assigned territory — city-level HCP targeting"},
    "Area Manager":      {"icon":"👥","scope":"Area · Multi-state",         "desc":"Team performance across your area states"},
    "Regional Manager":  {"icon":"🏢","scope":"Region · Multi-region",      "desc":"Cross-region portfolio and pipeline oversight"},
    "Head of Sales":     {"icon":"🎯","scope":"National · All regions",      "desc":"National strategy and quarterly call volume targets"},
}
