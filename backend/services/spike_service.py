import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from data.mock_data import MOCK_INCIDENTS
from datetime import datetime, timedelta, time
import dateutil.parser

class SpikeService:
    def __init__(self):
        self.data = MOCK_INCIDENTS

    def get_incidents(self, client=None, severity=None, start_date=None, end_date=None, shift=None, 
                      custom_start_time=None, custom_end_time=None, 
                      clients=None, severities=None, statuses=None,
                      tta_gt_min=None, ttr_gt_min=None):
        filtered = self.data
        
        # Multi-client filter
        if clients and "All Clients" not in clients:
            clients_lower = [c.lower() for c in clients]
            filtered = [i for i in filtered if i["client"].lower() in clients_lower]
        elif client and client.upper() != "ALL CLIENTS":
            filtered = [i for i in filtered if i["client"].lower() == client.lower()]
            
        # Multi-severity filter
        if severities:
            filtered = [i for i in filtered if i["severity"].lower() in [s.lower() for s in severities]]
        elif severity:
            filtered = [i for i in filtered if i["severity"].lower() == severity.lower()]

        # Multi-status filter
        if statuses:
            filtered = [i for i in filtered if i["status"].lower() in [s.lower() for s in statuses]]
            
        if start_date:
            try:
                start_dt = dateutil.parser.parse(start_date)
                filtered = [i for i in filtered if dateutil.parser.parse(i["created_at"]) >= start_dt]
            except ValueError:
                pass
                
        if end_date:
            try:
                # Add 1 day if it's just a date to cover the whole day
                end_dt = dateutil.parser.parse(end_date)
                if len(end_date) <= 10: # Just a date
                    end_dt += timedelta(days=1)
                filtered = [i for i in filtered if dateutil.parser.parse(i["created_at"]) < end_dt]
            except ValueError:
                pass

        # Performance Filters
        if tta_gt_min:
            new_filtered = []
            for i in filtered:
                if i.get("ack_at") and i.get("created_at"):
                    created = dateutil.parser.parse(i["created_at"])
                    acked = dateutil.parser.parse(i["ack_at"])
                    tta = (acked - created).total_seconds() / 60
                    if tta > float(tta_gt_min):
                        new_filtered.append(i)
            filtered = new_filtered

        if ttr_gt_min:
            new_filtered = []
            for i in filtered:
                if i.get("resolved_at") and i.get("created_at"):
                    created = dateutil.parser.parse(i["created_at"])
                    resolved = dateutil.parser.parse(i["resolved_at"])
                    ttr = (resolved - created).total_seconds() / 60
                    if ttr > float(ttr_gt_min):
                        new_filtered.append(i)
            filtered = new_filtered

        if shift and shift.lower() not in ['all', 'all shifts']:
            shift_lower = shift.lower()
            shift_filtered = []
            
            for i in filtered:
                # Assuming created_at is in IST as mock generates local time
                dt = dateutil.parser.parse(i["created_at"])
                t = dt.time()
                include = False
                
                if shift_lower == 'morning shift' or shift_lower == 'morning':
                    include = time(6, 0) <= t <= time(15, 0)
                elif shift_lower == 'afternoon shift' or shift_lower == 'afternoon':
                    include = time(14, 0) <= t <= time(23, 0)
                elif shift_lower == 'night shift' or shift_lower == 'night':
                    include = t >= time(22, 0) or t <= time(7, 0)
                elif shift_lower == 'custom time range' or shift_lower == 'custom':
                    if custom_start_time and custom_end_time:
                        try:
                            start_t = dateutil.parser.parse(custom_start_time).time()
                            end_t = dateutil.parser.parse(custom_end_time).time()
                            
                            if start_t <= end_t:
                                include = start_t <= t <= end_t
                            else:
                                include = t >= start_t or t <= end_t
                        except ValueError:
                            include = True
                    else:
                        include = True
                else:
                    include = True
                    
                if include:
                    shift_filtered.append(i)
                    
            filtered = shift_filtered
                
        return filtered

spike_service = SpikeService()
