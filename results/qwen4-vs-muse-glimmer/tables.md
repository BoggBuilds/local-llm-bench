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

Gap in pass rate (Muse Glimmer 1.5 30B minus Qwen4 35B-A3B), with a 95% interval from resampling tasks:

- Thinking low: +2 points (-4 to +11)
- Thinking extra high: +0 points (+0 to +0)
