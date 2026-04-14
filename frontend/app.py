import streamlit as st
import pandas as pd
import requests
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime, timedelta, time

API_BASE = "http://localhost:8000"

st.set_page_config(page_title="IAMOPS NOC Dashboard", layout="wide", page_icon="📡")

# Session State Initialization
if "f_severities" not in st.session_state: st.session_state.f_severities = []
if "f_statuses" not in st.session_state: st.session_state.f_statuses = []
if "tta_threshold" not in st.session_state: st.session_state.tta_threshold = 0
if "ttr_threshold" not in st.session_state: st.session_state.ttr_threshold = 0
if "search_query" not in st.session_state: st.session_state.search_query = ""

# Sidebar Filters
st.sidebar.markdown("<h1 style='font-size: 3rem; margin-bottom: 10px;'>IAMOPS NOC</h1>", unsafe_allow_html=True)
st.sidebar.markdown("### Filters")

CLIENTS = ["All Clients", "Spinomenal", "Mobideo", "Filuet", "The5ers", "Delek", "Duve"]
selected_client = st.sidebar.selectbox("Select Client", CLIENTS, index=0)

# Multi-select filters
f_severities = st.sidebar.multiselect("Severities", ["sev1", "sev2"], format_func=lambda x: "🔴 sev1" if x == "sev1" else "🟠 sev2")
f_statuses = st.sidebar.multiselect("Statuses", ["ACK", "RES"], format_func=lambda x: "⏳ ACK" if x == "ACK" else "✅ RES")

# Time Presets
time_preset = st.sidebar.selectbox("Time Range", ["Last 24h", "Last 7 days", "Last 30 days", "Custom range"], index=1)

start_date_str = None
end_date_str = None
now = datetime.now()

if time_preset == "Last 24h":
    start_dt = now - timedelta(days=1)
    end_dt = now
elif time_preset == "Last 7 days":
    start_dt = now - timedelta(days=7)
    end_dt = now
elif time_preset == "Last 30 days":
    start_dt = now - timedelta(days=30)
    end_dt = now
else:
    # Custom Date Range
    c1, c2 = st.sidebar.columns(2)
    with c1: start_d = st.date_input("Start Date", value=now.date() - timedelta(days=7))
    with c2: end_d = st.date_input("End Date", value=now.date())
    
    t1, t2 = st.sidebar.columns(2)
    with t1: start_t = st.time_input("Start Time", value=time(0, 0))
    with t2: end_t = st.time_input("End Time", value=now.time())
    
    start_dt = datetime.combine(start_d, start_t)
    end_dt = datetime.combine(end_d, end_t)

start_date_str = start_dt.strftime("%Y-%m-%d %H:%M:%S")
end_date_str = end_dt.strftime("%Y-%m-%d %H:%M:%S")

st.sidebar.divider()
auto_refresh = st.sidebar.checkbox("Auto-Refresh API", value=True)
if st.sidebar.button("↻ Force Refresh", use_container_width=True):
    st.rerun()

# ---------------------------------------------------------
# Data Fetching
# ---------------------------------------------------------
@st.cache_data(ttl=60 if auto_refresh else 3600)
def fetch_data(client, start, end, severities, statuses, tta, ttr, search):
    params = {"limit": 10000}
    if client != "All Clients": params["client"] = client
    if start: params["start_date"] = start
    if end: params["end_date"] = end
    if severities: params["severities"] = severities
    if statuses: params["statuses"] = statuses
    if tta > 0: params["tta_gt_min"] = tta
    if ttr > 0: params["ttr_gt_min"] = ttr
    if search: params["search"] = search
    
    incidents, metrics, insights = [], {}, {}
    try:
        res_inc = requests.get(f"{API_BASE}/incidents", params=params)
        if res_inc.status_code == 200: incidents = res_inc.json().get("data", [])
        
        res_met = requests.get(f"{API_BASE}/metrics", params=params)
        if res_met.status_code == 200: metrics = res_met.json()
            
        res_ins = requests.get(f"{API_BASE}/insights", params=params)
        if res_ins.status_code == 200: insights = res_ins.json()
    except Exception as e:
        st.error(f"Backend Connection Error: {e}")
        
    return incidents, metrics, insights

incidents, metrics, insights = fetch_data(
    selected_client, start_date_str, end_date_str,
    f_severities, f_statuses, 
    st.session_state.tta_threshold, st.session_state.ttr_threshold, 
    st.session_state.search_query
)

