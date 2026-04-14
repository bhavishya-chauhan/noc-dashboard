from datetime import datetime

def calculate_metrics(incidents):
    active_incidents = [i for i in incidents if i["status"] != "RES"]
    active_count = len(active_incidents)
    
    resolution_times = []
    for i in incidents:
        if i["status"] == "RES" and i.get("resolved_at"):
            created = datetime.strptime(i["created_at"], "%Y-%m-%d %H:%M:%S")
            resolved = datetime.strptime(i["resolved_at"], "%Y-%m-%d %H:%M:%S")
            resolution_times.append((resolved - created).total_seconds() / 60)
            
    avg_mttr = int(sum(resolution_times) / len(resolution_times)) if resolution_times else 0
    
    # SLA Compliance (e.g., resolved within 60 mins)
    sla_met = sum(1 for t in resolution_times if t <= 60)
    sla_compliance = (sla_met / len(resolution_times) * 100) if resolution_times else 100.0
    
    s1_count = len([i for i in incidents if i["severity"] == "sev1"])
    s2_count = len([i for i in incidents if i["severity"] == "sev2"])
    
    return {
        "active_incidents": active_count,
        "active_incidents_change": 12.0, # Mocked
        "avg_mttr": avg_mttr,
        "avg_mttr_change": -4.0, # Mocked 
        "sla_compliance": round(sla_compliance, 1),
        "s1_critical": s1_count,
        "s2_warning": s2_count
    }
