"""The one tool in the demo: real numbers from the machine it runs on."""
import os


def spark_stats() -> dict:
    """Memory, load and uptime of this machine."""
    mem = dict(l.split(":") for l in open("/proc/meminfo"))
    gb = lambda k: round(int(mem[k].split()[0]) / 1024**2, 1)
    return {"memory_total_gb": gb("MemTotal"), "memory_available_gb": gb("MemAvailable"),
            "load_1m": os.getloadavg()[0], "cpus": os.cpu_count(),
            "uptime_h": round(float(open("/proc/uptime").read().split()[0]) / 3600, 1)}


SCHEMA = {"type": "function", "function": {"name": "spark_stats",
          "description": "Memory, load and uptime of this machine.",
          "parameters": {"type": "object", "properties": {}}}}
