"""Builds results/summary.json, results/tables.md and docs/infographic.html.

Usage: python -m bench.regrade && python -m bench.report
Speed figures come from the cool-start run; quality from the main run.
"""
import html
import json
import random
from collections import defaultdict
from statistics import mean

from .run import CFG, RAW, ROOT

MODELS = list(CFG["models"])
LABEL = {m: c["label"] for m, c in CFG["models"].items()}
MODES = {"off": "Off", "low": "Low", "xhigh": "Extra high"}
PROMPTS = {"code": "Code", "facts": "Explanation", "prose": "Story"}


def usd_per_million(joules_per_token):
    return joules_per_token * 1e6 / 3.6e6 * CFG["usd_per_kwh"]


def bootstrap_gap(per_task, n=10000):
    """95% interval for the pass-rate gap (second minus first model), resampling tasks."""
    rnd = random.Random(0)
    gaps = [mean(b) - mean(a) for a, b in per_task]
    sims = sorted(mean(rnd.choices(gaps, k=len(gaps))) for _ in range(n))
    return [sims[int(n * .025)], sims[int(n * .975)]]


def summarise():
    rows = [json.loads(x) for x in RAW.read_text(encoding="utf-8").splitlines()]
    grades = json.loads((ROOT / "results" / "grades.json").read_text())
    out = {"models": {}, "gap": {}}
    for m in MODELS:
        mine = [r for r in rows if r["model"] == m]
        cool = [r for r in mine if r.get("tag") == "cool"]
        s = {"load": next(r for r in mine if r["kind"] == "load")}
        for tag, pick in (("cool", cool), ("hot", [r for r in mine if not r.get("tag")])):
            gen = {}
            for p in PROMPTS:
                g = [r for r in pick if r["kind"] == "gen" and r["prompt"] == p]
                tps = [r["timings"]["predicted_per_second"] for r in g]
                jpt = mean(r["gpu"]["joules"] / r["timings"]["predicted_n"] for r in g)
                gen[p] = {"tps": mean(tps), "min": min(tps), "max": max(tps), "j_per_token": jpt,
                          "usd_per_million": usd_per_million(jpt),
                          "watts": mean(r["gpu"]["avg_w"] for r in g),
                          "temp_c": [min(r["gpu"]["temp_c"] for r in g), max(r["gpu"]["temp_c"] for r in g)],
                          "draft_accept": sum(r["timings"].get("draft_n_accepted", 0) for r in g)
                          / max(1, sum(r["timings"].get("draft_n", 0) for r in g))}
            by_step = defaultdict(list)
            for r in pick:
                if r["kind"] == "prompt":
                    by_step[r["step"]].append(r)
            pairs = [r for r in pick if r["kind"] == "pair"]
            s[f"speed_{tag}"] = {
                "gen": gen,
                "prompt": [{"tokens": g[0]["timings"]["prompt_n"],
                            "tps": mean(r["timings"]["prompt_per_second"] for r in g),
                            "ttft_s": mean(r["ttft_s"] for r in g)} for _, g in sorted(by_step.items())],
                "pair_tps": mean(r["tps"] for r in pairs),
                "pair_worst_ttft_s": max(r["worst_ttft_s"] for r in pairs)}
        s["vram_mib"] = max(r["gpu"]["vram_mib"] for r in mine if r["kind"] == "gen")
        s["quality"] = {}
        for mode in MODES:
            q = [r for r in mine if r["kind"] == "quality" and r["mode"] == mode]
            cats = defaultdict(list)
            for r in q:
                cats[r["category"]].append(grades[r["key"]])
            good = sum(grades[r["key"]] for r in q)
            joules = sum(r["gpu"]["joules"] for r in q)
            s["quality"][mode] = {
                "passed": good, "total": len(q), "rate": good / len(q),
                "cut_off": sum(r["finish"] == "length" and not grades[r["key"]] for r in q),
                "seconds": mean(r["wall_s"] for r in q),
                "tokens": mean(r["timings"]["predicted_n"] for r in q),
                "wh_per_pass": joules / 3600 / good,
                "categories": {c: [sum(v), len(v)] for c, v in cats.items()}}
        out["models"][m] = s
    for mode in MODES:
        per = defaultdict(lambda: ([], []))
        for r in rows:
            if r["kind"] == "quality" and r["mode"] == mode:
                per[r["task"]][MODELS.index(r["model"])].append(grades[r["key"]])
        out["gap"][mode] = bootstrap_gap(list(per.values()))
    return out


