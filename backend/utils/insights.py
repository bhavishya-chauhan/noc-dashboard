import pandas as pd
from datetime import datetime
import re

def generate_insights(incidents: list) -> dict:
    if not incidents:
        return {
            "peak_alert_time": "N/A",
            "most_affected_client": "N/A",
            "most_frequent_severity": "N/A",
            "top_recurring_issues": [],
            "sla_breach_trend": "N/A",
            "total_incidents": 0
        }

    df = pd.DataFrame(incidents)
    df['created_at'] = pd.to_datetime(df['created_at'], errors='coerce')
    df = df.dropna(subset=['created_at'])

    if df.empty:
        return {
            "peak_alert_time": "N/A",
            "most_affected_client": "N/A",
            "most_frequent_severity": "N/A",
            "top_recurring_issues": [],
            "sla_breach_trend": "N/A",
            "total_incidents": 0
        }

    # 1. Peak alert time
    df['hour'] = df['created_at'].dt.hour
    peak_hour = df['hour'].mode()
    if not peak_hour.empty:
        p_h = peak_hour.iloc[0]
        peak_alert_time = f"{p_h:02d}:00 - {(p_h+1)%24:02d}:00"
    else:
        peak_alert_time = "N/A"

    # 2. Most affected client
    if 'client' in df.columns:
        most_affected_client = df['client'].value_counts().idxmax()
        client_pct = (df['client'].value_counts().max() / len(df)) * 100
        client_insight = f"{most_affected_client} ({client_pct:.1f}%)"
    else:
        client_insight = "N/A"

    # 3. Most frequent severity
    if 'severity' in df.columns:
        most_frequent_severity = df['severity'].value_counts().idxmax()
    else:
        most_frequent_severity = "N/A"

    # 4. Top recurring issue categories (Basic Message Normalization)
    # We will strip out numbers and specific IDs to group similar errors
    if 'message' in df.columns:
        def normalize_msg(msg):
            # Remove digits and hex IDs
            m = re.sub(r'\d+', '', str(msg))
            m = re.sub(r'0x[0-9a-fA-F]+', '', m)
            # Remove UUIDs
            m = re.sub(r'[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}', '', m)
            return m.strip()[:100] # truncate to avoid huge groups

        df['normalized_msg'] = df['message'].apply(normalize_msg)
        top_issues_series = df['normalized_msg'].value_counts().head(5)
        top_recurring_issues = [{"issue": k, "count": int(v)} for k, v in top_issues_series.items()]
    else:
        top_recurring_issues = []

    # 5. SLA Breach Trend (Basic estimation for now, assumes anything > 60m is breach)
    # This requires resolved_at or ack_at
    breach_count = 0
    df['resolved_at'] = pd.to_datetime(df.get('resolved_at'), errors='coerce')
    df['resolution_time'] = (df['resolved_at'] - df['created_at']).dt.total_seconds() / 60
    
    # Calculate breaches
    if 'resolution_time' in df.columns:
        breaches = df[df['resolution_time'] > 60]
        breach_count = len(breaches)

    sla_breach_trend = f"{breach_count} SLA Breaches (TTR > 60m)"

    return {
        "peak_alert_time": peak_alert_time,
        "most_affected_client": client_insight,
        "most_frequent_severity": most_frequent_severity,
        "top_recurring_issues": top_recurring_issues,
        "sla_breach_trend": sla_breach_trend,
        "total_incidents": len(df)
    }
