import csv
import io
from reportlab.lib.pagesizes import letter, landscape
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, Image
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet
import base64

def generate_csv(incidents: list) -> str:
    output = io.StringIO()
    writer = csv.DictWriter(output, fieldnames=["client", "id", "message", "severity", "status", "created_at", "ack_at", "resolved_at", "notes"])
    writer.writeheader()
    for incident in incidents:
        writer.writerow({
            "client": incident["client"],
            "id": incident["id"],
            "message": incident["message"],
            "severity": incident["severity"],
            "status": incident["status"],
            "created_at": incident["created_at"],
            "ack_at": incident.get("ack_at", ""),
            "resolved_at": incident.get("resolved_at", ""),
            "notes": incident.get("notes", "")
        })
    return output.getvalue()

def generate_pdf(incidents: list, metrics: dict, insights: dict, pie_img_bytes=None, line_img_bytes=None, start_date=None, end_date=None, shift=None, custom_start_time=None, custom_end_time=None) -> bytes:
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=landscape(letter), rightMargin=30, leftMargin=30, topMargin=30, bottomMargin=30)
    elements = []
    styles = getSampleStyleSheet()
    
    title_text = "IAMOPS NOC Report"
    if start_date and end_date:
        title_text += f"<br/><font size=14>Period: {start_date} to {end_date}</font>"
    elif start_date:
        title_text += f"<br/><font size=14>Period: From {start_date}</font>"
    elif end_date:
        title_text += f"<br/><font size=14>Period: Until {end_date}</font>"
        
    if shift and shift.lower() not in ['all', 'all shifts']:
        shift_disp = shift.title()
        if shift.lower() == 'custom' and custom_start_time and custom_end_time:
            shift_disp = f"Custom ({custom_start_time} - {custom_end_time})"
        title_text += f"<br/><font size=12>Shift: {shift_disp}</font>"

    title = Paragraph(title_text, styles['Title'])
    elements.append(title)
    elements.append(Spacer(1, 12))
    
    # 1. Summary Metrics
    elements.append(Paragraph("1. Summary Metrics", styles['Heading2']))
    metrics_data = [
        ["Total Alerts", "Avg MTTR (min)", "SLA Compliance", "S1 Critical", "S2 Warning"],
        [str(insights.get('total_incidents', 0)), str(metrics['avg_mttr']), f"{metrics['sla_compliance']}%", str(metrics['s1_critical']), str(metrics['s2_warning'])]
    ]
    t_metrics = Table(metrics_data, colWidths=[140]*5)
    t_metrics.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), colors.Color(red=(240/255.0), green=(242/255.0), blue=(246/255.0))),
        ('TEXTCOLOR', (0,0), (-1,0), colors.black),
        ('ALIGN', (0,0), (-1,-1), 'CENTER'),
        ('FONTNAME', (0,0), (-1,0), 'Helvetica-Bold'),
        ('BOTTOMPADDING', (0,0), (-1,0), 6),
        ('GRID', (0,0), (-1,-1), 0.5, colors.lightgrey)
    ]))
    elements.append(t_metrics)
    elements.append(Spacer(1, 16))
    
    # 2. Key Insights
    elements.append(Paragraph("2. Key Insights", styles['Heading2']))
    insight_text = f"""
    <b>Peak Alert Time:</b> {insights.get('peak_alert_time', 'N/A')}<br/>
    <b>Most Affected Client:</b> {insights.get('most_affected_client', 'N/A')}<br/>
    <b>Most Frequent Severity:</b> {insights.get('most_frequent_severity', 'N/A')}<br/>
    <b>SLA / Performance:</b> {insights.get('sla_breach_trend', 'N/A')}
    """
    elements.append(Paragraph(insight_text, styles['Normal']))
    elements.append(Spacer(1, 16))
    
    # 3. Top 5 Recurring Issues
    elements.append(Paragraph("3. Top 5 Recurring Issues", styles['Heading2']))
    top_issues = insights.get('top_recurring_issues', [])
    if top_issues:
        issues_data = [["Issue Pattern", "Count"]]
        for issue in top_issues:
            issues_data.append([Paragraph(issue['issue'], styles['Normal']), str(issue['count'])])
            
        t_issues = Table(issues_data, colWidths=[550, 150])
        t_issues.setStyle(TableStyle([
            ('BACKGROUND', (0,0), (-1,0), colors.lightgrey),
            ('TEXTCOLOR', (0,0), (-1,0), colors.black),
            ('ALIGN', (0,0), (-1,-1), 'LEFT'),
            ('FONTNAME', (0,0), (-1,0), 'Helvetica-Bold'),
            ('GRID', (0,0), (-1,-1), 0.5, colors.grey)
        ]))
        elements.append(t_issues)
    else:
        elements.append(Paragraph("No recurring issues found.", styles['Normal']))
    
    elements.append(Spacer(1, 16))
    
    # 4. Trends Snapshot (Optional Charts)
    if pie_img_bytes and line_img_bytes:
        elements.append(Paragraph("4. Trends Snapshot", styles['Heading2']))
        try:
            pie_io = io.BytesIO(pie_img_bytes)
            line_io = io.BytesIO(line_img_bytes)
            pie_img = Image(pie_io, width=250, height=180)
            line_img = Image(line_io, width=350, height=180)
            
            t_charts = Table([[pie_img, line_img]])
            elements.append(t_charts)
            elements.append(Spacer(1, 24))
        except Exception as e:
            elements.append(Paragraph(f"(Charts unavailable: {e})", styles['Normal']))
    
    doc.build(elements)
    buffer.seek(0)
    return buffer.read()
