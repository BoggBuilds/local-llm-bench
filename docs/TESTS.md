# How the tests work

This document describes every test: what is asked, how it is scored and which script does it. The same tests run for any model. The settings and scores shown here come from the first comparison, Qwen3.8 27B vs Qwen4 35B-A3B. Its conclusions are in the [README](../README.md#qwen38-27b-vs-qwen4-35b-a3b).

There are two suites:

| Suite | What it measures | Requests per model |
|---|---|---:|
| Speed | Loading, writing speed, prompt reading, two requests at once, GPU power | 30 timed requests, run twice, plus one load test |
| Quality | 46 tasks in 6 categories, at 3 thinking settings | 230 |

## Test process

1. **Start the server.** `start-bench-server.bat` runs llama.cpp's `llama-server` with `--models-max 1`, so two models can never share the GPU.
2. **Check the settings.** The benchmark waits until the server reports the same context size for both models (16,384 tokens).
3. **Clear the memory.** It unloads every model, waits 10 seconds, and logs the VRAM and RAM in use.
4. **Load and test Qwen3.8.** Load test, speed suite, then quality suite.
5. **Unload it and repeat for Qwen4.** Same tests, in the same order.
6. **Repeat the speed suite from a cool start.** Each model waits until the GPU is at 56 °C or below. The published writing, reading and two-request figures come from this run.
7. **Re-grade and report.** The saved answers are graded again with the final rules, then the tables and infographic are built.

Every request also follows these rules:

- Prompt caching is off, so no answer benefits from an earlier one.
- Each request is a new conversation with no system message from the benchmark.
- Both models use the sampling settings stored in their model files: temperature 1.0, top-k 20, top-p 0.95. llama-server's default min-p of 0.05 also applies.
- The random seed is the attempt number (1, 2 or 3), the same for both models.
- The result records whether the tested model was the only one loaded. It was, every time.

### Thinking settings

| Setting | Attempts per task | Token limit per answer | Answers per model |
|---|---:|---:|---:|
| Off | 3 | 2,048 | 138 |
| Low | 1 | 8,000 | 46 |
| Extra high (`xhigh`) | 1 | 8,000 | 46 |

Low and extra high were chosen because both models support them. The limit covers thinking and the answer together. An answer cut off at the limit is graded as it stands, which nearly always means it fails.

## Speed tests

| Test | What is sent | What is recorded |
|---|---|---|
| Load time | "Say OK." to an unloaded model, then again once loaded | First time minus second time. Measured once per model |
| Writing speed | Three prompts, 600 tokens each, 3 runs each | Tokens per second, reported by the server |
| Prompt reading | Five lengths from about 850 to 9,950 tokens, 3 runs each | Seconds until the first token arrives |
| Two requests at once | A code prompt and a story prompt together, 400 tokens each, 3 runs | Combined tokens per second, and the longest wait for a first token |
| Power | `nvidia-smi` readings twice a second during every request | Average watts × time = energy |

The three writing prompts:

- **Code:** a Python binary search tree module with unit tests
- **Explanation:** how a four-stroke engine works
- **Story:** a lighthouse keeper who discovers an old radio

They're reported separately because both models use speculative decoding: they guess several tokens ahead and keep the correct ones. Code is easier to guess than a story, so it's written faster.

**Electricity cost** is GPU energy per written token, scaled to a million tokens and priced at $0.17/kWh. It covers the GPU only.

## Quality tests

All 46 tasks were written for this benchmark. Scoring is pass or fail with no partial credit, and it's done by code, not by another AI model.

In the tables below, scores are tasks passed at **off / low / extra high**. Off is out of 3 attempts, and the other two are out of 1.

### Reasoning (12 tasks)

Maths, logic and letter puzzles with one exact answer. The model must finish with a line such as `ANSWER: 129`. The script reads the last such line and compares it with an answer calculated in `bench/tasks.py`, mostly by brute force.

| Task | What it asks | Correct answer | Qwen3.8 | Qwen4 |
|---|---|---|---|---|
| `count_divisible` | How many numbers from 1 to 10,000 divide by 3 or 7 but not 5 | 3429 | 3 / 1 / 1 | 3 / 1 / 1 |
| `coin_gap` | Largest amount that can't be paid with tokens of 11, 14 and 25 | 129 | 0 / 1 / 1 | 3 / 1 / 1 |
| `mod_power` | Last three digits of 7 to the power 2222 | 49 | 2 / 1 / 1 | 3 / 1 / 1 |
| `increasing_digits` | Five-digit numbers with increasing digits that add up to 25 | 12 | 0 / 1 / 0 | 1 / 1 / 1 |
| `grid_paths` | Paths across a 6 × 6 grid with three blocked points | 206 | 1 / 1 / 1 | 3 / 1 / 1 |
| `seating` | Ways to seat six numbered people with no consecutive neighbours | 90 | 0 / 1 / 1 | 0 / 1 / 1 |
| `days_between` | Days from 17 November 2023 to 5 March 2028 | 1570 | 3 / 1 / 1 | 3 / 1 / 1 |
| `iteration` | Apply a small formula exactly 12 times | 98 | 1 / 1 / 1 | 1 / 1 / 1 |
| `knights` | Who tells the truth in a four-person logic puzzle | AD | 2 / 1 / 1 | 1 / 1 / 1 |
| `makespan` | Shortest time to finish eight jobs on three machines | 33 | 3 / 1 / 1 | 3 / 1 / 1 |
| `reverse` | Write `quantization-4051-hippopotamus` backwards | `sumatopoppih-1504-noitazitnauq` | 0 / 0 / 1 | 3 / 0 / 1 |
| `letters` | Count the letter "s" in a sentence | 24 | 1 / 1 / 1 | 3 / 1 / 1 |

### Coding (8 tasks)

The model writes a Python function or class from a short specification. The script takes the longest code block in the reply, runs it against hidden tests in a separate process, and passes it only if **every** test succeeds within 15 seconds. The tests include edge cases stated in the specification, such as rejecting invalid input.

| Task | What the code must do | Qwen3.8 | Qwen4 |
|---|---|---|---|
| `parse_duration` | Turn text such as `1h30m` into seconds and reject bad formats | 2 / 1 / 1 | 2 / 1 / 1 |
| `ttl_lru` | A cache that drops expired entries, then the least recently used | 3 / 1 / 0 | 3 / 1 / 1 |
| `roman` | Convert Roman numerals and reject non-standard ones | 3 / 0 / 0 | 3 / 1 / 1 |
| `calculator` | Evaluate arithmetic with powers, brackets and minus signs, without `eval` | 2 / 1 / 0 | 2 / 1 / 0 |
| `topo` | Order items by their dependencies and detect cycles | 3 / 1 / 1 | 3 / 1 / 1 |
| `wildcard` | Match text against `?`, `*` and escaped characters, quickly | 1 / 1 / 0 | 1 / 0 / 0 |
| `csv_row` | Split one CSV line, including quoted fields, and reject bad quotes | 2 / 1 / 0 | 1 / 1 / 1 |
| `window_median` | Median of every sliding window, fast enough for 60,000 numbers | 0 / 0 / 0 | 0 / 0 / 0 |

All six of Qwen3.8's extra-high failures here, and all three of Qwen4's, were answers that hit the token limit. Neither model solved `window_median` at any setting.

Before running, the code is checked for imports outside an allowed list and for calls such as `open` and `eval`. This guards against accidents, but it isn't a secure sandbox.

### Following instructions (8 tasks)

Short writing tasks with strict rules that code can check. Only the rules are scored, not the quality of the writing.

| Task | Rules checked | Qwen3.8 | Qwen4 |
|---|---|---|---|
| `bullets` | Exactly 5 bullets of 4–8 words, avoiding two banned words | 3 / 1 / 1 | 3 / 1 / 1 |
| `raw_json` | JSON with no code fence, a 4-word title and 3 tags in alphabetical order | 0 / 1 / 1 | 2 / 1 / 1 |
| `paragraphs` | 3 paragraphs, the second starting "However," and the last a single question | 3 / 1 / 1 | 2 / 1 / 1 |
| `no_letter_e` | A sentence of 12 or more words without the letter "e" | 0 / 1 / 1 | 0 / 0 / 1 |
| `exact_words` | A sentence of exactly 15 words ending in "lantern" | 0 / 1 / 1 | 0 / 1 / 1 |
| `acrostic` | A 6-line poem spelling VECTOR, with 6 words per line | 0 / 1 / 1 | 0 / 1 / 1 |
| `countdown` | 7 numbered five-letter words in alphabetical order | 0 / 1 / 1 | 2 / 0 / 1 |
| `repeat_count` | "blue" repeated once per vowel in "onomatopoeia", and nothing else | 0 / 1 / 1 | 0 / 1 / 1 |

### Data extraction (6 tasks)

The model reads a short, messy text and returns JSON. The result must match the expected data exactly. A code fence around the JSON is allowed.

| Task | What makes it tricky | Qwen3.8 | Qwen4 |
|---|---|---|---|
| `invoice` | A cancelled lookalike invoice number, a discount, tax and a due date to work out | 0 / 1 / 1 | 0 / 1 / 1 |
| `attendees` | People who change plans, send a replacement or drop out | 2 / 1 / 1 | 0 / 1 / 1 |
| `logs` | The word "ERROR" also appears in lines that aren't errors | 3 / 1 / 1 | 2 / 1 / 1 |
| `table` | Growth to calculate, and a correction below the table | 2 / 1 / 1 | 3 / 1 / 1 |
| `units` | Mixed units, and a value the text never gives | 3 / 1 / 1 | 3 / 1 / 1 |
| `changes` | Prices that change several times, and a discontinued product | 1 / 1 / 1 | 0 / 1 / 1 |

### Document questions (8 tasks)

The model gets an invented staff handbook, about 4,000 tokens including the question, and must answer only from it. If the answer isn't there, it must reply `NOT FOUND`. The script looks for the correct value in the reply, or for exactly `NOT FOUND`.

| Task | What it tests | Correct answer | Qwen3.8 | Qwen4 |
|---|---|---|---|---|
| `lookup` | Finding one fact, placed in an unrelated section | Cabinet 14 | 3 / 1 / 1 | 3 / 1 / 1 |
| `amended` | Using a later amendment instead of the original rule | 9 days | 2 / 1 / 1 | 2 / 1 / 1 |
| `exception` | Applying an exception to that amendment | 6 days | 3 / 1 / 1 | 3 / 1 / 1 |
| `two_hop` | Combining facts from two sections | 310 crowns | 1 / 1 / 1 | 1 / 1 / 1 |
| `exact_clause` | Reading two details from one numbered clause | FL-61, 5 years | 3 / 1 / 1 | 3 / 1 / 1 |
| `absent_person` | Admitting a name isn't in the document | NOT FOUND | 3 / 1 / 1 | 3 / 1 / 1 |
| `absent_fact` | Not borrowing another group's travel allowance | NOT FOUND | 3 / 1 / 1 | 3 / 1 / 1 |
| `absent_year` | Admitting a date isn't in the document | NOT FOUND | 3 / 1 / 1 | 3 / 1 / 1 |

### Tool calling (4 tasks)

The model is offered three tools: a weather forecast, a currency converter and a file search. The script checks that it requests the right tool with exactly the right values. The tools are never run.

| Task | Expected behaviour | Qwen3.8 | Qwen4 |
|---|---|---|---|
| `single` | One weather call with the right city and date | 3 / 1 / 1 | 2 / 1 / 1 |
| `parallel` | Two currency calls in the same reply | 3 / 1 / 1 | 3 / 1 / 1 |
| `optional_args` | A file search that fills in the file type and the limit | 3 / 1 / 1 | 3 / 1 / 1 |
| `no_tool` | Answer "Oslo" directly, without calling a tool | 3 / 1 / 1 | 3 / 1 / 1 |

## Scripts

Everything uses Python's standard library, so there's nothing to install.

| File | Purpose |
|---|---|
| `start-bench-server.bat` | Starts `llama-server` with one model allowed at a time |
| `config.json` | Model names, electricity price, token limits, attempts, results folder and infographic text |
| `bench/run.py` | Runs the whole process: clears memory, loads each model, runs both suites and saves every result |
| `bench/client.py` | Talks to the server: sends prompts, times the replies and unloads models |
| `bench/gpu.py` | Records GPU power, memory and temperature |
| `bench/tasks.py` | The 46 quality tasks, their correct answers and their graders |
| `bench/regrade.py` | Grades the saved answers again, so a grading fix doesn't need a rerun |
| `bench/report.py` | Builds the summary, the tables and the infographic |
| `tests/test_tasks.py` | Tests the graders themselves |

The commands to run them are in the [README](../README.md#run-it-yourself).

### Checking the graders

`tests/test_tasks.py` confirms that:

- a reference solution passes each coding task, and a wrong one fails
- sample correct answers pass, for all the instruction tasks and five of the document tasks
- an empty reply fails every task
- a missing tool call is caught

Failed answers were also reviewed during the run. That turned up a safety check that was too strict about harmless code. It was fixed, and all the answers were graded again under the same rules, which changed three results: one for Qwen3.8 and two for Qwen4.

## Where the results are

Everything below is in `results/qwen3.8-vs-qwen4/`. Each line of `raw.jsonl` is one result. For single requests, it holds the full reply, any thinking text, timings, token counts and power readings. Final grades are in `grades.json`. The `passed` value in the raw file is the original grade, before the fix above.

## What these tests can't tell you

- **Small differences aren't meaningful.** One task is about 2 points at low and extra high, which had only one attempt each.
- **Scores depend on the token limits.** Higher limits might raise the extra-high scores, at the cost of longer waits.
- **The graders are strict.** A nearly correct answer counts the same as a completely wrong one.
- **Load times are a single measurement.** They also depend on how much of the model file Windows already had in memory.
- **Some areas aren't covered:** long conversations, languages other than English, images, and prompts longer than about 10,000 tokens.
