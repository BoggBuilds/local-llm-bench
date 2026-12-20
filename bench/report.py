"""Builds summary.json, tables.md and the infographic for the models in config.json.

Usage: python -m bench.regrade && python -m bench.report
Speed figures come from the run tagged "cool" if there is one, else the main run.
"""
import html
import json
import random
from collections import defaultdict
from statistics import mean

from .run import CFG, RAW, RESULTS
from .tasks import TASKS

MODELS = list(CFG["models"])
LABEL = {m: c["label"] for m, c in CFG["models"].items()}
MODES = {k: v for k, v in (("off", "Off"), ("low", "Low"), ("xhigh", "Extra high"))
         if k in CFG["repeats"]}
PROMPTS = {"code": "Code", "facts": "Explanation", "prose": "Story"}


def usd_per_million(joules_per_token):
    return joules_per_token * 1e6 / 3.6e6 * CFG["usd_per_kwh"]


def bootstrap_gap(per_task, n=10000):
    """95% interval for a pass-rate gap (second minus first of each pair), resampling tasks."""
    rnd = random.Random(0)
    gaps = [mean(b) - mean(a) for a, b in per_task]
    sims = sorted(mean(rnd.choices(gaps, k=len(gaps))) for _ in range(n))
    return [sims[int(n * .025)], sims[int(n * .975)]]


def speed_summary(pick):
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
    return {"gen": gen,
            "prompt": [{"tokens": g[0]["timings"]["prompt_n"],
                        "tps": mean(r["timings"]["prompt_per_second"] for r in g),
                        "ttft_s": mean(r["ttft_s"] for r in g)} for _, g in sorted(by_step.items())],
            "pair_tps": mean(r["tps"] for r in pairs),
            "pair_worst_ttft_s": max(r["worst_ttft_s"] for r in pairs)}


def summarise():
    rows = [json.loads(x) for x in RAW.read_text(encoding="utf-8").splitlines()]
    grades = json.loads((RESULTS / "grades.json").read_text())
    missing = [m for m in MODELS if not any(r["model"] == m for r in rows)]
    if missing:
        raise SystemExit(f"No results in {RAW} for: {', '.join(missing)}")
    out = {"models": {}, "gap": {}}
    for m in MODELS:
        mine = [r for r in rows if r["model"] == m]
        s = {"load": next(r for r in mine if r["kind"] == "load"),
             "speed_hot": speed_summary([r for r in mine if not r.get("tag")])}
        cool = [r for r in mine if r.get("tag") == "cool"]
        s["speed_cool"] = speed_summary(cool) if cool else s["speed_hot"]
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
                "wh_per_pass": joules / 3600 / max(1, good),
                "categories": {c: [sum(v), len(v)] for c, v in cats.items()}}
        out["models"][m] = s
    # Each model is compared with the first one in config.json.
    for m in MODELS[1:]:
        out["gap"][m] = {}
        for mode in MODES:
            per = defaultdict(lambda: ([], []))
            for r in rows:
                if r["kind"] == "quality" and r["mode"] == mode and r["model"] in (MODELS[0], m):
                    per[r["task"]][r["model"] == m].append(grades[r["key"]])
            out["gap"][m][mode] = bootstrap_gap(list(per.values()))
    return out