# Convert to DataFrame for easy charting
df = pd.DataFrame(incidents)
if not df.empty:
    df["created_at"] = pd.to_datetime(df["created_at"])
    df["date"] = df["created_at"].dt.date
    if "resolved_at" in df.columns:
        df["resolved_at"] = pd.to_datetime(df["resolved_at"])
    if "ack_at" in df.columns:
        df["ack_at"] = pd.to_datetime(df["ack_at"])

# ---------------------------------------------------------
# UI Tabs
# ---------------------------------------------------------
t_overview, t_trends, t_heatmap, t_sla, t_reports = st.tabs([
    "🧭 Overview", "📊 Trends", "🔥 Heatmap", "📈 SLA & Performance", "📄 Reports Mode"
])

# ---------------------------------------------------------
# TAB 1: OVERVIEW
# ---------------------------------------------------------
with t_overview:
    st.subheader(f"Overview: {selected_client if selected_client != 'All Clients' else 'Global'}")
    
    if metrics:
        m1, m2, m3, m4, m5 = st.columns(5)
        with m1: st.metric("TOTAL INCIDENTS", insights.get("total_incidents", 0))
        with m2: st.metric("AVG MTTR", f"{metrics.get('avg_mttr', 0)}")
        with m3: st.metric("SLA COMPLIANCE", f"{metrics.get('sla_compliance', 0)}%")
        with m4: st.metric("S1 CRITICAL", metrics.get("s1_critical", 0))
        with m5: st.metric("S2 WARNING", metrics.get("s2_warning", 0))
    
    st.markdown("### 🧠 Key Insights")
    if insights:
        i1, i2, i3, i4 = st.columns(4)
        i1.info(f"**Peak Alert Time:**\n{insights.get('peak_alert_time', 'N/A')}")
        i2.info(f"**Most Affected Client:**\n{insights.get('most_affected_client', 'N/A')}")
        i3.info(f"**Top Severity:**\n{insights.get('most_frequent_severity', 'N/A')}")
        i4.info(f"**SLA Trend:**\n{insights.get('sla_breach_trend', 'N/A')}")
    
    st.divider()
    st.markdown("### Recent Incidents")
    if not df.empty:
        display_df = df[["client", "id", "message", "severity", "status", "created_at", "ack_at", "resolved_at"]].copy()
        display_df.columns = ["Client", "ID", "Message", "Severity", "Status", "Created", "ACK At", "Resolved At"]
        display_df["Severity"] = display_df["Severity"].map({"sev1": "🔴 sev1", "sev2": "🟠 sev2"})
        display_df["Status"] = display_df["Status"].map({"RES": "✅ RES", "ACK": "⏳ ACK"})
        st.dataframe(display_df, use_container_width=True, hide_index=True, column_config={
            "ACK At": st.column_config.DatetimeColumn("ACK At", format="YYYY-MM-DD HH:mm:ss"),
            "Resolved At": st.column_config.DatetimeColumn("Resolved At", format="YYYY-MM-DD HH:mm:ss"),
            "Created": st.column_config.DatetimeColumn("Created", format="YYYY-MM-DD HH:mm:ss"),
        })

# ---------------------------------------------------------
# TAB 2: TRENDS
# ---------------------------------------------------------
with t_trends:
    st.markdown("### Time-Based Alert Trends")
    if not df.empty:
        time_diff = (end_dt - start_dt).days
        default_grouping = "Day"
        if time_diff <= 2: default_grouping = "Hour"
        elif time_diff > 30: default_grouping = "Week"
            
        group_by = st.selectbox("Group alerts by (Auto-calculated but can override):", ["Hour", "Day", "Week", "Month"], index=["Hour", "Day", "Week", "Month"].index(default_grouping))
        
        freq_map = {"Hour": "h", "Day": "D", "Week": "W", "Month": "ME"}
        freq = freq_map[group_by]
        
        # Group by freq
        df_group = df.groupby(pd.Grouper(key='created_at', freq=freq)).size().reset_index(name='count')
        
        fig_bar = px.bar(df_group, x="created_at", y="count", title=f"Alerts grouped by {group_by}")
        st.plotly_chart(fig_bar, use_container_width=True)
    else:
        st.info("No data available for trends.")

# ---------------------------------------------------------
# TAB 3: HEATMAP
# ---------------------------------------------------------
with t_heatmap:
    st.markdown("### Incident Heatmap")
    if not df.empty:
        df_heat = df.copy()
        df_heat['hour'] = df_heat['created_at'].dt.hour
        df_heat['weekday'] = df_heat['created_at'].dt.day_name()
        
        # Order days
        days_order = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']
        heat_data = df_heat.groupby(['weekday', 'hour']).size().reset_index(name='count')
        
        heat_pivot = heat_data.pivot(index='weekday', columns='hour', values='count').reindex(days_order).fillna(0)
        
        # Need to ensure all 24 hours exist
        for h in range(24):
            if h not in heat_pivot.columns:
                heat_pivot[h] = 0
        heat_pivot = heat_pivot.sort_index(axis=1)
        
        fig_heat = px.imshow(heat_pivot, 
                            labels=dict(x="Hour of Day", y="Day of Week", color="Alerts"),
                            x=heat_pivot.columns,
                            y=heat_pivot.index,
                            color_continuous_scale="Reds",
                            title="Heatmap of Alerts by Weekday and Hour")
        st.plotly_chart(fig_heat, use_container_width=True)
    else:
        st.info("No data available for heatmap.")

