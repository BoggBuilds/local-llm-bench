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

Gap in pass rate (Muse Glimmer, Unsloth GGUF minus Muse Glimmer, Meta GGUF), with a 95% interval from resampling tasks:

- Thinking low: +2 points (-4 to +11)
- Thinking extra high: +2 points (-4 to +11)
