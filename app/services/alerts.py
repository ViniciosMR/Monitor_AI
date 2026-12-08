
from datetime import datetime, timezone


# Limites iniciais de monitoramento
THRESHOLDS = {
    "cpu_percent": {
        "limit": 85,
        "severity": "HIGH",
        "name": "HIGH_CPU_USAGE",
        "description": "Uso elevado de CPU"
    },
    "memory_percent": {
        "limit": 85,
        "severity": "HIGH",
        "name": "HIGH_MEMORY_USAGE",
        "description": "Uso elevado de memória RAM"
    },
    "disk_percent": {
        "limit": 90,
        "severity": "CRITICAL",
        "name": "HIGH_DISK_USAGE",
        "description": "Uso crítico de disco"
    }
}


def evaluate_alerts(metrics):
    alerts = []

    for metric, rule in THRESHOLDS.items():

        value = metrics.get(metric)

        if value is None:
            continue

        if value >= rule["limit"]:

            alert = {
                "alert": rule["name"],
                "severity": rule["severity"],
                "metric": metric,
                "value": value,
                "threshold": rule["limit"],
                "message": rule["description"],
                "timestamp": datetime.now(timezone.utc).isoformat()
            }

            alerts.append(alert)

    return alerts
