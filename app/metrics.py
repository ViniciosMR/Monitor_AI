
import os
import platform
import psutil
from datetime import datetime, timezone


def collect_metrics():
    memory = psutil.virtual_memory()
    disk_path = os.environ.get("MONITORED_DISK_PATH", os.path.abspath(os.sep))
    disk = psutil.disk_usage(disk_path)
    network = psutil.net_io_counters()

    metrics = {
        "hostname": platform.node(),
        "operating_system": platform.system(),
        "operating_system_version": platform.version(),
        "timestamp": datetime.now(timezone.utc).isoformat(),

        "cpu_percent": psutil.cpu_percent(interval=1),

        "memory_percent": memory.percent,
        "memory_total_gb": round(memory.total / (1024 ** 3), 2),
        "memory_available_gb": round(memory.available / (1024 ** 3), 2),

        "disk_path": disk_path,
        "disk_percent": disk.percent,
        "disk_total_gb": round(disk.total / (1024 ** 3), 2),
        "disk_free_gb": round(disk.free / (1024 ** 3), 2),

        "network_bytes_sent": network.bytes_sent if network else 0,
        "network_bytes_received": network.bytes_recv if network else 0,
    }

    return metrics
