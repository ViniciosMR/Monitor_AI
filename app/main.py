import asyncio
import logging
import threading
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from pathlib import Path

import httpx
from fastapi import Depends, FastAPI, HTTPException, Query
from fastapi.responses import FileResponse, Response
from fastapi.staticfiles import StaticFiles
from prometheus_client import CONTENT_TYPE_LATEST, Gauge, generate_latest
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.database import Base, engine, get_db
from app.metrics import collect_metrics
from app.models import AlertEvent, LogAnalysis
from app.schemas import LogAnalysisRequest
from app.services.alerts import evaluate_alerts
from app.services.log_analysis import analyze_logs
from app.services.monitoring import monitoring_worker


logger = logging.getLogger(__name__)
STATIC_DIR = Path(__file__).parent / "static"

CPU_USAGE = Gauge("aiops_cpu_usage_percent", "CPU utilization percentage", ["hostname"])
MEMORY_USAGE = Gauge("aiops_memory_usage_percent", "Memory utilization percentage", ["hostname"])
DISK_USAGE = Gauge("aiops_disk_usage_percent", "Disk utilization percentage", ["hostname"])
NETWORK_SENT = Gauge("aiops_network_bytes_sent", "Network bytes sent", ["hostname"])
NETWORK_RECEIVED = Gauge("aiops_network_bytes_received", "Network bytes received", ["hostname"])


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    stop_event = threading.Event()
    worker = asyncio.create_task(asyncio.to_thread(monitoring_worker, stop_event))
    app.state.monitor_stop_event = stop_event
    app.state.monitor_worker = worker
    try:
        yield
    finally:
        stop_event.set()
        await worker


app = FastAPI(
    title="Monitor_AI",
    description="Monitoramento de infraestrutura, alertas e análise de logs.",
    version="1.0.0",
    lifespan=lifespan,
)
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


@app.get("/")
def home():
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/health")
def health_check():
    return {"status": "healthy", "timestamp": datetime.now(timezone.utc).isoformat()}


@app.get("/ready")
def readiness_check(db: Session = Depends(get_db)):
    try:
        db.execute(text("SELECT 1"))
    except SQLAlchemyError as exc:
        logger.exception("Database readiness check failed")
        raise HTTPException(status_code=503, detail="Database is unavailable") from exc
    return {"status": "ready"}


@app.get("/api/metrics")
def get_metrics():
    return collect_metrics()


@app.get("/api/overview")
def get_overview():
    metrics = collect_metrics()
    alerts = evaluate_alerts(metrics)
    return {
        "metrics": metrics,
        "status": "ALERT" if alerts else "HEALTHY",
        "total_alerts": len(alerts),
        "alerts": alerts,
    }


@app.get("/metrics", include_in_schema=False)
def prometheus_metrics():
    metrics = collect_metrics()
    hostname = metrics["hostname"]
    CPU_USAGE.labels(hostname).set(metrics["cpu_percent"])
    MEMORY_USAGE.labels(hostname).set(metrics["memory_percent"])
    DISK_USAGE.labels(hostname).set(metrics["disk_percent"])
    NETWORK_SENT.labels(hostname).set(metrics["network_bytes_sent"])
    NETWORK_RECEIVED.labels(hostname).set(metrics["network_bytes_received"])
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)


@app.get("/alerts")
def get_alerts():
    metrics = collect_metrics()
    alerts = evaluate_alerts(metrics)
    return {
        "hostname": metrics["hostname"],
        "status": "ALERT" if alerts else "HEALTHY",
        "total_alerts": len(alerts),
        "alerts": alerts,
    }


@app.get("/api/alerts/history")
def get_alert_history(
    limit: int = Query(default=100, ge=1, le=500),
    db: Session = Depends(get_db),
):
    records = db.query(AlertEvent).order_by(AlertEvent.occurred_at.desc()).limit(limit).all()
    return {
        "total": len(records),
        "alerts": [
            {
                "id": record.id,
                "hostname": record.hostname,
                "alert": record.alert_name,
                "severity": record.severity,
                "metric": record.metric,
                "value": record.value,
                "threshold": record.threshold,
                "message": record.message,
                "timestamp": record.occurred_at.isoformat(),
            }
            for record in records
        ],
    }


@app.post("/api/logs/analyze")
def post_log_analysis(request: LogAnalysisRequest, db: Session = Depends(get_db)):
    try:
        result = analyze_logs(request.log_text)
    except (httpx.HTTPError, RuntimeError) as exc:
        logger.exception("Log analysis failed")
        raise HTTPException(status_code=502, detail="Log analysis provider failed") from exc

    record = LogAnalysis(
        source=result["source"],
        summary=result["summary"],
        likely_causes=result["likely_causes"],
        recommendations=result["recommendations"],
        llm_suggestion=result["llm_suggestion"],
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    result["id"] = record.id
    result["created_at"] = record.created_at.isoformat()
    return result


@app.get("/api/logs/analyses")
def get_log_analyses(
    limit: int = Query(default=50, ge=1, le=500),
    db: Session = Depends(get_db),
):
    records = db.query(LogAnalysis).order_by(LogAnalysis.created_at.desc()).limit(limit).all()
    return {
        "total": len(records),
        "analyses": [
            {
                "id": record.id,
                "created_at": record.created_at.isoformat(),
                "source": record.source,
                "summary": record.summary,
                "likely_causes": record.likely_causes,
                "recommendations": record.recommendations,
                "llm_suggestion": record.llm_suggestion,
            }
            for record in records
        ],
    }
