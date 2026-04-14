from fastapi import APIRouter, Query, Response
from typing import Optional, List
from models import Incident, PaginatedIncidents, Metrics
from services.spike_service import spike_service
from utils.calculations import calculate_metrics
from utils.exporters import generate_csv, generate_pdf
from utils.charts import generate_charts_for_pdf
from pydantic import BaseModel

router = APIRouter()

@router.get("/incidents", response_model=PaginatedIncidents)
def get_incidents(
    client: Optional[str] = None,
    severity: Optional[str] = None,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    shift: Optional[str] = None,
    custom_start_time: Optional[str] = None,
    custom_end_time: Optional[str] = None,
    clients: Optional[List[str]] = Query(None),
    severities: Optional[List[str]] = Query(None),
    statuses: Optional[List[str]] = Query(None),
    tta_gt_min: Optional[float] = None,
    ttr_gt_min: Optional[float] = None,
    search: Optional[str] = None,
    page: int = Query(1, ge=1),
    limit: int = Query(50, ge=1, le=10000)
):
    incidents = spike_service.get_incidents(
        client=client, 
        severity=severity, 
        start_date=start_date, 
        end_date=end_date, 
        shift=shift, 
        custom_start_time=custom_start_time, 
        custom_end_time=custom_end_time,
        clients=clients,
        severities=severities,
        statuses=statuses,
        tta_gt_min=tta_gt_min,
        ttr_gt_min=ttr_gt_min
    )
    
    if search:
        search = search.lower()
        incidents = [i for i in incidents if search in i['id'].lower() or search in i['message'].lower() or search in i['client'].lower()]
        
    total = len(incidents)
    start_idx = (page - 1) * limit
    end_idx = start_idx + limit
    
    paginated_data = incidents[start_idx:end_idx]
    
    return {
        "data": paginated_data,
        "total": total,
        "page": page,
        "limit": limit
    }

@router.get("/metrics", response_model=Metrics)
def get_metrics(
    client: Optional[str] = None,
    severity: Optional[str] = None,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    shift: Optional[str] = None,
    custom_start_time: Optional[str] = None,
    custom_end_time: Optional[str] = None,
    clients: Optional[List[str]] = Query(None),
    severities: Optional[List[str]] = Query(None),
    statuses: Optional[List[str]] = Query(None),
    tta_gt_min: Optional[float] = None,
    ttr_gt_min: Optional[float] = None
):
    incidents = spike_service.get_incidents(
        client=client, 
        severity=severity, 
        start_date=start_date, 
        end_date=end_date, 
        shift=shift, 
        custom_start_time=custom_start_time, 
        custom_end_time=custom_end_time,
        clients=clients,
        severities=severities,
        statuses=statuses,
        tta_gt_min=tta_gt_min,
        ttr_gt_min=ttr_gt_min
    )
    metrics = calculate_metrics(incidents)
    return metrics

from utils.insights import generate_insights

@router.get("/insights")
def get_insights(
    client: Optional[str] = None,
    severity: Optional[str] = None,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    shift: Optional[str] = None,
    custom_start_time: Optional[str] = None,
    custom_end_time: Optional[str] = None,
    clients: Optional[List[str]] = Query(None),
    severities: Optional[List[str]] = Query(None),
    statuses: Optional[List[str]] = Query(None),
    tta_gt_min: Optional[float] = None,
    ttr_gt_min: Optional[float] = None
):
    incidents = spike_service.get_incidents(
        client=client, 
        severity=severity, 
        start_date=start_date, 
        end_date=end_date, 
        shift=shift, 
        custom_start_time=custom_start_time, 
        custom_end_time=custom_end_time,
        clients=clients,
        severities=severities,
        statuses=statuses,
        tta_gt_min=tta_gt_min,
        ttr_gt_min=ttr_gt_min
    )
    result = generate_insights(incidents)
    return result

@router.get("/export/csv")
def export_csv_route(
    client: Optional[str] = None,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    shift: Optional[str] = None,
    custom_start_time: Optional[str] = None,
    custom_end_time: Optional[str] = None,
    clients: Optional[List[str]] = Query(None),
    severities: Optional[List[str]] = Query(None),
    statuses: Optional[List[str]] = Query(None),
    tta_gt_min: Optional[float] = None,
    ttr_gt_min: Optional[float] = None
):
    incidents = spike_service.get_incidents(
        client=client, 
        severity=None, 
        start_date=start_date, 
        end_date=end_date, 
        shift=shift, 
        custom_start_time=custom_start_time, 
        custom_end_time=custom_end_time,
        clients=clients,
        severities=severities,
        statuses=statuses,
        tta_gt_min=tta_gt_min,
        ttr_gt_min=ttr_gt_min
    )
    csv_data = generate_csv(incidents)
    
    filename = "incidents"
    if start_date or end_date:
        filename += f"_{start_date or 'any'}_to_{end_date or 'any'}"
    filename += ".csv"
    
    return Response(content=csv_data, media_type="text/csv", headers={"Content-Disposition": f"attachment; filename={filename}"})

@router.get("/export/pdf")
def export_pdf_route(
    client: Optional[str] = None,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    shift: Optional[str] = None,
    custom_start_time: Optional[str] = None,
    custom_end_time: Optional[str] = None,
    clients: Optional[List[str]] = Query(None),
    severities: Optional[List[str]] = Query(None),
    statuses: Optional[List[str]] = Query(None),
    tta_gt_min: Optional[float] = None,
    ttr_gt_min: Optional[float] = None
):
    incidents = spike_service.get_incidents(
        client=client, 
        severity=None, 
        start_date=start_date, 
        end_date=end_date, 
        shift=shift, 
        custom_start_time=custom_start_time, 
        custom_end_time=custom_end_time,
        clients=clients,
        severities=severities,
        statuses=statuses,
        tta_gt_min=tta_gt_min,
        ttr_gt_min=ttr_gt_min
    )
    metrics = calculate_metrics(incidents)
    insights = generate_insights(incidents)
    pie_img, line_img = generate_charts_for_pdf(incidents)
    pdf_bytes = generate_pdf(incidents, metrics, insights, pie_img, line_img, start_date, end_date, shift, custom_start_time, custom_end_time)
    
    filename = "report"
    if start_date or end_date:
        filename += f"_{start_date or 'any'}_to_{end_date or 'any'}"
    filename += ".pdf"
    
    return Response(content=pdf_bytes, media_type="application/pdf", headers={"Content-Disposition": f"attachment; filename={filename}"})
