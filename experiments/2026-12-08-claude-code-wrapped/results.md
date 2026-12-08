# results: claude code wrapped on the spark's logs (2026-12-08)

data: all 4,635 claude code jsonl files under `~/.claude/projects` on one machine (the dgx spark), scanned read-only on 2026-12-08 ~13:38 CT, timezone America/Chicago. no logs were found anywhere else in that home dir.

| stat | all time (aug 22 – dec 8, 2026) | last 7 days (dec 1 13:38 – dec 8 13:33 CT) |
|---|---|---|
| active hours (union) | 620.8 | 70.1 |
| sessions | 435 | 37 |
| tokens total | 63,125,206,329 | 3,851,316,100 |
| · input | 537,944 | 32,494 |
| · output | 134,383,001 | 10,939,617 |
| · cache write | 3,030,151,306 | 100,874,943 |
| · cache read | 59,960,134,078 | 3,739,469,046 |
| assistant messages | 261,068 | 15,046 |
| tool calls | 276,344 | 15,627 |
| top tools | Bash 228,804 · Read 14,951 · WebFetch 5,236 · WebSearch 4,899 · Write 3,909 | Bash 12,309 · Read 465 · WebSearch 398 · Write 370 · WebFetch 344 |
| top projects (hours, names redacted) | 550.9 · 129.3 · 33.9 · 2.3 · 0.4 | 70.1 · 0.9 · 0.2 · 0.1 · 0.1 |
| longest session | 10.0 h (2026-11-23) | 5.1 h (2026-12-04) |
| longest streak | 50 days | 8 days |
| active days | 66 | 8 |
| busiest weekday | Friday | Friday |
| peak hour | 11am | 2pm |
| busiest day | 2026-10-24, 20.2 h | 2026-12-04, 13.9 h |
| typed prompts | 4,179 | 509 |
| meme stat | 195 (no 160 · wrong 19 · stop 11 · nope 3 · wtf 2) | 25 (no 18 · wrong 4 · stop 2 · nope 1) |
| models (assistant msgs) | opus 5.5 244,276 · opus 5 13,176 · haiku 5.5 2,261 · fable 5.2 1,058 · sonnet 5.5 1 | opus 5.5 14,891 · haiku 5.5 148 · sonnet 5.5 1 |

## caveats

- this is one machine's logs, a mix of a human typing at it and long agent-driven work (task notifications, loops, subagents). Bash dominates because of that. it is not a full personal card: claude code on other machines writes its own `~/.claude`.
- hours counts time when claude code was active (events ≤ 30 min apart), not keyboard time. a busiest day of 20.2 h means sessions were running almost all day.
- the 7-day window is a rolling 168 h, so it touches 8 calendar dates (hence the 8-day streak).
- the meme stat ignores prompts longer than 280 chars. without that cap the count was 3,799, almost all from `no` inside pasted logs and specs.
- project names are redacted on the published cards and stats because they're private folder names. the cli shows them by default.
- the first version summed per-session time, giving 1,129.3 h with a 45.1 h "day" from parallel sessions. it was replaced by the union definition above before any card was published.
