# Local LLM Bench

Compare AI models running on your own computer by speed, electricity cost and answer quality. It tests one to eight models through llama.cpp's `llama-server`, grades 46 tasks with code, and builds tables and an infographic.

- [Test your own models](#testing-other-models)
- [How the tests work](docs/TESTS.md)

| Comparison | Hardware | Date |
|---|---|---|
| [Qwen3.8 27B vs Qwen4 35B-A3B](#qwen38-27b-vs-qwen4-35b-a3b) | RTX 5090 Laptop, 24 GB | 15 December 2026 |

## Qwen3.8 27B vs Qwen4 35B-A3B

![Infographic comparing the two models](results/qwen3.8-vs-qwen4/infographic.png)

- **Qwen4 35B-A3B is the better default on this machine.** It writes about 1.8 times as fast, starts answering a 10,000-token prompt in 3.5 s instead of 9.8 s, and uses about half the GPU electricity per token.
- **Quality is level at each model's best setting.** Both passed 43 of 46 tasks: Qwen3.8 with low thinking, Qwen4 with extra-high thinking. Qwen4 still averaged less time per task (10.5 s against 16.0 s).
- **Turn thinking on for anything that matters.** With it off, the models passed 59% and 66%.
- **Avoid extra-high thinking on Qwen3.8 with a limit of 8,000 tokens or less.** All 7 of its failures there were answers that ran out of tokens.
- **Load only one of them at a time.** With both loaded, Qwen4 fell to about 16 tokens/s in a quick sample, against 185 alone.
- **Qwen3.8 still has advantages.** It needs 3.5 GiB less VRAM and far less RAM, and loads in 5 s instead of 21 s.

### Speed, memory and energy
| | Qwen3.8 27B | Qwen4 35B-A3B |
|---|---:|---:|
| Code, tokens/s (range) | 95 (87–99) | 185 (176–195) |
| Explanation, tokens/s (range) | 73 (72–75) | 125 (122–127) |
| Story, tokens/s (range) | 46 (45–48) | 85 (78–91) |
| First token, ~850-token prompt | 0.9 s | 0.5 s |
| First token, ~1,669-token prompt | 1.8 s | 0.8 s |
| First token, ~3,339-token prompt | 3.3 s | 1.3 s |
| First token, ~6,639-token prompt | 6.4 s | 2.3 s |
| First token, ~9,948-token prompt | 9.8 s | 3.5 s |
| Two requests at once, combined tokens/s | 54 | 127 |
| Two requests at once, longest wait to start | 6.0 s | 0.4 s |
| Load time | 4.6 s | 21.4 s |
| Peak VRAM in use | 17.0 GiB | 20.5 GiB |
| Code, GPU electricity per 1M tokens | $0.048 | $0.025 |
| Explanation, GPU electricity per 1M tokens | $0.063 | $0.034 |
| Story, GPU electricity per 1M tokens | $0.100 | $0.054 |

### Quality
| | Qwen3.8 27B | Qwen4 35B-A3B |
|---|---:|---:|
| **Thinking off: passed** | 82/138 (59%) | 91/138 (66%) |
| Cut off at token limit | 17 | 5 |
| Average time per task | 6.8 s | 2.5 s |
| GPU energy per passed task | 0.31 Wh | 0.09 Wh |
| **Thinking low: passed** | 43/46 (93%) | 41/46 (89%) |
| Cut off at token limit | 1 | 1 |
| Average time per task | 16.0 s | 6.3 s |
| GPU energy per passed task | 0.47 Wh | 0.16 Wh |
| **Thinking extra high: passed** | 39/46 (85%) | 43/46 (93%) |
| Cut off at token limit | 7 | 3 |
| Average time per task | 40.1 s | 10.5 s |
| GPU energy per passed task | 1.23 Wh | 0.28 Wh |

### Passed by category
| | Qwen3.8 27B, off | Qwen4 35B-A3B, off | Qwen3.8 27B, low | Qwen4 35B-A3B, low | Qwen3.8 27B, extra high | Qwen4 35B-A3B, extra high |
|---|---:|---:|---:|---:|---:|---:|
| Reasoning | 16/36 | 27/36 | 11/12 | 11/12 | 11/12 | 12/12 |
| Coding | 16/24 | 15/24 | 6/8 | 6/8 | 2/8 | 5/8 |
| Instructions | 6/24 | 9/24 | 8/8 | 6/8 | 8/8 | 8/8 |
| Extraction | 11/18 | 8/18 | 6/6 | 6/6 | 6/6 | 6/6 |
| Document QA | 21/24 | 21/24 | 8/8 | 8/8 | 8/8 | 8/8 |
| Tool calling | 12/12 | 11/12 | 4/4 | 4/4 | 4/4 | 4/4 |

Gap in pass rate (Qwen4 minus Qwen3.8), with a 95% interval from resampling tasks:

- Thinking off: +7 points (-3 to +17)
- Thinking low: -4 points (-13 to +4)
- Thinking extra high: +9 points (+2 to +17)

### Setup

| | Qwen3.8 27B | Qwen4 35B-A3B |
|---|---|---|
| Type | Dense | Mixture of experts |
| Quantization | Q4_K_M | UD-IQ4_XS (Unsloth) |
| File size | 16.8 GB | 32.0 GB, of which 11.5 GB is an n-gram embedding table |
| Context | 16,384 | 16,384 |
| Parallel slots | 1 | 2 |
| KV cache (keys / values) | q8_0 / q8_0 | q8_0 / q4_0 |
| Load mode | none | mmap |

Both used `n-gpu-layers = 99`, flash attention and `draft-mtp` speculative decoding with up to 5 draft tokens. Hardware: RTX 5090 Laptop (24 GB), Core Ultra 9 275HX, 32 GB RAM, Windows 11, on mains power. llama.cpp build b13304.

### Method

This is a summary. [docs/TESTS.md](docs/TESTS.md) explains every test, how it is scored and which script runs it.

- **One model at a time.** Every model is unloaded before each test, and each request records whether another model was loaded. None was.
- **Speed.** Three 600-token runs for each of three prompts, and three runs at each of five prompt lengths, with prompt caching off. The figures come from a run that started with the GPU at 56 °C for both models. In an earlier run without the cooldown, average writing speeds were within about 5%, but two-request throughput differed more (64 against 54 tokens/s for Qwen3.8, 139 against 127 for Qwen4).
- **Cost.** GPU power sampled twice a second, priced at $0.17/kWh. It leaves out the CPU, RAM, screen and charger losses, so the true cost is higher. Change the price in `config.json`.
- **Quality.** 46 tasks written for this benchmark: reasoning (12), coding (8), instruction following (8), document questions (8), extraction (6) and tool calling (4). Code grades every answer. Both models use the sampling settings stored in their files (temperature 1.0, top-k 20, top-p 0.95).
- **Attempts and limits.** Thinking off: 3 attempts per task, 2,048 tokens. Low and extra high: 1 attempt, 8,000 tokens. An answer cut off at the limit counts as failed.

### Limits of this test

- 46 tasks is a small set. The gaps with thinking off and low are within the margin of error.
- This compares two specific quantized files with these settings, not the models in general. Quantization, cache precision and slot count differ.
- The two-requests test mostly reflects the slot setting: with one slot, the second request has to wait.
- Writing speed depends heavily on the text, because speculative decoding guesses code better than prose.
- The sample with both models loaded used a different coding prompt and 300-token answers, so the size of that slowdown is approximate.
- With thinking off, Qwen4 invented a weather forecast in 1 of 12 tool tasks instead of calling the tool.
- Three answers first marked wrong by an overly strict safety check on harmless code were re-graded: one for Qwen3.8 and two for Qwen4.

## Run it yourself

Needs Python 3.10 or later, an NVIDIA GPU, and Windows for the server script. There are no packages to install.

1. Set the llama.cpp folder in `start-bench-server.bat`, and check that the model names in `config.json` match your `models.ini`.
2. Start the server with `start-bench-server.bat`. It allows one loaded model at a time.
3. Run:

```
python -m bench.run
python -m bench.run --suites speed --tag cool --cool 56
python -m bench.regrade
python -m bench.report
```

The benchmark unloads every model on that server. An interrupted run continues where it stopped; use a new `results_dir` to start again. `python tests/test_tasks.py` checks the graders.

**The coding tasks run code written by the models on your computer.** It runs in a separate process with a time limit and a list of allowed imports. That is a guard against accidents, not a secure sandbox.

## Testing other models

The tests, grading, tables and infographic work for one to eight chat models. Everything specific to a comparison is in `config.json`:

1. Add the models to your `models.ini` with the same context size, at least 16,384.
2. List them under `models` in `config.json`. Each name must match its section in `models.ini`. `label` is the display name; `kind`, `quant` and `slots` are optional notes shown in the infographic.
3. Set `results_dir` to a new folder, such as `results/gemma-vs-kimi`, so each comparison keeps its own files.
4. Replace `title` and `subtitle`, and clear `notes`. Those describe this comparison.
5. Set `usd_per_kwh` to your electricity price.
6. Run the same commands as above.

**Thinking settings.** The script sends `enable_thinking`, plus a `reasoning_effort` of `low` or `xhigh`. If a model doesn't support those levels, remove `low` and `xhigh` from `repeats`.

**Comparisons.** Pass-rate gaps are measured against the first model listed. The conclusions in this README are written by hand, so add your own section and a row in the table at the top.

**Image.** The report writes an HTML page. For a PNG, open `infographic.html` in a browser and take a full-page screenshot.

## Files

Each comparison has its own folder, such as `results/qwen3.8-vs-qwen4/`:

- `raw.jsonl`: every prompt result, answer, timing and power reading
- `grades.json`: final pass or fail for each answer
- `summary.json`, `tables.md`: the figures shown above
- `infographic.html`: the infographic with hover values and dark mode
- `config.json`: the settings used

## License

[MIT](LICENSE)
