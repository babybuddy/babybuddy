"""Task adapter; persistent report state owns retries and duplicate protection."""

from babybuddy.celery import app
from reports.pdf.service import generate_report


@app.task(ignore_result=True, acks_late=True, reject_on_worker_lost=True)
def generate_pdf(report_id):
    generate_report(report_id)
