import streamlit as st
import pandas as pd
import requests
import plotly.express as px
from datetime import datetime, timedelta, time

# Configuration
API_BASE = "http://localhost:8000"

st.set_page_config(page_title="IAMOPS NOC Dashboard", layout="wide")

# Sidebar
st.sidebar.markdown("<h1 style='font-size: 5rem; margin-bottom: -10px;'>IAMOPS</h1>", unsafe_allow_html=True)
CLIENTS = ["All Clients", "Spinomenal", "Mobideo", "Filuet", "The5ers", "Delek", "Duve"]
selected_client = st.sidebar.selectbox(
    "Select Client",
    CLIENTS,
    index=0
)

# Session State Initialization
if "f_severities" not in st.session_state: st.session_state.f_severities = []
if "f_statuses" not in st.session_state: st.session_state.f_statuses = []
if "tta_threshold" not in st.session_state: st.session_state.tta_threshold = 0
if "ttr_threshold" not in st.session_state: st.session_state.ttr_threshold = 0
if "search_query" not in st.session_state: st.session_state.search_query = ""

# Initialize Date/Time if not present
if "start_d" not in st.session_state:
    st.session_state.start_d = (datetime.now() - timedelta(days=7)).date()
if "start_t" not in st.session_state:
    st.session_state.start_t = time(0, 0)
if "end_d" not in st.session_state:
    st.session_state.end_d = datetime.now().date()
if "end_t" not in st.session_state:
    st.session_state.end_t = datetime.now().time()


# Top Header + Global Controls
col_title, col_controls = st.columns([1, 2.5])

with col_title:
    safe_client_name = selected_client if selected_client != "All Clients" else "Global"
    st.subheader(f"{safe_client_name} Overview")
    st.caption(f"Updated {datetime.now().strftime('%H:%M:%S')}")

with col_controls:
    # 4 columns for Date/Time + 1 for Actions
    c1, c2, c3, c4, c5 = st.columns([1, 0.8, 1, 0.8, 0.8], vertical_alignment="bottom")
    
    with c1:
        st.date_input("Start Date", key="start_d")
    with c2:
        st.time_input("Start Time", key="start_t")
    with c3:
        # Use a large max_value to allow picking future dates if the user needs to
        st.date_input("End Date", key="end_d")
    with c4:
        st.time_input("End Time", key="end_t")
    with c5:
        auto_refresh = st.checkbox("Auto-Refresh", value=True)
        if st.button("↻ Refresh", use_container_width=True):
            st.rerun()

# Combine Date and Time from session state
start_dt = datetime.combine(st.session_state.start_d, st.session_state.start_t)
end_dt = datetime.combine(st.session_state.end_d, st.session_state.end_t)

start_date_str = start_dt.strftime("%Y-%m-%d %H:%M:%S")
end_date_str = end_dt.strftime("%Y-%m-%d %H:%M:%S")

# ---------------------------------------------------------
# Data Fetching
# ---------------------------------------------------------
@st.cache_data(ttl=60)
def fetch_metrics(client, start, end, severities, statuses, tta, ttr, search):
    params = {}
    if client != "All Clients": params["client"] = client
    if start: params["start_date"] = start
    if end: params["end_date"] = end
    if severities: params["severities"] = severities
    if statuses: params["statuses"] = statuses
    if tta > 0: params["tta_gt_min"] = tta
    if ttr > 0: params["ttr_gt_min"] = ttr
    if search: params["search"] = search
    try:
        res = requests.get(f"{API_BASE}/metrics", params=params)
        return res.json() if res.status_code == 200 else None
    except: return None

@st.cache_data(ttl=60)
def fetch_incidents(client, start, end, severities, statuses, tta, ttr, search):
    params = {"limit": 100}
    if client != "All Clients": params["client"] = client
    if start: params["start_date"] = start
    if end: params["end_date"] = end
    if severities: params["severities"] = severities
    if statuses: params["statuses"] = statuses
    if tta > 0: params["tta_gt_min"] = tta
    if ttr > 0: params["ttr_gt_min"] = ttr
    if search: params["search"] = search
    try:
        res = requests.get(f"{API_BASE}/incidents", params=params)
        return res.json().get("data", []) if res.status_code == 200 else []
    except: return []

metrics = fetch_metrics(
    selected_client, start_date_str, end_date_str,
    st.session_state.f_severities, st.session_state.f_statuses, 
    st.session_state.tta_threshold, st.session_state.ttr_threshold, 
    st.session_state.search_query
)

incidents = fetch_incidents(
    selected_client, start_date_str, end_date_str,
    st.session_state.f_severities, st.session_state.f_statuses, 
    st.session_state.tta_threshold, st.session_state.ttr_threshold, 
    st.session_state.search_query
)

# Stats Rows

