"""Read local process/host metrics only; never sends telemetry."""
import os
import time
try:
    import psutil
except ImportError:
    psutil = None

started = time.monotonic()

def health_snapshot():
    result = {'available': psutil is not None, 'uptime_seconds': round(time.monotonic()-started), 'gpu_percent': None, 'scope': 'local host; process memory excludes browser', 'cpu_percent': None, 'memory_percent': None, 'memory_available_gib': None, 'process_rss_mib': None}
    if psutil is None:
        return result
    try:
        memory = psutil.virtual_memory()
        result.update(cpu_percent=psutil.cpu_percent(interval=0.1), memory_percent=memory.percent, memory_available_gib=round(memory.available/1024**3,2), process_rss_mib=round(psutil.Process(os.getpid()).memory_info().rss/1024**2,1))
    except (psutil.Error,OSError):
        result['available']=False
    return result