def tables(s):
    every = [s["models"][m] for m in MODELS]
    speed = [x["speed_cool"] for x in every]
    head = "| | " + " | ".join(LABEL.values()) + " |\n|---|" + "---:|" * len(MODELS) + "\n"

    def row(name, cells):
        return f"| {name} | " + " | ".join(cells) + " |\n"

    t = ["### Speed, memory and energy\n", head]
    for p, n in PROMPTS.items():
        t.append(row(f"{n}, tokens/s (range)",
                     [f"{x['gen'][p]['tps']:.0f} ({x['gen'][p]['min']:.0f}–{x['gen'][p]['max']:.0f})" for x in speed]))
    for i, first in enumerate(speed[0]["prompt"]):
        t.append(row(f"First token, ~{first['tokens']:,}-token prompt", [f"{x['prompt'][i]['ttft_s']:.1f} s" for x in speed]))
    t.append(row("Two requests at once, combined tokens/s", [f"{x['pair_tps']:.0f}" for x in speed]))
    t.append(row("Two requests at once, longest wait to start", [f"{x['pair_worst_ttft_s']:.1f} s" for x in speed]))
    t.append(row("Load time", [f"{x['load']['reload_s']:.1f} s" for x in every]))
    t.append(row("Peak VRAM in use", [f"{x['vram_mib'] / 1024:.1f} GiB" for x in every]))
    for p, n in PROMPTS.items():
        t.append(row(f"{n}, GPU electricity per 1M tokens", [f"${x['gen'][p]['usd_per_million']:.3f}" for x in speed]))
    t += ["\n### Quality\n", head]
    for mode, n in MODES.items():
        q = [x["quality"][mode] for x in every]
        t.append(row(f"**Thinking {n.lower()}: passed**", [f"{x['passed']}/{x['total']} ({x['rate']:.0%})" for x in q]))
        t.append(row("Cut off at token limit", [str(x["cut_off"]) for x in q]))
        t.append(row("Average time per task", [f"{x['seconds']:.1f} s" for x in q]))
        t.append(row("GPU energy per passed task", [f"{x['wh_per_pass']:.2f} Wh" for x in q]))
    t.append("\n### Passed by category\n")
    t.append(row("", [f"{LABEL[m]}, {n.lower()}" for n in MODES.values() for m in MODELS]).replace("|  |", "| |", 1))
    t.append("|---|" + "---:|" * (len(MODELS) * len(MODES)) + "\n")
    for c in next(iter(every[0]["quality"].values()))["categories"]:
        t.append(row(c[0].upper() + c[1:], ["{}/{}".format(*x["quality"][mode]["categories"][c])
                                            for mode in MODES for x in every]))
    for m in MODELS[1:]:
        t.append(f"\nGap in pass rate ({LABEL[m]} minus {LABEL[MODELS[0]]}), with a 95% interval from resampling tasks:\n\n")
        for mode, n in MODES.items():
            lo, hi = s["gap"][m][mode]
            d = s["models"][m]["quality"][mode]["rate"] - every[0]["quality"][mode]["rate"]
            t.append(f"- Thinking {n.lower()}: {d * 100:+.0f} points ({lo * 100:+.0f} to {hi * 100:+.0f})\n")
    return "".join(t)


# ---------------------------------------------------------------- infographic
def bars(groups, fmt, top, unit):
    """Grouped horizontal bars. groups: [(label, [value per model])]."""
    out, y, x0, w = [], 4, 128, 340
    for label, vals in groups:
        out.append(f'<text class="row" x="{x0 - 12}" y="{y + 10 * len(vals) + 5}" text-anchor="end">{html.escape(label)}</text>')
        for i, v in enumerate(vals):
            yy, ww = y + i * 20, max(4, v / top * w)
            out.append(f'<path class="s{i + 1}" d="M{x0} {yy}h{ww - 4:.1f}q4 0 4 4v10q0 4 -4 4H{x0}z">'
                       f'<title>{html.escape(LABEL[MODELS[i]])}, {html.escape(label)}: {fmt(v)} {unit}</title></path>')
            out.append(f'<text class="val" x="{x0 + ww + 8:.1f}" y="{yy + 14}">{fmt(v)}</text>')
        y += 20 * len(vals) + 16
    return (f'<svg viewBox="0 0 540 {y - 12}" role="img"><line class="axis" x1="{x0}" x2="{x0}" y1="0" '
            f'y2="{y - 14}"/>{"".join(out)}</svg>')