def tables(s):
    a, b = (s["models"][m] for m in MODELS)
    head = f"| | {LABEL[MODELS[0]]} | {LABEL[MODELS[1]]} |\n|---|---:|---:|\n"
    sa, sb = a["speed_cool"], b["speed_cool"]
    t = ["### Speed, memory and energy\n", head]
    for p, n in PROMPTS.items():
        x, y = sa["gen"][p], sb["gen"][p]
        t.append(f"| {n}, tokens/s (range) | {x['tps']:.0f} ({x['min']:.0f}–{x['max']:.0f}) | "
                 f"{y['tps']:.0f} ({y['min']:.0f}–{y['max']:.0f}) |\n")
    for x, y in zip(sa["prompt"], sb["prompt"]):
        t.append(f"| First token, ~{x['tokens']:,}-token prompt | {x['ttft_s']:.1f} s | {y['ttft_s']:.1f} s |\n")
    t.append(f"| Two requests at once, combined tokens/s | {sa['pair_tps']:.0f} | {sb['pair_tps']:.0f} |\n")
    t.append(f"| Two requests at once, longest wait to start | {sa['pair_worst_ttft_s']:.1f} s | {sb['pair_worst_ttft_s']:.1f} s |\n")
    t.append(f"| Load time | {a['load']['reload_s']:.1f} s | {b['load']['reload_s']:.1f} s |\n")
    t.append(f"| Peak VRAM in use | {a['vram_mib'] / 1024:.1f} GiB | {b['vram_mib'] / 1024:.1f} GiB |\n")
    for p, n in PROMPTS.items():
        x, y = sa["gen"][p], sb["gen"][p]
        t.append(f"| {n}, GPU electricity per 1M tokens | ${x['usd_per_million']:.3f} | ${y['usd_per_million']:.3f} |\n")
    t += ["\n### Quality\n", head]
    for mode, n in MODES.items():
        x, y = a["quality"][mode], b["quality"][mode]
        t.append(f"| **Thinking {n.lower()}: passed** | {x['passed']}/{x['total']} ({x['rate']:.0%}) | "
                 f"{y['passed']}/{y['total']} ({y['rate']:.0%}) |\n")
        t.append(f"| Cut off at token limit | {x['cut_off']} | {y['cut_off']} |\n")
        t.append(f"| Average time per task | {x['seconds']:.1f} s | {y['seconds']:.1f} s |\n")
        t.append(f"| GPU energy per passed task | {x['wh_per_pass']:.2f} Wh | {y['wh_per_pass']:.2f} Wh |\n")
    t.append("\n### Passed by category\n")
    t.append("| | " + " | ".join(f"{LABEL[m]}, {n.lower()}" for n in MODES.values() for m in MODELS) + " |\n")
    t.append("|---|" + "---:|" * 6 + "\n")
    for c in a["quality"]["off"]["categories"]:
        t.append(f"| {c[0].upper() + c[1:]} | " + " | ".join(
            "{}/{}".format(*s["models"][m]["quality"][mode]["categories"][c])
            for mode in MODES for m in MODELS) + " |\n")
    t.append("\nGap in pass rate (Qwen4 minus Qwen3.8), with a 95% interval from resampling tasks:\n\n")
    for mode, n in MODES.items():
        lo, hi = s["gap"][mode]
        d = b["quality"][mode]["rate"] - a["quality"][mode]["rate"]
        t.append(f"- Thinking {n.lower()}: {d * 100:+.0f} points ({lo * 100:+.0f} to {hi * 100:+.0f})\n")
    return "".join(t)


# ---------------------------------------------------------------- infographic
def bars(groups, fmt, top, unit):
    """Grouped horizontal bars. groups: [(label, [value per model])]."""
    out, y, x0, w = [], 4, 128, 340
    for label, vals in groups:
        out.append(f'<text class="row" x="{x0 - 12}" y="{y + 25}" text-anchor="end">{html.escape(label)}</text>')
        for i, v in enumerate(vals):
            yy, ww = y + i * 20, max(4, v / top * w)
            out.append(f'<path class="s{i + 1}" d="M{x0} {yy}h{ww - 4:.1f}q4 0 4 4v10q0 4 -4 4H{x0}z">'
                       f'<title>{html.escape(LABEL[MODELS[i]])}, {html.escape(label)}: {fmt(v)} {unit}</title></path>')
            out.append(f'<text class="val" x="{x0 + ww + 8:.1f}" y="{yy + 14}">{fmt(v)}</text>')
        y += 56
    return (f'<svg viewBox="0 0 540 {y - 12}" role="img"><line class="axis" x1="{x0}" x2="{x0}" y1="0" '
            f'y2="{y - 14}"/>{"".join(out)}</svg>')


