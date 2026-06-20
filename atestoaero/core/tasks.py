from .models import FlightLog, audit
from .services import process_flight_log


def process_flight_log_task(flight_log_id):
    flight_log = FlightLog.objects.select_related("created_by", "drone", "pesticide_label").get(pk=flight_log_id)
    audit(
        "flight_log_processing_started",
        flight_log,
        {"task_id": flight_log.processing_task_id},
        actor=flight_log.created_by,
    )
    process_flight_log(flight_log)
    return str(flight_log.verification_id)


def healthcheck_ping():
    return "pong"
