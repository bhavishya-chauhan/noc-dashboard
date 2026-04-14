import random
from datetime import datetime, timedelta

CLIENTS = ["Spinomenal", "Mobideo", "Filuet", "The5ers", "Delek", "Duve"]
SEVERITIES = ["sev1", "sev2"]
STATUSES = ["ACK", "RES"]

def generate_mock_incidents(num_incidents=150):
    incidents = []
    end_time = datetime.now()
    start_time = end_time - timedelta(days=30)
    
    for i in range(1, num_incidents + 1):
        client = random.choice(CLIENTS)
        severity = random.choice(SEVERITIES)
        # S1 critical vs S2 Warning logic mock mapping
        # Let's map sev1 -> S1 Critical, sev2 -> S2 Warning
        status = random.choice(["ACK", "RES", "RES", "RES"]) # More resolved
        
        # Generate random created time within the last 30 days
        created_at = start_time + timedelta(seconds=random.randint(0, int((end_time - start_time).total_seconds())))
        
        # ACK at some time after created (1 to 60 minutes)
        ack_at = created_at + timedelta(minutes=random.randint(1, 60))
        
        # RES at some time after ACK (10 to 120 minutes) if status is RES
        resolved_at = ack_at + timedelta(minutes=random.randint(10, 120)) if status == "RES" else None
        
        message_prefixes = [
            f"[{'FIRING:1' if severity == 'sev1' else 'FIRING:2'}] Kubernetes Pods (Restart) Count is above 10",
            f"High CPU utilization on {client} production database server. Immediate attention required to prevent outage.",
            "Out of memory error in main application container.",
            "Database connection timeout detected.",
            "Multiple 502 Bad Gateway responses observed from ingress."
        ]
        message = random.choice(message_prefixes)
        
        incident = {
            "id": f"#{1000+i}",
            "client": client,
            "message": message,
            "severity": severity,
            "status": status,
            "created_at": created_at.strftime("%Y-%m-%d %H:%M:%S"),
            "ack_at": ack_at.strftime("%Y-%m-%d %H:%M:%S"),
            "resolved_at": resolved_at.strftime("%Y-%m-%d %H:%M:%S") if resolved_at else None,
            "notes": "Investigated by operations team. Actions recorded."
        }
        incidents.append(incident)
    
    # Sort by created_at descending
    incidents.sort(key=lambda x: x["created_at"], reverse=True)
    return incidents

# Generate static mock data
MOCK_INCIDENTS = generate_mock_incidents(300)
