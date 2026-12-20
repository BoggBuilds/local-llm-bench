"""Minimal llama-server client (standard library only)."""
import json
import time
import urllib.error
import urllib.request


class Client:
    def __init__(self, base):
        self.base = base.rstrip("/")

    def get(self, path, base=None):
        with urllib.request.urlopen((base or self.base) + path, timeout=20) as r:
            return json.load(r)

    def loaded(self):
        """{model: child base URL} for every model the router has started."""
        out = {}
        for m in self.get("/v1/models")["data"]:
            args = m["status"].get("args", [])
            if m["status"]["value"] in ("unloaded", "failed") or "--port" not in args:
                continue
            port = args[args.index("--port") + 1]
            if port != "0":
                out[m["id"]] = f"http://127.0.0.1:{port}"
        return out

    def awake(self):
        """Started models that are not asleep, i.e. that hold GPU memory.

        /props neither wakes a model nor resets its idle timer.
        """
        return [m for m, url in self.loaded().items()
                if not self.get("/props", url).get("is_sleeping")]

    def statuses(self):
        return {m["id"]: m["status"] for m in self.get("/v1/models")["data"]}

    def unload_all(self):
        """Unload every model through the router and wait until all are gone."""
        while True:
            active = {m: s["value"] for m, s in self.statuses().items()
                      if s["value"] not in ("unloaded", "failed")}
            if not active:
                return
            for m, state in active.items():
                if state == "loading":
                    continue
                req = urllib.request.Request(self.base + "/models/unload",
                                             json.dumps({"model": m}).encode(),
                                             {"Content-Type": "application/json"})
                try:
                    urllib.request.urlopen(req, timeout=60).close()
                except urllib.error.HTTPError:
                    pass  # already on its way out
            time.sleep(2)

    def chat(self, model, messages, max_tokens, mode="off", seed=1, tools=None):
        """Stream one request. mode: off, or a reasoning_effort level such as low or xhigh."""
        kw = {"enable_thinking": mode != "off"}
        if mode != "off":
            kw["reasoning_effort"] = mode
        body = {"model": model, "messages": messages, "max_tokens": max_tokens,
                "stream": True, "cache_prompt": False, "seed": seed,
                "reasoning_format": "deepseek", "chat_template_kwargs": kw}
        if tools:
            body["tools"] = tools
        req = urllib.request.Request(self.base + "/v1/chat/completions",
                                     json.dumps(body).encode(),
                                     {"Content-Type": "application/json"})
        text, think, calls, timings = [], [], {}, {}
        first = finish = None
        start = time.time()
        with urllib.request.urlopen(req, timeout=1800) as r:
            for raw in r:
                line = raw.decode("utf-8").strip()
                if not line.startswith("data: ") or line == "data: [DONE]":
                    continue
                ev = json.loads(line[6:])
                if "error" in ev:
                    raise RuntimeError(ev["error"])
                timings = ev.get("timings") or timings
                for ch in ev.get("choices", []):
                    finish = ch.get("finish_reason") or finish
                    d = ch.get("delta", {})
                    if first is None and (d.get("content") or d.get("reasoning_content")
                                          or d.get("tool_calls")):
                        first = time.time()
                    text.append(d.get("content") or "")
                    think.append(d.get("reasoning_content") or "")
                    for c in d.get("tool_calls") or []:
                        slot = calls.setdefault(c["index"], {"name": "", "arguments": ""})
                        f = c.get("function", {})
                        slot["name"] += f.get("name") or ""
                        slot["arguments"] += f.get("arguments") or ""
        end = time.time()
        return {"text": "".join(text), "thinking": "".join(think),
                "tool_calls": [calls[i] for i in sorted(calls)], "finish": finish,
                "start": start, "end": end, "wall_s": end - start,
                "ttft_s": (first or end) - start, "timings": timings}
