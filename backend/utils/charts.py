import plotly.express as px
import pandas as pd

def generate_charts_for_pdf(incidents):
    df = pd.DataFrame(incidents)

    if df.empty:
        return None, None

    # Ensure required columns exist
    required_cols = ["created_at", "severity"]
    for col in required_cols:
        if col not in df.columns:
            print(f"Missing column: {col}")
            return None, None

    # Convert datetime properly
    df["created_at"] = pd.to_datetime(df["created_at"], errors="coerce")
    df = df.dropna(subset=["created_at"])

    # FIX: clean date (no weird timestamps)
    # Decide granularity based on data range
    time_range = df["created_at"].max() - df["created_at"].min()

    if time_range.days == 0:
        freq = "H"   # same day → hourly view
    else:
        freq = "D"   # multiple days → daily view

    # --------------------------------------------------
    # 1. Pie Chart (Severity)
    # --------------------------------------------------
    severity_counts = df["severity"].value_counts().reset_index()
    severity_counts.columns = ["severity", "count"]

    fig_pie = px.pie(
        severity_counts,
        names="severity",
        values="count",
        title="Severity Distribution",
        color="severity",
        color_discrete_map={"sev1": "#ef4444", "sev2": "#f59e0b"},
        hole=0.4
    )

    fig_pie.update_layout(
        width=400,
        height=300,
        margin=dict(l=10, r=10, t=40, b=10)
    )

    # 2. Line Chart (Trend)
    
    date_counts = (
        df.groupby(pd.Grouper(key="created_at", freq=freq))
        .size()
        .reset_index(name="count")
        .sort_values("created_at")  # FIXED: column is created_at
    )

    fig_line = px.line(
        date_counts,
        x="created_at", # FIXED
        y="count",
        title="Alert Trend"
    )

    fig_line.update_traces(mode="lines+markers")

    fig_line.update_layout(
        width=500,
        height=300,
        margin=dict(l=10, r=10, t=40, b=10)
    )

    #Clean X-axis format
    if freq == "H":
        fig_line.update_xaxes(tickformat="%H:%M\n%d %b")
    else:
        fig_line.update_xaxes(tickformat="%Y-%m-%d")
        
    #fig_line.update_xaxes(tickformat="%Y-%m-%d")

    # --------------------------------------------------
    # Convert to images (for PDF)
    # --------------------------------------------------
    try:
        import plotly.io as pio

        pie_img = pio.to_image(fig_pie, format="png", scale=2)
        line_img = pio.to_image(fig_line, format="png", scale=2)

        return pie_img, line_img

    except Exception as e:
        print("Kaleido error (install with pip install kaleido):", e)
        return None, None


# import plotly.express as px
# import plotly.graph_objects as go
# import pandas as pd
# from datetime import datetime

# def generate_charts_for_pdf(incidents):
#     df = pd.DataFrame(incidents)
    
#     if df.empty:
#         return None, None
        
#     df['created_at'] = pd.to_datetime(df['created_at'])
#     df['date'] = df['created_at'].dt.date
    
#     # 1. Pie Chart
#     severity_counts = df['severity'].value_counts().reset_index()
#     severity_counts.columns = ['severity', 'count']
    
#     color_discrete_map = {'sev1': '#ef4444', 'sev2': '#f59e0b'}
    
#     fig_pie = px.pie(severity_counts, names='severity', values='count', 
#                      color='severity', color_discrete_map=color_discrete_map,
#                      title="Severity Distribution")
#     fig_pie.update_layout(width=400, height=300)
    
#     # 2. Line Chart
#     date_counts = df.groupby('date').size().reset_index(name='count')
#     fig_line = px.line(date_counts, x='date', y='count', title="Alert Trend")
#     fig_line.update_traces(mode='lines+markers')
#     fig_line.update_layout(width=500, height=300)
    
#     try:
#         import plotly.io as pio
#         pie_img = pio.to_image(fig_pie, format="png")
#         line_img = pio.to_image(fig_line, format="png")
#         return pie_img, line_img
#     except Exception as e:
#         print("Error generating images, make sure kaleido is installed:", e)
#         return None, None