# ---------------------------------------------------------
# TAB 4: SLA & PERFORMANCE
# ---------------------------------------------------------
with t_sla:
    st.markdown("### Performance Trends & Lifecycle")
    if not df.empty:
        df_sla = df.copy()
        df_sla['ttr_min'] = (df_sla['resolved_at'] - df_sla['created_at']).dt.total_seconds() / 60
        df_sla['tta_min'] = (df_sla['ack_at'] - df_sla['created_at']).dt.total_seconds() / 60
        df_sla['date_only'] = df_sla['created_at'].dt.date
        
        sla_grouped = df_sla.groupby('date_only').agg(
            avg_ttr=('ttr_min', 'mean'),
            avg_tta=('tta_min', 'mean'),
            breaches=('ttr_min', lambda x: (x > 60).sum())
        ).reset_index()
        
        c1, c2 = st.columns(2)
        with c1:
            fig_ttr = px.line(sla_grouped, x='date_only', y='avg_ttr', title="MTTR Trend (Minutes)", markers=True)
            st.plotly_chart(fig_ttr, use_container_width=True)
        with c2:
            fig_breach = px.bar(sla_grouped, x='date_only', y='breaches', title="SLA Breaches (TTR > 60m)", color_discrete_sequence=['red'])
            st.plotly_chart(fig_breach, use_container_width=True)
            
        st.markdown("### Incident Lifecycle Analytics")
        # Creating a simple funnel
        created_c = len(df_sla)
        ack_c = df_sla['ack_at'].notna().sum()
        res_c = df_sla['resolved_at'].notna().sum()
        
        funnel_data = pd.DataFrame([
            dict(number=created_c, stage='Created'),
            dict(number=ack_c, stage='Acknowledged'),
            dict(number=res_c, stage='Resolved')
        ])
        fig_funnel = px.funnel(funnel_data, x='number', y='stage')
        st.plotly_chart(fig_funnel, use_container_width=True)
    else:
        st.info("No data available for SLA tracking.")

# ---------------------------------------------------------
# TAB 5: REPORTS MODE
# ---------------------------------------------------------
with t_reports:
    st.markdown("### Export & Reporting")
    report_mode = st.toggle("Enable Report Mode (Freezes Data to Selected Period)")
    
    if report_mode:
        st.success(f"Report Mode Active - Period: {start_dt.strftime('%Y-%m-%d')} to {end_dt.strftime('%Y-%m-%d')}")
        
        st.markdown("#### Summary Metrics")
        if metrics:
            rm1, rm2, rm3, rm4 = st.columns(4)
            with rm1: st.metric("Total Alerts", insights.get("total_incidents", 0))
            with rm2: st.metric("MTTR", f"{metrics.get('avg_mttr', 0)}")
            with rm3: st.metric("SLA %", f"{metrics.get('sla_compliance', 0)}%")
            with rm4: st.metric("Noisy Client", insights.get('most_affected_client', 'N/A').split('(')[0])
        
        st.markdown("#### Top 5 Recurring Issues")
        if insights and 'top_recurring_issues' in insights:
            for issue in insights['top_recurring_issues']:
                st.markdown(f"- **{issue['count']} alerts**: `{issue['issue']}`")
                
        # Exports
        st.markdown("#### Generate Documents")
        params_str = [f"start_date={start_date_str}", f"end_date={end_date_str}"]
        if selected_client != "All Clients": params_str.append(f"client={selected_client}")
        for s in f_severities: params_str.append(f"severities={s}")
        for s in f_statuses: params_str.append(f"statuses={s}")
        qs = "&".join(params_str)
        
        col_csv, col_pdf, _ = st.columns([1, 1, 4])
        with col_csv: st.link_button("📥 Download Data (CSV)", url=f"{API_BASE}/export/csv?{qs}", use_container_width=True)
        with col_pdf: st.link_button("📄 Download Smart Report (PDF)", url=f"{API_BASE}/export/pdf?{qs}", use_container_width=True)
    else:
        st.info("Toggle 'Report Mode' to finalize data and generate downloads.")
