import os
import time

from prometheus_client import Gauge
from prometheus_fastapi_instrumentator.metrics import Info

PAGE_SIZE = os.sysconf("SC_PAGE_SIZE")

cpu_seconds = Gauge(
    "backend_cpu_seconds",
    "CPU time used by all backend processes",
    multiprocess_mode="livesum",
)
memory_bytes = Gauge(
    "backend_memory_bytes",
    "Resident memory used by all backend processes",
    multiprocess_mode="livesum",
)


def track_process_usage(info: Info) -> None:
    cpu_seconds.set(time.process_time())
    with open("/proc/self/statm") as statm:
        memory_bytes.set(int(statm.read().split()[1]) * PAGE_SIZE)
