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

Gap in pass rate (Qwen4 35B-A3B minus Qwen3.8 27B), with a 95% interval from resampling tasks:

- Thinking off: +7 points (-3 to +17)
- Thinking low: -4 points (-13 to +4)
- Thinking extra high: +9 points (+2 to +17)
