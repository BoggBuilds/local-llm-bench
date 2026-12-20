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

Gap in pass rate (Muse without dflash minus Muse with dflash), with a 95% interval from resampling tasks:

- Thinking low: +0 points (-7 to +7)
