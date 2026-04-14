import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from utils.exporters import generate_pdf
from utils.calculations import calculate_metrics
from utils.charts import generate_charts_for_pdf
from services.spike_service import spike_service

incidents = spike_service.get_incidents()
metrics = calculate_metrics(incidents)
pie, line = generate_charts_for_pdf(incidents)

pdf = generate_pdf(incidents, metrics, pie, line)
with open("test.pdf", "wb") as f:
    f.write(pdf)
print("Saved PDF")