if metrics:
    m1, m2, m3, m4, m5 = st.columns(5)
    with m1: st.metric("ACTIVE INCIDENTS", metrics["active_incidents"], delta=f"{metrics['active_incidents_change']}%", delta_color="inverse")
    with m2: st.metric("AVG MTTR", f"{metrics['avg_mttr']}m", delta=f"{metrics['avg_mttr_change']}m", delta_color="inverse")
    with m3: st.metric("SLA COMPLIANCE", f"{metrics['sla_compliance']}%", delta="Stable")
    with m4: st.metric("S1 CRITICAL", metrics["s1_critical"])
    with m5: st.metric("S2 WARNING", metrics["s2_warning"])
else:
    st.error("Stats unavailable. Check backend connection.")

st.markdown("<br>", unsafe_allow_html=True)
c1, c2 = st.columns([1, 2])
if incidents:
    df = pd.DataFrame(incidents)
    df["created_at"] = pd.to_datetime(df["created_at"])
    df["date"] = df["created_at"].dt.date
    with c1:
        st.subheader("Severity Distribution")
        sc = df["severity"].value_counts().reset_index()
        sc.columns = ["severity", "count"]
        fig_pie = px.pie(sc, names="severity", values="count", color="severity", color_discrete_map={"sev1": "#ef4444", "sev2": "#f59e0b"}, hole=0.6)
        st.plotly_chart(fig_pie, use_container_width=True)
    with c2:
        st.subheader("Alert Trend")
        dc = df.groupby("date").size().reset_index(name="count")
        fig_line = px.line(dc, x="date", y="count")
        st.plotly_chart(fig_line, use_container_width=True)

# Incidents Table Section
st.divider()
st.subheader("Recent Incidents")
t_col1, t_col2 = st.columns([7, 3])
with t_col1:
    st.text_input(
        "🔍 Search incidents...", 
        placeholder="Search ID or message...", 
        label_visibility="collapsed",
        key="search_query"
    )

with t_col2:
    e1, e2, e3 = st.columns(3)
    with e1:
        with st.popover("Filters", use_container_width=True):
            st.markdown("### Advanced Filters")
            st.multiselect("Severities", ["sev1", "sev2"], format_func=lambda x: "🔴 sev1 (Critical)" if x == "sev1" else "🟠 sev2 (Warning)", key="f_severities")
            st.multiselect("Statuses", ["ACK", "RES"], format_func=lambda x: "⏳ Acknowledged" if x == "ACK" else "✅ Resolved", key="f_statuses")
            st.divider()
            st.markdown("**Performance Thresholds**")
            st.number_input("TTA > (min)", value=0, min_value=0, key="tta_threshold")
            st.number_input("TTR > (min)", value=0, min_value=0, key="ttr_threshold")

    # Exports
    params_str = [f"start_date={start_date_str}", f"end_date={end_date_str}"]
    if selected_client != "All Clients": params_str.append(f"client={selected_client}")
    if st.session_state.search_query: params_str.append(f"search={st.session_state.search_query}")
    for s in st.session_state.f_severities: params_str.append(f"severities={s}")
    for s in st.session_state.f_statuses: params_str.append(f"statuses={s}")
    if st.session_state.tta_threshold > 0: params_str.append(f"tta_gt_min={st.session_state.tta_threshold}")
    if st.session_state.ttr_threshold > 0: params_str.append(f"ttr_gt_min={st.session_state.ttr_threshold}")
    qs = "&".join(params_str)
    with e2: st.link_button("📥 CSV", url=f"{API_BASE}/export/csv?{qs}", use_container_width=True)
    with e3: st.link_button("📄 PDF", url=f"{API_BASE}/export/pdf?{qs}", use_container_width=True)

# Render Table
if incidents:
    display_df = pd.DataFrame(incidents)
    display_df = display_df[["client", "id", "message", "severity", "status", "created_at", "ack_at", "resolved_at", "notes"]]
    display_df.columns = ["Client", "Incident ID", "Message", "Severity", "Status", "Created (IST)", "ACK At (IST)", "Resolved At (IST)", "Notes"]
    display_df["Severity"] = display_df["Severity"].map({"sev1": "🔴 sev1", "sev2": "🟠 sev2"})
    display_df["Status"] = display_df["Status"].map({"RES": "✅ RES", "ACK": "⏳ ACK"})
    st.dataframe(display_df, use_container_width=True, hide_index=True, column_config={
        "Message": st.column_config.TextColumn("Message", width="large"),
        "Client": st.column_config.TextColumn("Client", width="small"),
        "Incident ID": st.column_config.TextColumn("Incident ID", width="small"),
        "Severity": st.column_config.TextColumn("Severity", width="small"),
        "Status": st.column_config.TextColumn("Status", width="small"),
    })
else:
    st.info("No incidents found matching current filters.")
