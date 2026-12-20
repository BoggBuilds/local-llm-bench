"""Runs the benchmark. Usage: python -m bench.run [--models A B] [--suites speed quality]

Each model is tested alone: all models are unloaded through the router first, and
the tested model is unloaded before the next one starts. Results are appended to
raw.jsonl in the results folder, and finished work is skipped on a rerun.
"""
import argparse
import json
import subprocess
import sys
import threading
import time
from pathlib import Path

from .client import Client
from .gpu import Sampler
from .tasks import DOC, TASKS

ROOT = Path(__file__).resolve().parents[1]
CFG = json.loads((ROOT / "config.json").read_text(encoding="utf-8"))
RESULTS = ROOT / CFG.get("results_dir", "results")
RAW = RESULTS / "raw.jsonl"

GEN_PROMPTS = {
    "code": "Write a Python module implementing a binary search tree with insert, delete, search, "
            "in-order iteration and a thorough set of unit tests.",
    "prose": "Write a detailed short story about a lighthouse keeper who discovers an old radio.",
    "facts": "Explain in detail how a four-stroke engine works, covering each stroke, valve timing, "
             "ignition and cooling.",
}


def say(*a):
    print(time.strftime("%H:%M:%S"), *a, flush=True)


def save(row):
    with RAW.open("a", encoding="utf-8") as f:
        f.write(json.dumps(row, ensure_ascii=False) + "\n")


def done_keys():
    if not RAW.exists():
        return set()
    return {json.loads(x)["key"] for x in RAW.read_text(encoding="utf-8").splitlines()}


def wait_for_server(cl, models):
    """Wait until the router is up and gives every tested model the same context size."""
    last = None
    while True:
        try:
            st = cl.statuses()
            ctx = {m: st[m]["args"][st[m]["args"].index("--ctx-size") + 1] for m in models}
            if len(set(ctx.values())) == 1:
                say("server ready, context", ctx[models[0]])
                return
            msg = f"context sizes differ, restart the server: {ctx}"
        except OSError:
            msg = "server is not reachable"
        except (KeyError, ValueError) as e:
            msg = f"model or context size missing from the presets: {e}"
        if msg != last:
            say("waiting:", msg)
            last = msg
        time.sleep(5)


def system_ram_free_mib():
    out = subprocess.run(["powershell", "-NoProfile", "-Command",
                          "(Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory"],
                         capture_output=True, text=True).stdout
    return int(out.strip()) // 1024 if out.strip().isdigit() else None


def keep_awake():
    """Stop Windows from sleeping while this process runs (the display may turn off)."""
    if sys.platform == "win32":
        import ctypes
        ctypes.windll.kernel32.SetThreadExecutionState(0x80000001)


def user(text):
    return [{"role": "user", "content": text}]


