"""Lightweight host samples while an agent run is active."""
from __future__ import annotations

import pathlib
import subprocess
import threading
import time


def sample() -> dict:
    mem = {}
    try:
        for line in pathlib.Path("/proc/meminfo").read_text().splitlines():
            key, value, *_ = line.split()
            if key in ("MemAvailable:", "SwapFree:", "SwapTotal:"):
                mem[key.rstrip(":")] = int(value) * 1024
    except (OSError, ValueError):
        pass
    vm = {}
    try:
        for line in pathlib.Path("/proc/vmstat").read_text().splitlines():
            key, value = line.split()
            if key in ("pswpin", "pswpout", "pgmajfault"):
                vm[key] = int(value)
    except (OSError, ValueError):
        pass
    psi = {}
    try:
        for line in pathlib.Path("/proc/pressure/memory").read_text().splitlines():
            key, *parts = line.split()
            psi[key] = {k: (float(v) if "." in v else int(v)) for k, v in (part.split("=", 1) for part in parts)}
    except (OSError, ValueError):
        pass
    gpu = {}
    try:
        fields = "memory.used,memory.free,utilization.gpu,power.draw,temperature.gpu"
        raw = subprocess.run(["nvidia-smi", f"--query-gpu={fields}", "--format=csv,noheader,nounits"],
                             check=True, capture_output=True, text=True, timeout=4).stdout.strip()
        names = fields.split(",")
        values = [x.strip() for x in raw.split(",")]
        gpu = {k: (float(v) if v not in ("N/A", "[Not Supported]") else None) for k, v in zip(names, values)}
    except Exception as exc:  # noqa: BLE001
        gpu = {"error": type(exc).__name__}
    return {"at_monotonic": time.monotonic(), "meminfo_bytes": mem, "vmstat_pages": vm, "psi_memory": psi, "gpu": gpu}


class ResourceSampler:
    def __init__(self, interval_s: float = 1.0):
        self.interval_s = interval_s
        self.samples: list[dict] = []
        self.stop_event = threading.Event()
        self.thread: threading.Thread | None = None

    def start(self) -> None:
        self.samples.append(sample())
        self.thread = threading.Thread(target=self._run, name="qwen4-benchmark-telemetry", daemon=True)
        self.thread.start()

    def _run(self) -> None:
        while not self.stop_event.wait(self.interval_s):
            self.samples.append(sample())

    def stop(self) -> dict:
        self.stop_event.set()
        if self.thread:
            self.thread.join(timeout=5)
        self.samples.append(sample())
        return summarize(self.samples)


def summarize(rows: list[dict]) -> dict:
    gpu_used = [r.get("gpu", {}).get("memory.used") for r in rows if isinstance(r.get("gpu", {}).get("memory.used"), (int, float))]
    gpu_free = [r.get("gpu", {}).get("memory.free") for r in rows if isinstance(r.get("gpu", {}).get("memory.free"), (int, float))]
    mem_available = [r.get("meminfo_bytes", {}).get("MemAvailable") for r in rows if isinstance(r.get("meminfo_bytes", {}).get("MemAvailable"), int)]
    swap_free = [r.get("meminfo_bytes", {}).get("SwapFree") for r in rows if isinstance(r.get("meminfo_bytes", {}).get("SwapFree"), int)]
    gpu_util = [r.get("gpu", {}).get("utilization.gpu") for r in rows if isinstance(r.get("gpu", {}).get("utilization.gpu"), (int, float))]
    psi = [r.get("psi_memory", {}).get("some", {}).get("avg10") for r in rows if isinstance(r.get("psi_memory", {}).get("some", {}).get("avg10"), (int, float))]
    return {
        "sample_count": len(rows), "interval_s": 1.0,
        "peak_vram_used_mib": max(gpu_used) if gpu_used else None,
        "minimum_vram_free_mib": min(gpu_free) if gpu_free else None,
        "minimum_memavailable_bytes": min(mem_available) if mem_available else None,
        "minimum_swap_free_bytes": min(swap_free) if swap_free else None,
        "maximum_gpu_utilization_percent": max(gpu_util) if gpu_util else None,
        "maximum_memory_psi_some_avg10": max(psi) if psi else None,
        "unavailable_sample_count": sum(1 for r in rows if "error" in r.get("gpu", {})),
        "samples": rows,
    }