def lines(series, xmax, ymax):
    """Time to first token against prompt length."""
    x = lambda v: 44 + v / xmax * 400
    y = lambda v: 186 - v / ymax * 170
    out = []
    for v in range(0, ymax + 1, 2):
        out.append(f'<line class="grid" x1="44" x2="444" y1="{y(v):.1f}" y2="{y(v):.1f}"/>'
                   f'<text class="tick" x="36" y="{y(v) + 4:.1f}" text-anchor="end">{v}</text>')
    for v in range(0, xmax + 1, 2000):
        out.append(f'<text class="tick" x="{x(v):.1f}" y="206" text-anchor="middle">{v:,}</text>')
    for i, pts in enumerate(series):
        d = "M" + "L".join(f"{x(a):.1f} {y(b):.1f}" for a, b in pts)
        out.append(f'<path class="l{i + 1}" d="{d}"/>')
        for a, b in pts:
            out.append(f'<circle class="s{i + 1} ring" cx="{x(a):.1f}" cy="{y(b):.1f}" r="5">'
                       f'<title>{LABEL[MODELS[i]]}: {b:.1f} s at {a:,} tokens</title></circle>')
        a, b = pts[-1]
        out.append(f'<text class="val" x="{x(a) + 12:.1f}" y="{y(b) + 5:.1f}">{b:.1f} s</text>')
    return f'<svg viewBox="0 0 540 226" role="img">{"".join(out)}<text class="tick" x="244" y="224" text-anchor="middle">prompt length in tokens</text></svg>'


def infographic(s, shared):
    a, b = (s["models"][m] for m in MODELS)
    sa, sb = a["speed_cool"], b["speed_cool"]
    speed = [(n, [sa["gen"][p]["tps"], sb["gen"][p]["tps"]]) for p, n in PROMPTS.items()]
    qual = [(f"Thinking {n.lower()}" if k == "off" else n, [x["quality"][k]["rate"] * 100 for x in (a, b)])
            for k, n in MODES.items()]
    secs = [(f"Thinking {n.lower()}" if k == "off" else n, [x["quality"][k]["seconds"] for x in (a, b)])
            for k, n in MODES.items()]
    cost = [(n, [sa["gen"][p]["usd_per_million"] * 100, sb["gen"][p]["usd_per_million"] * 100])
            for p, n in PROMPTS.items()]
    ttft = [[(p["tokens"], p["ttft_s"]) for p in x["prompt"]] for x in (sa, sb)]
    ratio = mean(sb["gen"][p]["tps"] / sa["gen"][p]["tps"] for p in PROMPTS)
    best = {m: max(s["models"][m]["quality"].items(), key=lambda kv: kv[1]["rate"]) for m in MODELS}
    alone, both = sb["gen"]["code"]["tps"], shared["qwen4-35b-a3b"]
    cuts = ", ".join(f"{LABEL[m]} {s['models'][m]['quality']['xhigh']['cut_off']}" for m in MODELS)

    def card(title, sub, body, cls=""):
        return f'<section class="{cls}"><h2>{title}</h2><p>{sub}</p>{body}</section>'

    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width">