class Runner:
    def __init__(self, cl, gpu, model, tag=""):
        self.cl, self.gpu, self.model, self.done = cl, gpu, model, done_keys()
        self.tag, self.prefix = tag, f"{model}|{tag}/" if tag else f"{model}|"
        # The thinking level for the load and speed tests: "off" unless the model has no
        # off setting, in which case config.json names its lowest level.
        self.base = CFG["models"][model].get("lowest_thinking", "off")

    def one(self, key, kind, meta, messages, max_tokens, **kw):
        key = self.prefix + key
        if key in self.done:
            return
        check = kw.pop("check", None)
        for attempt in range(3):
            try:
                r = self.cl.chat(self.model, messages, max_tokens, **kw)
                break
            except (OSError, RuntimeError) as e:
                say("request failed:", key, e)
                if attempt == 2:
                    raise
                time.sleep(10)
        row = {"key": key, "model": self.model, "tag": self.tag, "kind": kind, **meta, **r,
               "gpu": self.gpu.window(r["start"], r["end"]),
               "alone": self.cl.awake() == [self.model]}
        if check:
            row["passed"] = bool(check(r))
        save(row)
        return row

    def load(self):
        if f"{self.model}|load" in self.done:
            self.cl.chat(self.model, user("Say OK."), 4, mode=self.base)
            return
        idle = self.gpu.rows[-1]
        free = system_ram_free_mib()
        cold = self.cl.chat(self.model, user("Say OK."), 4, mode=self.base)
        warm = self.cl.chat(self.model, user("Say OK."), 4, mode=self.base)
        time.sleep(2)
        save({"key": f"{self.model}|load", "model": self.model, "kind": "load",
              "reload_s": cold["wall_s"] - warm["wall_s"], "vram_before_mib": idle[2],
              "vram_after_mib": self.gpu.rows[-1][2], "idle_w": idle[1],
              "ram_free_before_mib": free, "ram_free_after_mib": system_ram_free_mib()})
        say("loaded, reload took %.1fs" % (cold["wall_s"] - warm["wall_s"]))

    def speed(self):
        for name, p in GEN_PROMPTS.items():
            for rep in range(3):
                self.one(f"gen/{name}/{rep}", "gen", {"prompt": name}, user(p), 600, seed=rep + 1,
                         mode=self.base)
        for k in (1, 2, 4, 8, 12):
            # A unique first line keeps any server-side prefix cache out of the measurement.
            n = int(len(DOC) * k * 0.21)
            for rep in range(3):
                text = (f"Run {k}-{rep}.\n" + DOC * 10)[:n]
                self.one(f"prompt/{k}/{rep}", "prompt", {"step": k},
                         user(text + "\n\nReply with OK."), 8, mode=self.base)
        for rep in range(3):
            if f"{self.prefix}pair/{rep}" in self.done:
                continue
            res = [None, None]

            def go(i):
                res[i] = self.cl.chat(self.model, user(list(GEN_PROMPTS.values())[i]), 400,
                                      seed=rep + 1, mode=self.base)
            ts = [threading.Thread(target=go, args=(i,)) for i in (0, 1)]
            [t.start() for t in ts]
            [t.join() for t in ts]
            start, end = min(r["start"] for r in res), max(r["end"] for r in res)
            tokens = sum(r["timings"]["predicted_n"] for r in res)
            save({"key": f"{self.prefix}pair/{rep}", "model": self.model, "tag": self.tag, "kind": "pair",
                  "tokens": tokens, "wall_s": end - start, "tps": tokens / (end - start),
                  "worst_ttft_s": max(r["ttft_s"] for r in res),
                  "gpu": self.gpu.window(start, end)})
        say("speed suite finished")

    def quality(self):
        for mode, reps in CFG["repeats"].items():
            passed = total = 0
            for rep in range(reps):
                for t in TASKS:
                    row = self.one(f"quality/{mode}/{rep}/{t['id']}", "quality",
                                   {"mode": mode, "rep": rep, "task": t["id"],
                                    "category": t["category"]},
                                   user(t["prompt"]), CFG["max_tokens"][mode], mode=mode,
                                   seed=rep + 1, tools=t["tools"], check=t["check"])
                    if row:
                        total += 1
                        passed += row["passed"]
            say(f"quality mode={mode}: {passed}/{total} passed")


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--models", nargs="+", default=list(CFG["models"]))
    ap.add_argument("--suites", nargs="+", default=["speed", "quality"])
    ap.add_argument("--cool", type=int, metavar="C",
                    help="before each model, wait until the GPU is at or below this temperature")
    ap.add_argument("--tag", default="", help="store this run separately under a name")
    a = ap.parse_args()
    for m in a.models:
        if "off" in CFG["repeats"] and CFG["models"][m].get("lowest_thinking", "off") != "off":
            raise SystemExit(f"{m} has no thinking-off setting: remove 'off' from repeats in config.json.")
    RAW.parent.mkdir(parents=True, exist_ok=True)
    keep_awake()
    cl, gpu = Client(CFG["router"]), Sampler()
    try:
        wait_for_server(cl, a.models)
        for model in a.models:
            cl.unload_all()
            time.sleep(10)
            say(f"all models unloaded, VRAM {gpu.rows[-1][2]:.0f} MiB, "
                f"free RAM {system_ram_free_mib()} MiB")
            if a.cool:
                t0 = time.time()
                while gpu.rows[-1][3] > a.cool and time.time() - t0 < 1200:
                    time.sleep(5)
                say(f"cooled to {gpu.rows[-1][3]:.0f} C in {time.time() - t0:.0f}s")
            say("testing", model)
            r = Runner(cl, gpu, model, a.tag)
            r.load()
            for s in a.suites:
                getattr(r, s)()
        cl.unload_all()
        say("ALL DONE")
    finally:
        gpu.close()


if __name__ == "__main__":
    main()