def lines(series, xmax, ymax):
    """Time to first token against prompt length."""
    x = lambda v: 44 + v / xmax * 400
    y = lambda v: 186 - v / ymax * 170
    out = []
    for v in range(0, ymax + 1, ymax // 5):
        out.append(f'<line class="grid" x1="44" x2="444" y1="{y(v):.1f}" y2="{y(v):.1f}"/>'
                   f'<text class="tick" x="36" y="{y(v) + 4:.1f}" text-anchor="end">{v}</text>')
    for v in range(0, xmax + 1, 2000):
        out.append(f'<text class="tick" x="{x(v):.1f}" y="206" text-anchor="middle">{v:,}</text>')
    ends = []
    for i, pts in enumerate(series):
        d = "M" + "L".join(f"{x(a):.1f} {y(b):.1f}" for a, b in pts)
        out.append(f'<path class="l{i + 1}" d="{d}"/>')
        for a, b in pts:
            out.append(f'<circle class="s{i + 1} ring" cx="{x(a):.1f}" cy="{y(b):.1f}" r="5">'
                       f'<title>{html.escape(LABEL[MODELS[i]])}: {b:.1f} s at {a:,} tokens</title></circle>')
        a, b = pts[-1]
        ends.append([y(b) + 5, x(a) + 12, b])
    # Spread end labels that would overlap, keeping them in the same order as the lines.
    ends.sort()
    for prev, cur in zip(ends, ends[1:]):
        cur[0] = max(cur[0], prev[0] + 14)
    for ty, tx, b in ends:
        out.append(f'<text class="val" x="{tx:.1f}" y="{ty:.1f}">{b:.1f} s</text>')
    return f'<svg viewBox="0 0 540 226" role="img">{"".join(out)}<text class="tick" x="244" y="224" text-anchor="middle">prompt length in tokens</text></svg>'


# Fixed order, checked for colour-blind separation between neighbours (light, dark).
COLOURS = [("#257de0", "#338ced"), ("#f47230", "#e76624"), ("#00b894", "#00a888"), ("#f2a600", "#d28e05"),
           ("#ee7fac", "#e24d8b"), ("#008a17", "#0aac23"), ("#6a4ce2", "#9887ef"), ("#ec4647", "#eb6263")]


def tiles(s, shared):
    speed = {m: mean(g["tps"] for g in s["models"][m]["speed_cool"]["gen"].values()) for m in MODELS}
    best = {m: max(s["models"][m]["quality"].items(), key=lambda kv: kv[1]["rate"]) for m in MODELS}
    name = lambda m: html.escape(LABEL[m])
    out = []
    if len(MODELS) > 1:
        fast, slow = max(speed, key=speed.get), min(speed, key=speed.get)
        gen = {m: s["models"][m]["speed_cool"]["gen"] for m in (fast, slow)}
        ratio = mean(gen[fast][p]["tps"] / gen[slow][p]["tps"] for p in PROMPTS)
        if ratio < 1.05:
            out.append(("Same speed", f"average writing speed within {max(1, round((ratio - 1) * 100))}% "
                                      f"across {'all' if len(MODELS) > 2 else 'both'} models"))
        else:
            out.append((f"{ratio:.1f}× faster", f"{name(fast)}'s average writing speed compared with {name(slow)}"))
    else:
        out.append((f"{speed[MODELS[0]]:.0f} tok/s", "average writing speed"))
    # "off" can have several attempts per task, so show percentages when the totals differ.
    high = max(b[1]["rate"] for b in best.values())
    shown = MODELS if len(MODELS) <= 2 else [m for m in MODELS if best[m][1]["rate"] == high]
    totals = {best[m][1]["total"] for m in shown}
    marks = shown if len(MODELS) <= 2 else shown[:1]
    score = (" vs ".join(str(best[m][1]["passed"]) for m in marks) + f" of {totals.pop()}" if len(totals) == 1
             else " vs ".join(f"{best[m][1]['rate']:.0%}" for m in marks))
    which = ", ".join(f"{name(m)} with thinking {MODES[best[m][0]].lower()}" for m in shown)
    out.append((score, ("top score for tasks passed: " if len(MODELS) > 2 else "tasks passed at each model's best setting: " if len(MODELS) == 2
                         else "tasks passed at the best setting: ") + which))
    both = {m: v for m, v in shared.items() if m in MODELS}
    if both:
        code = {m: s["models"][m]["speed_cool"]["gen"]["code"]["tps"] for m in both}
        m = min(both, key=lambda x: both[x] / code[x])
        out.append((f"{code[m]:.0f} → {both[m]:.0f} tok/s",
                    f"{name(m)} writing code alone, then in a quick sample with both models loaded"))
    else:
        cost = {m: mean(g["usd_per_million"] for g in s["models"][m]["speed_cool"]["gen"].values()) for m in MODELS}
        m = min(cost, key=cost.get)
        out.append((f"{cost[m] * 100:.1f}¢", f"of GPU power per million tokens for {name(m)}"
                    + (", the lowest" if len(MODELS) > 1 else "")))
    return "".join(f'<div class="tile"><b>{a}</b><span>{b}</span></div>\n' for a, b in out)


def infographic(s, shared):
    every = [s["models"][m] for m in MODELS]
    speed = [x["speed_cool"] for x in every]
    modes = {k: f"Thinking {n.lower()}" if k == "off" else n for k, n in MODES.items()}
    gen = [(n, [x["gen"][p]["tps"] for x in speed]) for p, n in PROMPTS.items()]
    qual = [(n, [x["quality"][k]["rate"] * 100 for x in every]) for k, n in modes.items()]
    secs = [(n, [x["quality"][k]["seconds"] for x in every]) for k, n in modes.items()]
    cost = [(n, [x["gen"][p]["usd_per_million"] * 100 for x in speed]) for p, n in PROMPTS.items()]
    ttft = [[(p["tokens"], p["ttft_s"]) for p in x["prompt"]] for x in speed]
    ymax = next(v for v in (5, 10, 20, 50, 100, 200, 500, 1000) if v >= max(b for x in ttft for _, b in x))
    top = lambda groups: max(max(v) for _, v in groups) * 1.15
    esc = html.escape
    slots = [f"{LABEL[m]} {CFG['models'][m]['slots']}" for m in MODELS if "slots" in CFG["models"][m]]
    waits = ", ".join(f"{x['pair_worst_ttft_s']:.1f} s for {esc(LABEL[m])}" for m, x in zip(MODELS, speed))
    runs = ", ".join(f"{n.lower()} {CFG['repeats'][k]}" for k, n in MODES.items())
    cuts = "; ".join(f"{n.lower()}: " + ", ".join(f"{LABEL[m]} {s['models'][m]['quality'][k]['cut_off']}" for m in MODELS)
                     for k, n in MODES.items())
    key = "".join(
        f'<span><i style="background:var(--s{i + 1})"></i>{esc(LABEL[m])} <small>'
        + esc(", ".join(x for x in (CFG["models"][m].get("kind"), CFG["models"][m].get("quant"),
                                    f"{every[i]['vram_mib'] / 1024:.1f} GiB VRAM in use") if x))
        + "</small></span>" for i, m in enumerate(MODELS))
    light = "".join(f"--s{i + 1}:{c[0]};" for i, c in enumerate(COLOURS))
    dark = "".join(f"--s{i + 1}:{c[1]};" for i, c in enumerate(COLOURS))
    fills = "".join(f".s{i}{{fill:var(--s{i})}}.l{i}{{stroke:var(--s{i});fill:none;stroke-width:2;"
                    "stroke-linejoin:round;stroke-linecap:round}" for i in range(1, len(COLOURS) + 1))

    def card(title, sub, body):
        return f"<section><h2>{title}</h2><p>{esc(sub)}</p>{body}</section>"

    cards = [
        card("Writing speed", "Tokens per second, higher is better", bars(gen, lambda v: f"{v:.0f}", top(gen), "tokens/s")),
        card("Wait for the first word", "Seconds, lower is better", lines(ttft, 10000, ymax)),
        card("Tasks passed", f"Percent of {len(TASKS)} code-graded tasks, higher is better", bars(qual, lambda v: f"{v:.0f}%", 115, "")),
        card("Time per task", "Average seconds including thinking, lower is better", bars(secs, lambda v: f"{v:.1f}", top(secs), "s")),
        card("Electricity cost", f"US cents of GPU power per million tokens written, at ${CFG['usd_per_kwh']:.2f}/kWh",
             bars(cost, lambda v: f"{v:.1f}¢", top(cost), "")),
        card("Two requests at once", "Combined tokens per second, higher is better",
             bars([("Throughput", [x["pair_tps"] for x in speed])], lambda v: f"{v:.0f}", max(x["pair_tps"] for x in speed) * 1.15, "tokens/s")
             + f'<p style="margin:18px 0 0">Longest wait to start: {waits}.'
             + (f" Request slots: {esc(', '.join(slots))}." if slots else "") + "</p>")]
    title = esc(CFG.get("title") or " vs ".join(LABEL.values()))
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width">
<title>{title}</title>
<style>
:root{{--page:#f9f9f9;--card:#fff;--ink:#191919;--ink2:#666;--grid:#e7e7e7;{light}color-scheme:light}}
@media (prefers-color-scheme:dark){{:root{{--page:#0b0b0b;--card:#191919;--ink:#efefef;--ink2:#9c9c9c;--grid:#303030;{dark}color-scheme:dark}}}}
*{{box-sizing:border-box}}body{{margin:0;background:var(--page);color:var(--ink);font:16px/1.45 "Segoe UI",system-ui,sans-serif}}
main{{max-width:1200px;margin:auto;padding:44px 40px 32px}}h1{{font-size:40px;line-height:1.15;margin:0 0 8px;letter-spacing:-.01em;text-wrap:balance}}
.lede{{font-size:19px;color:var(--ink2);margin:0 0 20px}}.key{{display:flex;gap:10px 28px;flex-wrap:wrap;margin:0 0 20px;font-weight:600}}
.key i{{display:inline-block;width:14px;height:14px;border-radius:4px;margin-right:8px;vertical-align:-1px}}
.key small{{font-weight:400;color:var(--ink2);font-size:14px}}
.tiles,.cards{{display:grid;gap:16px;margin-bottom:16px}}.tiles{{grid-template-columns:repeat(3,1fr)}}.cards{{grid-template-columns:1fr 1fr}}
section,.tile{{background:var(--card);border-radius:12px;padding:20px 22px}}.tile b{{display:block;font-size:38px;line-height:1.15;font-weight:600}}
.tile span{{color:var(--ink2)}}h2{{font-size:20px;margin:0}}section p{{margin:2px 0 14px;color:var(--ink2);font-size:14.5px}}
svg{{width:100%;display:block;overflow:visible}}svg text{{fill:var(--ink);font-size:15px}}svg .val{{font-weight:600}}svg .tick{{fill:var(--ink2);font-size:13px}}
{fills}
.ring{{stroke:var(--card);stroke-width:2}}.grid,.axis{{stroke:var(--grid);stroke-width:1}}
footer{{color:var(--ink2);font-size:13.5px;margin-top:20px}}
@media(max-width:800px){{main{{padding:24px 16px}}.tiles,.cards{{grid-template-columns:1fr}}h1{{font-size:29px}}}}
</style></head><body><main>
<h1>{title}</h1>
<p class="lede">{esc(CFG.get("subtitle", ""))}</p>
<div class="key">{key}</div>
<div class="tiles">
{tiles(s, shared)}</div>
<div class="cards">
{chr(10).join(cards)}
</div>
<footer>{esc(CFG.get("notes", ""))} Attempts per task by thinking setting: {runs}. Answers cut off at the token limit count as failed ({esc(cuts)}).</footer>
</main></body></html>"""


def main():
    if len(MODELS) > len(COLOURS):
        raise SystemExit(f"The infographic supports up to {len(COLOURS)} models.")
    s = summarise()
    sample = RESULTS / "shared_gpu_sample.json"  # optional
    shared = json.loads(sample.read_text(encoding="utf-8"))["tokens_per_second"] if sample.exists() else {}
    # Keep the settings with the results, so config.json is free for the next comparison.
    (RESULTS / "config.json").write_text(json.dumps(CFG, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    (RESULTS / "summary.json").write_text(json.dumps(s, indent=1), encoding="utf-8")
    (RESULTS / "tables.md").write_text(tables(s), encoding="utf-8")
    (RESULTS / "infographic.html").write_text(infographic(s, shared), encoding="utf-8")
    print(tables(s))


if __name__ == "__main__":
    main()