<title>Qwen3.8 27B vs Qwen4 35B-A3B on a 24 GB laptop GPU</title>
<style>
:root{{--page:#f9f9f9;--card:#fff;--ink:#191919;--ink2:#666;--grid:#e7e7e7;--s1:#257de0;--s2:#f47230;color-scheme:light}}
@media (prefers-color-scheme:dark){{:root{{--page:#0b0b0b;--card:#191919;--ink:#efefef;--ink2:#9c9c9c;--grid:#303030;--s1:#338ced;--s2:#e76624;color-scheme:dark}}}}
*{{box-sizing:border-box}}body{{margin:0;background:var(--page);color:var(--ink);font:16px/1.45 "Segoe UI",system-ui,sans-serif}}
main{{max-width:1200px;margin:auto;padding:44px 40px 32px}}h1{{font-size:40px;line-height:1.15;margin:0 0 8px;letter-spacing:-.01em;text-wrap:balance}}
.lede{{font-size:19px;color:var(--ink2);margin:0 0 20px}}.key{{display:flex;gap:28px;flex-wrap:wrap;margin:0 0 20px;font-weight:600}}
.key i{{display:inline-block;width:14px;height:14px;border-radius:4px;margin-right:8px;vertical-align:-1px}}
.key small{{font-weight:400;color:var(--ink2);font-size:14px}}
.tiles,.cards{{display:grid;gap:16px;margin-bottom:16px}}.tiles{{grid-template-columns:repeat(3,1fr)}}.cards{{grid-template-columns:1fr 1fr}}
section,.tile{{background:var(--card);border-radius:12px;padding:20px 22px}}.tile b{{display:block;font-size:38px;line-height:1.15;font-weight:600}}
.tile span{{color:var(--ink2)}}h2{{font-size:20px;margin:0}}section p{{margin:2px 0 14px;color:var(--ink2);font-size:14.5px}}
svg{{width:100%;display:block;overflow:visible}}svg text{{fill:var(--ink);font-size:15px}}svg .row{{fill:var(--ink)}}svg .val{{font-weight:600}}svg .tick{{fill:var(--ink2);font-size:13px}}
.s1{{fill:var(--s1)}}.s2{{fill:var(--s2)}}.l1,.l2{{fill:none;stroke-width:2;stroke-linejoin:round;stroke-linecap:round}}.l1{{stroke:var(--s1)}}.l2{{stroke:var(--s2)}}
.ring{{stroke:var(--card);stroke-width:2}}.grid,.axis{{stroke:var(--grid);stroke-width:1}}
footer{{color:var(--ink2);font-size:13.5px;margin-top:20px}}
@media(max-width:800px){{main{{padding:24px 16px}}.tiles,.cards{{grid-template-columns:1fr}}h1{{font-size:29px}}}}
</style></head><body><main>
<h1>Qwen3.8 27B vs Qwen4 35B-A3B on a 24 GB laptop GPU</h1>
<p class="lede">RTX 5090 Laptop, 32 GB RAM, llama.cpp, 16K context. One model loaded at a time.</p>
<div class="key"><span><i style="background:var(--s1)"></i>Qwen3.8 27B <small>dense, Q4_K_M, {a['vram_mib'] / 1024:.1f} GiB VRAM in use</small></span>
<span><i style="background:var(--s2)"></i>Qwen4 35B-A3B <small>mixture of experts, IQ4_XS, {b['vram_mib'] / 1024:.1f} GiB VRAM in use</small></span></div>
<div class="tiles">
<div class="tile"><b>{ratio:.1f}× faster</b><span>Qwen4's average writing speed compared with Qwen3.8</span></div>
<div class="tile"><b>{best[MODELS[0]][1]['passed']} vs {best[MODELS[1]][1]['passed']} of 46</b><span>tasks passed at each model's best setting: Qwen3.8 on {MODES[best[MODELS[0]][0]].lower()}, Qwen4 on {MODES[best[MODELS[1]][0]].lower()} thinking</span></div>
<div class="tile"><b>{alone:.0f} → {both:.0f} tok/s</b><span>Qwen4 writing code alone, then in a quick sample with both models loaded</span></div>
</div>
<div class="cards">
{card("Writing speed", "Tokens per second, higher is better", bars(speed, lambda v: f"{v:.0f}", max(max(v) for _, v in speed) * 1.12, "tokens/s"))}
{card("Wait for the first word", "Seconds, lower is better", lines(ttft, 10000, 10))}
{card("Tasks passed", "Percent of 46 code-graded tasks, higher is better", bars(qual, lambda v: f"{v:.0f}%", 112, ""))}
{card("Time per task", "Average seconds including thinking, lower is better", bars(secs, lambda v: f"{v:.1f}", max(max(v) for _, v in secs) * 1.12, "s"))}
{card("Electricity cost", f"US cents of GPU power per million tokens written, at ${CFG['usd_per_kwh']:.2f}/kWh", bars(cost, lambda v: f"{v:.1f}¢", max(max(v) for _, v in cost) * 1.15, ""))}
{card("Two requests at once", "Combined tokens per second. Qwen3.8 was set to 1 slot and Qwen4 to 2", bars([("Throughput", [sa["pair_tps"], sb["pair_tps"]])], lambda v: f"{v:.0f}", sb["pair_tps"] * 1.12, "tokens/s") + f'<p style="margin:18px 0 0">Longest wait to start: {sa["pair_worst_ttft_s"]:.1f} s for Qwen3.8, {sb["pair_worst_ttft_s"]:.1f} s for Qwen4.</p>')}
</div>
<footer>With only 46 tasks, the quality gaps at thinking off and low are within the margin of error; the extra-high gap comes mostly from answers cut off at the 8,000-token limit. Thinking off is the average of 3 attempts; low and extra high had 1 attempt. Cut-off answers count as failed (extra high: {cuts}). Speeds are averages of 3 runs from a cool GPU with draft-mtp speculative decoding. The models use different quantizations.</footer>
</main></body></html>"""


def main():
    s = summarise()
    shared = json.loads((ROOT / "results" / "shared_gpu_sample.json").read_text())["tokens_per_second"]
    (ROOT / "results" / "summary.json").write_text(json.dumps(s, indent=1), encoding="utf-8")
    (ROOT / "results" / "tables.md").write_text(tables(s), encoding="utf-8")
    (ROOT / "docs" / "infographic.html").write_text(infographic(s, shared), encoding="utf-8")
    print(tables(s))


if __name__ == "__main__":
    main()
