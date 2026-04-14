from pydantic import BaseModel
from typing import Optional, List

class Incident(BaseModel):
    id: str
    client: str
    message: str
    severity: str
    status: str
    created_at: str
    ack_at: Optional[str] = None
    resolved_at: Optional[str] = None
    notes: Optional[str] = None

class Metrics(BaseModel):
    active_incidents: int
    active_incidents_change: float
    avg_mttr: int
    avg_mttr_change: float
    sla_compliance: float
    s1_critical: int
    s2_warning: int

class PaginatedIncidents(BaseModel):
    data: List[Incident]
    total: int
    page: int
    limit: int
