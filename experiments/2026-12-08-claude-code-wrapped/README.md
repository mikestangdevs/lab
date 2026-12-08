# claude code wrapped

spotify wrapped, but for your claude code logs. one command reads your local session logs and renders a 1080×1350 card you can screenshot and post.

![all-time card](shots/spark-all.png)

## usage

```bash
./cc-wrapped                                   # all time, ~/.claude/projects -> cc-wrapped.png
./cc-wrapped --since 7d --png week.png         # last 7 days (also 365d, or a date like 2026-01-01)
./cc-wrapped --redact-projects                 # hide project names on the card (hours still shown)
./cc-wrapped --json stats.json                 # also save the raw aggregates
./cc-wrapped --from-json stats.json --png c.png  # re-render a saved stats file
```

options: `--dir` (default `~/.claude/projects`), `--tz` (IANA zone for weekday/hour; default system local).

needs: python 3.9+ (stdlib only, no installs) and google-chrome or chromium on PATH for the PNG.
tested with python 3.12.3 (stats) / 3.13.5 (render), google chrome 156.0.8078.47, claude code logs written by versions 2.1.296+.

nothing leaves your machine. the card shows only aggregates and project folder names (or redaction bars), never message text.

## how each stat is defined

- **files**: every `*.jsonl` under `--dir`, recursively. a **session** is one top-level `<project>/<session>.jsonl`; files under `subagents/` count toward tokens and tools but not sessions or hours.
- **hours**: inside each session, consecutive user/assistant events ≤ 30 min apart form an active stretch. hours = wall-clock **union** of all stretches across sessions, so parallel sessions are not double counted.
- **longest session**: the longest single unbroken stretch (no 30-min gap) in one session.
- **streak**: most consecutive calendar days with any active time.
- **tokens burned**: sum of `input_tokens + output_tokens + cache_creation_input_tokens + cache_read_input_tokens` from assistant `message.usage`, counted once per `(message.id, requestId)` (claude code writes one line per content block with the same usage). cache reads dominate this number.
- **tool calls / top tools**: `tool_use` blocks in assistant messages, deduped by block id.
- **top projects**: project dir name with the `-home-<user>-` prefix stripped, ranked by union hours.
- **when you code / peak hour / busiest weekday**: active time split at local hour boundaries.
- **meme stat**: case-insensitive whole-word matches of `no nope stop wtf wrong ugh bruh` in prompts **you typed** (user role, `promptSource: typed` when present, not meta, not tool results, not slash commands/system notices), only in prompts ≤ 280 chars, since long prompts are mostly pasted logs.
- **models**: share of deduped assistant messages per `message.model` (shown when ≥ 1%).

## files

- `cc-wrapped`: the cli
- `ccw_stats.py`: log parser → stats JSON (can run alone: `python3 ccw_stats.py --since 7d`)
- `ccw_card.py`: stats JSON → HTML → headless chrome PNG
- `shots/`, `stats/`, `results.md`: the real cards from this run (project names redacted)

credit: started from [gabriel-pineda/git-wrapped-api](https://github.com/gabriel-pineda/git-wrapped-api) (MIT, commit `ca2b9650103f8383d21229f552cbfe3cfd09720c`; its license is kept as `LICENSE-upstream-git-wrapped`).
