import logging
import time

from app.config import MONITOR_INTERVAL_SECONDS
from app.database import SessionLocal
from app.metrics import collect_metrics
from app.models import AlertEvent, MetricSnapshot
from app.services.alerts import evaluate_alerts


logger = logging.getLogger(__name__)


def run_monitoring_cycle():
    metrics = collect_metrics()
    alerts = evaluate_alerts(metrics)

    with SessionLocal() as db:
        db.add(MetricSnapshot(hostname=metrics["hostname"], metrics=metrics))
        for alert in alerts:
            db.add(
                AlertEvent(
                    hostname=metrics["hostname"],
                    alert_name=alert["alert"],
                    severity=alert["severity"],
                    metric=alert["metric"],
                    value=alert["value"],
                    threshold=alert["threshold"],
                    message=alert["message"],
                )
            )
        db.commit()
    return metrics, alerts


def monitoring_worker(stop_event):
    while not stop_event.is_set():
        try:
            run_monitoring_cycle()
        except Exception:
            logger.exception("Monitoring cycle failed")
        stop_event.wait(MONITOR_INTERVAL_SECONDS)
