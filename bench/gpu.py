"""Samples GPU power, memory and temperature through nvidia-smi."""
import subprocess
import threading
import time


class Sampler:
    def __init__(self, interval_ms=500):
        self.rows = []  # (time, watts, MiB used, deg C)
        self.proc = subprocess.Popen(
            ["nvidia-smi", "--query-gpu=power.draw,memory.used,temperature.gpu",
             "--format=csv,noheader,nounits", f"-lms={interval_ms}"],
            stdout=subprocess.PIPE, text=True)
        threading.Thread(target=self._read, daemon=True).start()

    def _read(self):
        for line in self.proc.stdout:
            try:
                w, m, t = (float(x) for x in line.split(","))
            except ValueError:
                continue
            self.rows.append((time.time(), w, m, t))

    def window(self, start, end):
        """Energy over [start, end], as mean sampled power x duration."""
        snap = list(self.rows)
        rows = [r for r in snap if start <= r[0] <= end]
        if not rows:  # shorter than one sample: use the closest one
            rows = sorted(snap, key=lambda r: abs(r[0] - end))[:1]
        if not rows:
            return {}
        watts = sum(r[1] for r in rows) / len(rows)
        return {"avg_w": watts, "joules": watts * (end - start),
                "vram_mib": max(r[2] for r in rows), "temp_c": max(r[3] for r in rows)}

    def close(self):
        self.proc.terminate()
