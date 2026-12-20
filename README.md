# Local LLM Bench

Compare AI models running on your own computer by speed, electricity cost and answer quality. It tests one to eight models through llama.cpp's `llama-server`, grades 46 tasks with code, and builds tables and an infographic.

- [Test your own models](#testing-other-models)
- [How the tests work](docs/TESTS.md)

| Comparison | Hardware | Date |
|---|---|---|
| [Muse Glimmer 1.5 30B with and without dflash](#muse-glimmer-15-30b-with-and-without-dflash) | RTX 5090 Laptop, 24 GB | 20 December 2026 |
| [Muse Glimmer 1.5 30B: Meta's 4-bit GGUF vs Unsloth's](#muse-glimmer-15-30b-metas-4-bit-gguf-vs-unsloths) | RTX 5090 Laptop, 24 GB | 20 December 2026 |
| [Qwen4 35B-A3B vs Muse Glimmer 1.5 30B](#qwen4-35b-a3b-vs-muse-glimmer-15-30b) | RTX 5090 Laptop, 24 GB | 20 December 2026 |
| [Qwen3.8 27B vs Qwen4 35B-A3B](#qwen38-27b-vs-qwen4-35b-a3b) | RTX 5090 Laptop, 24 GB | 15 December 2026 |

## Muse Glimmer 1.5 30B with and without dflash

![Infographic comparing Muse Glimmer with and without dflash](results/muse-glimmer-dflash-on-vs-off/infographic.png)

Unsloth's UD-Q4_K_XL file, run twice: once with its dflash draft model (`draft-dflash2`) and once without. Nothing else changed, and the vision projector was left out of both.

- **dflash makes writing about twice as fast.** Code went from 36 to 80 tokens/s and explanations from 35 to 77, 2.2 times as fast. Stories gained less, 35 to 55 (1.6 times), because they are harder for the draft model to predict: its guesses were accepted 28% of the time, against 55–57% for code and explanations.
- **Quality is unchanged.** Both passed 43 of 46 tasks with low thinking. The average task took 4.6 s with dflash and 11.3 s without.
- **It costs 2.4 GiB of VRAM** (17.3 against 14.9 GiB) and uses less than half the GPU electricity per token for code and explanations.
- **It does not speed up reading the prompt.** Time to first token was the same, about 7.6 s for a 9,000-token prompt.
- **Without dflash, speed was about 35 tokens/s for every kind of text.** Without the vision projector, the file with dflash used 1.8 GiB less VRAM than in the comparison below.

### Speed, memory and energy
| | Muse with dflash | Muse without dflash |
|---|---:|---:|
| Code, tokens/s (range) | 80 (73–84) | 36 (35–36) |
| Explanation, tokens/s (range) | 77 (76–79) | 35 (35–35) |
| Story, tokens/s (range) | 55 (54–55) | 35 (35–35) |
| First token, ~905-token prompt | 0.9 s | 0.9 s |
| First token, ~1,642-token prompt | 1.5 s | 1.6 s |
| First token, ~3,129-token prompt | 2.7 s | 2.8 s |
| First token, ~6,083-token prompt | 5.1 s | 5.2 s |
| First token, ~9,038-token prompt | 7.6 s | 7.7 s |
| Two requests at once, combined tokens/s | 59 | 33 |
| Two requests at once, longest wait to start | 8.0 s | 12.8 s |
| Load time | 5.9 s | 5.0 s |
| Peak VRAM in use | 17.3 GiB | 14.9 GiB |
| Code, GPU electricity per 1M tokens | $0.059 | $0.142 |
| Explanation, GPU electricity per 1M tokens | $0.066 | $0.144 |
| Story, GPU electricity per 1M tokens | $0.093 | $0.144 |

### Quality
| | Muse with dflash | Muse without dflash |
|---|---:|---:|
| **Thinking low: passed** | 43/46 (93%) | 43/46 (93%) |
| Cut off at token limit | 0 | 0 |
| Average time per task | 4.6 s | 11.3 s |
| GPU energy per passed task | 0.13 Wh | 0.34 Wh |

### Passed by category
| | Muse with dflash, low | Muse without dflash, low |
|---|---:|---:|
| Reasoning | 11/12 | 11/12 |
| Coding | 7/8 | 7/8 |
| Instructions | 7/8 | 7/8 |
| Extraction | 6/6 | 6/6 |
| Document QA | 8/8 | 8/8 |
| Tool calling | 4/4 | 4/4 |

Gap in pass rate (without minus with dflash), with a 95% interval from resampling tasks:

- Thinking low: +0 points (-7 to +7)

### Setup

Unsloth's `Muse-Glimmer-1.5-30B-UD-Q4_K_XL.gguf` with context 16,384, 1 slot, KV cache q8_0 / q8_0, temperature 1.0, top-k 64, top-p 0.95 and low thinking. With dflash, it also loaded Unsloth's `dflash-Muse-Glimmer-1.5-30B-Q4_K_M.gguf` draft model with `spec-type = draft-dflash2`, proposing up to 3 tokens at a time (the default). Same hardware and llama.cpp build as the comparisons below. Both settings were tested in one run, with the GPU at or below 56 °C before each. Every request ran with only the tested setting loaded, and re-grading changed no results. Quality was tested with low thinking only, one attempt per task.

## Muse Glimmer 1.5 30B: Meta's 4-bit GGUF vs Unsloth's

![Infographic comparing the two files](results/muse-glimmer-meta-vs-unsloth/infographic.png)

The same model in two 4-bit files of the same size: Meta's own GGUF (INT4 Q4_K) and Unsloth's UD-Q4_K_XL, which Unsloth says matches Meta's trained 4-bit weights more closely.

- **No measurable difference on this laptop.** Writing speed, time to first token, VRAM and RAM use were all within a few percent. Neither came near the 200–300 tokens/s Unsloth quotes for an RTX 5090, which most likely refers to the desktop card, with about twice the memory bandwidth.
- **Unsloth's file was about 9% slower at writing code** (80 against 88 tokens/s). Its draft model's guesses were accepted slightly less often (44% against 47%). For explanations and stories the two were level.
- **Unsloth's file passed one more task at each thinking level** (43 against 42 at low, 44 against 43 at extra high). That fits Unsloth's claim, but it is well within the margin of error, and each file had only one attempt per task.

### Speed, memory and energy
| | Muse Glimmer, Meta GGUF | Muse Glimmer, Unsloth GGUF |
|---|---:|---:|
| Code, tokens/s (range) | 88 (86–91) | 80 (74–83) |
| Explanation, tokens/s (range) | 77 (73–83) | 77 (76–79) |
| Story, tokens/s (range) | 56 (55–58) | 55 (54–56) |
| First token, ~905-token prompt | 0.9 s | 0.9 s |
| First token, ~1,642-token prompt | 1.5 s | 1.5 s |
| First token, ~3,129-token prompt | 2.7 s | 2.7 s |
| First token, ~6,083-token prompt | 5.1 s | 5.2 s |
| First token, ~9,038-token prompt | 7.6 s | 7.7 s |
| Two requests at once, combined tokens/s | 63 | 59 |
| Two requests at once, longest wait to start | 8.1 s | 6.5 s |
| Load time | 9.1 s | 11.7 s |
| Peak VRAM in use | 19.2 GiB | 19.1 GiB |
| Code, GPU electricity per 1M tokens | $0.057 | $0.066 |
| Explanation, GPU electricity per 1M tokens | $0.067 | $0.067 |
| Story, GPU electricity per 1M tokens | $0.092 | $0.095 |

### Quality
| | Muse Glimmer, Meta GGUF | Muse Glimmer, Unsloth GGUF |
|---|---:|---:|
| **Thinking low: passed** | 42/46 (91%) | 43/46 (93%) |
| Cut off at token limit | 0 | 0 |
| Average time per task | 4.7 s | 4.5 s |
| GPU energy per passed task | 0.14 Wh | 0.13 Wh |
| **Thinking extra high: passed** | 43/46 (93%) | 44/46 (96%) |
| Cut off at token limit | 3 | 2 |
| Average time per task | 22.8 s | 21.0 s |
| GPU energy per passed task | 0.71 Wh | 0.63 Wh |

### Passed by category
| | Muse Glimmer, Meta GGUF, low | Muse Glimmer, Unsloth GGUF, low | Muse Glimmer, Meta GGUF, extra high | Muse Glimmer, Unsloth GGUF, extra high |
|---|---:|---:|---:|---:|
| Reasoning | 11/12 | 11/12 | 12/12 | 11/12 |
| Coding | 6/8 | 7/8 | 5/8 | 7/8 |
| Instructions | 7/8 | 7/8 | 8/8 | 8/8 |
| Extraction | 6/6 | 6/6 | 6/6 | 6/6 |
| Document QA | 8/8 | 8/8 | 8/8 | 8/8 |
| Tool calling | 4/4 | 4/4 | 4/4 | 4/4 |

Gap in pass rate (Unsloth minus Meta), with a 95% interval from resampling tasks:

- Thinking low: +2 points (-4 to +11)
- Thinking extra high: +2 points (-4 to +11)

### Setup

| | Meta GGUF | Unsloth GGUF |
|---|---|---|
| Main file | `Muse-Glimmer-1.5-30B-INT4-Q4_K.gguf`, 15.7 GB | `Muse-Glimmer-1.5-30B-UD-Q4_K_XL.gguf`, 15.7 GB |
| Draft model | Meta's dflash draft, 1.9 GB | Unsloth's `dflash-...-Q4_K_M.gguf`, 1.9 GB |
| Vision projector (loaded, not used) | Meta's, 1.7 GB | Unsloth's `Q4_K_M`, 1.7 GB |

Everything else was identical: context 16,384, 1 slot, KV cache q8_0 / q8_0, `draft-dflash2`, temperature 1.0, top-k 64, top-p 0.95, `reasoning-effort = low` as the server default, and low thinking for the load and speed tests. Same hardware and llama.cpp build as the comparison below.

### Notes

- Both files were tested in one run, and the GPU was at or below 56 °C before each started. Every request ran with only the tested file loaded, and re-grading changed no results.
- Meta's file was also tested earlier the same day, in the comparison below. Its speeds matched within about 2%. Its quality results were identical, but that is expected rather than a sign of reliability: the benchmark uses a fixed random seed, so the same file gives the same answers. Each quality score here is a single sample.

## Qwen4 35B-A3B vs Muse Glimmer 1.5 30B

![Infographic comparing the two models](results/qwen4-vs-muse-glimmer/infographic.png)

- **Qwen4 35B-A3B stays the faster choice.** It writes about 1.9 times as fast, starts answering a 10,000-token prompt in 3.4 s instead of 7.8 s, and uses about half the GPU electricity per token.
- **Quality is level on these 46 tasks.** Both passed 43 of 46 tasks with extra-high thinking and failed the same 3 coding tasks, all by running out of tokens. With low thinking, Muse Glimmer passed 42 and Qwen4 41, a gap within the margin of error.
- **Low thinking is the better setting for Muse Glimmer.** With extra-high thinking it wrote about 3 times as much reasoning as Qwen4 and took 23.2 s per task against 9.6 s, for the same score.
- **Muse Glimmer is far lighter on system RAM.** Loading it took about 1.8 GiB of free RAM, against about 17.3 GiB for Qwen4, which left almost none. It also loads in 9 s instead of 22 s.
- **Muse Glimmer cannot turn thinking off.** It accepts low, medium, high and extra high only, and defaults to extra high. This comparison therefore leaves thinking off out. Qwen4's thinking-off result is in the [previous comparison](#qwen38-27b-vs-qwen4-35b-a3b).

### Speed, memory and energy
| | Qwen4 35B-A3B | Muse Glimmer 1.5 30B |
|---|---:|---:|
| Code, tokens/s (range) | 184 (144–206) | 87 (85–91) |
| Explanation, tokens/s (range) | 135 (132–136) | 75 (72–80) |
| Story, tokens/s (range) | 95 (88–101) | 56 (54–57) |
| First token, ~861-token prompt | 0.5 s | 0.9 s |
| First token, ~1,680-token prompt | 0.7 s | 1.5 s |
| First token, ~3,350-token prompt | 1.2 s | 2.8 s |
| First token, ~6,650-token prompt | 2.3 s | 5.2 s |
| First token, ~9,959-token prompt | 3.4 s | 7.8 s |
| Two requests at once, combined tokens/s | 141 | 61 |
| Two requests at once, longest wait to start | 0.4 s | 8.1 s |
| Load time | 21.9 s | 9.3 s |
| Peak VRAM in use | 20.2 GiB | 19.2 GiB |
| Code, GPU electricity per 1M tokens | $0.025 | $0.058 |
| Explanation, GPU electricity per 1M tokens | $0.036 | $0.066 |
| Story, GPU electricity per 1M tokens | $0.050 | $0.091 |

### Quality
| | Qwen4 35B-A3B | Muse Glimmer 1.5 30B |
|---|---:|---:|
| **Thinking low: passed** | 41/46 (89%) | 42/46 (91%) |
| Cut off at token limit | 1 | 0 |
| Average time per task | 5.3 s | 4.9 s |
| GPU energy per passed task | 0.16 Wh | 0.14 Wh |
| **Thinking extra high: passed** | 43/46 (93%) | 43/46 (93%) |
| Cut off at token limit | 3 | 3 |
| Average time per task | 9.6 s | 23.2 s |
| GPU energy per passed task | 0.27 Wh | 0.70 Wh |

### Passed by category
| | Qwen4 35B-A3B, low | Muse Glimmer 1.5 30B, low | Qwen4 35B-A3B, extra high | Muse Glimmer 1.5 30B, extra high |
|---|---:|---:|---:|---:|
| Reasoning | 11/12 | 11/12 | 12/12 | 12/12 |
| Coding | 6/8 | 6/8 | 5/8 | 5/8 |
| Instructions | 6/8 | 7/8 | 8/8 | 8/8 |
| Extraction | 6/6 | 6/6 | 6/6 | 6/6 |
| Document QA | 8/8 | 8/8 | 8/8 | 8/8 |
| Tool calling | 4/4 | 4/4 | 4/4 | 4/4 |

Gap in pass rate (Muse Glimmer minus Qwen4), with a 95% interval from resampling tasks:

- Thinking low: +2 points (-4 to +11)
- Thinking extra high: +0 points (+0 to +0)

### Setup

| | Qwen4 35B-A3B | Muse Glimmer 1.5 30B |
|---|---|---|
| Type | Mixture of experts | Dense, with a vision encoder |
| Quantization | UD-IQ4_XS (Unsloth) | INT4 Q4_K |
| File size | 32.0 GB, of which 11.5 GB is an n-gram embedding table | 15.7 GB, plus a 1.9 GB draft model and a 1.7 GB vision projector |
| Context | 16,384 | 16,384 |
| Parallel slots | 2 | 1 |
| KV cache (keys / values) | q8_0 / q4_0 | q8_0 / q8_0 |
| Load mode | mmap | none |
| Speculative decoding | `draft-mtp`, up to 5 draft tokens | `draft-dflash2` with its draft model |
| Sampling | Settings stored in the file (temperature 1.0, top-k 20, top-p 0.95) | Model card settings in `models.ini` (temperature 1.0, top-k 64, top-p 0.95) |
| Thinking for the load and speed tests | Off | Low, its lowest setting |

Both used `n-gpu-layers = 99` and flash attention. The vision projector was loaded but not used, since every test is text only. Same hardware as below, llama.cpp build 13494.

### Notes

- The method is the same as in the comparison below, with three differences. Quality uses low and extra-high thinking only, with one attempt per task and 8,000 tokens. Both models were tested in one run, and the GPU was at or below 56 °C before each model started. Muse Glimmer's speed tests ran with low thinking. The first token counts whether it is thinking or answer text, so its first-token times still measure how fast it reads the prompt.
- Every request ran with only the tested model loaded, and re-grading changed no results.
- Qwen4's results matched the earlier run: the same scores at low and extra high, and writing speeds within a few percent.
- With one slot, Muse Glimmer's second request waited 8.1 s in the two-requests test, which explains most of its lower combined speed.

### Compared with published benchmarks

Published results favour Muse Glimmer on hard tasks, especially long, multi-step coding and agent work, while Qwen4 scores higher on closed-book knowledge. This test cannot confirm or rule that out. Its tasks are short, both models passed 43 of 46, and they failed the same 3, so the test has little room to separate them. It also caps answers at 8,000 tokens, where published benchmarks allow far longer reasoning, and its tool tasks are single calls rather than multi-step agent work. It tests 4-bit files on llama.cpp. Read these results as a guide for short tasks such as questions, extraction and document Q&A, where the two scored the same and Qwen4 was about twice as fast. For long coding or agent work, the published benchmarks are the better guide.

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

Some models have no thinking-off setting. For those, add `"lowest_thinking": "low"` (or their lowest level) to the model's entry in `config.json`, and remove `off` from `repeats` and `max_tokens`. The load and speed tests then use that level, and the run stops early if `off` is still listed. Check the model's chat template: a model may ignore `enable_thinking: false` and think anyway.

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
