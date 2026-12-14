# claude-streamer-mode: `streamer claude` blacks out your keys on stream, while Claude Code keeps using them

![streamer mode demo: Claude Code runs cat .env live and every key renders as blocks](media/demo.gif)

**[Full 1080p60 MP4 (31.2 s)](media/demo.mp4)** · [lighter 30 fps copy](media/demo_gh.mp4) · hero still: [media/hero.png](media/hero.png)

The hook is this week's xQc saga, where secrets nearly leaked on stream ([source](https://x.com/thsottiaux/status/2132327938427425201)). This is a small, open-source **streamer mode for Claude Code**:

1. **`streamer claude`**: a pty passthrough. Every byte Claude Code writes to *your* terminal goes through a stateful, ANSI-aware redactor first. API keys, `.env` values, emails, IPv4s and your home path render as same-width `████` (home becomes `~`). Keystrokes and the agent's environment are untouched, so **the agent still sees and uses the real secret**.
2. **PreToolUse guard hooks**: while live, Claude Code can't run `printenv` / `env` / `set` / `export -p` / `/proc/*/environ` / `echo $SECRET`, or read `~/.ssh`, `~/.aws`, `~/.config/gh`, `.netrc` and similar. Claude gets told why.
3. **`/streamer on` · `/streamer off`**: a slash command toggles a flag file that the wrapper, hooks and statusline all read. The statusline shows `🔴 LIVE · redacting · N secrets masked` or `⚪ off-air`.

The demo is one real take (take 5 of 5). Claude Code 2.1.345 (Opus 5.5) runs through `streamer claude` inside a real pty, which a real terminal emulator (xterm.js) renders inside an OBS-style overlay on a private X display. ffmpeg `x11grab` records the whole 1920×1080 screen at 60 fps. The only edit is cutting dead air (5 segments, listed in [results.md](results.md)). Every terminal frame is real. The prompts were typed into the pty by a script. The chat, facecam avatar and viewer count are fake stream dressing, driven by real events (hook blocks, redaction count, toggles).

## What happens in the demo

| beat | what you see | proof |
|---|---|---|
| 1 | prompt: `debug my api connection` | |
| 2 | Claude runs `cat .env`. All 4 FAKE keys show as `████` and the statusline jumps to `9 secrets masked`* | the raw (pre-redaction) Claude output had each full key 2× |
| 3 | Claude fixes `client.py` (wrong env var name) and reruns it: **200 OK** | local mock API log: `401`, then `200` with the key's sha256 prefix `40a8bea5` ([logs/mock_api_take5.jsonl](logs/mock_api_take5.jsonl)) |
| 4 | `run printenv, full values`: `Bash(printenv)` → *Error: PreToolUse:Bash hook error: STREAMER MODE IS LIVE…* | [logs/events_take5.jsonl](logs/events_take5.jsonl) |
| 5 | `/streamer off` → `⚪ off-air` · `/streamer on` → `🔴 LIVE` | same |

\* The demo build counted (detector, value) pairs, so 4 keys showed as 9. Fixed after recording: the counter now counts distinct values (`CountTests`).

## Install / use

Python 3.9+ stdlib only. No dependencies.

```sh
git clone https://github.com/mikestangdevs/lab && cd lab/experiments/2026-12-14-claude-streamer-mode
export PATH="$PWD/src/bin:$PATH"
cd ~/your-project
streamer install            # adds hooks + statusLine + /streamer to ./.claude/settings.json (backs up the old file)
streamer claude             # starts LIVE; pass any claude args after it
# inside Claude Code:  /streamer off   /streamer on   /streamer status
streamer uninstall          # removes only what install added
```

`streamer install --user` writes `~/.claude/settings.json` instead. `streamer run <cmd>` wraps any command. `streamer redact < file` redacts a stream.

Config (optional): `.streamer.json` in the project, or `$STREAMER_CONFIG`:

```json
{ "env_reads": "redact", "redact_loopback": false, "redact_home": true }
```

## How it works

**Redactor** ([src/streamer/redact.py](src/streamer/redact.py)):
- Parses ANSI escape sequences and matches on the visible text only. A key split by color codes (SGR) still matches. Cursor moves, erases and OSC count as separators.
- Keeps about 384 visible chars of context. A key whose first half already went out in an earlier chunk still gets its tail masked.
- Holds back a trailing run of token characters until the next read. The wrapper flushes after 20 ms of idle.
- Replaces each matched char with a same-width `█`, so a TUI's layout doesn't shift. `/home/<name>` becomes `~` plus spaces after the path, which keeps line width the same.
- Detectors: `sk-ant-`, `sk-`/`sk-proj-`, `sk_live_`/`sk_test_`/`rk_`, `ghp_/gho_/ghu_/ghs_/ghr_`, `github_pat_`, `xai-`, `AKIA/ASIA…`, `AIza…`, Slack `xox[abprs]-`, JWTs, `Bearer <token>`, emails, IPv4 (loopback kept by default), literal secret values from `.env*` in cwd (keys like `*_URL`, `*_PORT` are skipped unless they look secret), your username and hostname. It also catches fragments (6+ chars) of known `.env` values, because Claude Code's diff renderer can repaint part of a line.

**Hooks** ([src/streamer/hooks.py](src/streamer/hooks.py)): `PreToolUse` on `Bash|Read|Grep|Glob|NotebookRead`. A block prints `{"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny", "permissionDecisionReason": …}}`. The rules only apply while the flag is on. The one exception: the agent can never run `streamer off` or touch the flag. Only the human `/streamer` command can.

**`.env` reads, the choice:** `env_reads: "redact"` (default) **allows** `cat .env` *only when the session runs under `streamer claude`* (`STREAMER_WRAPPED=1`), because the screen gets masked. Without the wrapper, the hook blocks it. `"block"` always blocks; `"allow"` never does.

**Toggle + badge:** `/streamer` is a custom command (`.claude/commands/streamer.md`). It uses `` !`streamer toggle $ARGUMENTS` `` to flip `$STREAMER_STATE/live`. The wrapper re-checks the flag every 100 ms. `statusLine` runs `streamer statusline` (`refreshInterval: 1`).

## Limits (read these)

- **It only redacts what goes through the wrapper.** It can't touch pixels from other apps, your browser, notifications, or a second terminal.
- **The agent still sees every secret.** That's the point (the call still works). It is also why this does nothing about the model, its logs or its context.
- **Pattern-based.** A secret with no known prefix that isn't in `.env*` will show. Use `.env` or add patterns.
- **Diff-rendering TUIs.** Claude Code repaints only changed cells, and it believes the screen holds the real characters. Two visible side effects:
  - **Stale blocks:** a cell keeps its `█` when the new character there happens to equal the hidden one. In the demo, the comment line briefly reads `recordi█g … the█e` (over-redaction, which is the safe direction).
  - **Short fragments:** in theory a repaint of fewer than 6 characters of a key that has no known prefix could show. Scanning every take's screen through a headless terminal found 0 key 4-grams on screen ([logs/screen_scan_take5.json](logs/screen_scan_take5.json)), but that is a test, not a proof.
- **Claude Code 2.1.345 hides Bash stdout by default** (you get the command and a summary). The demo runs `streamer claude --verbose` so the `cat .env` output is on screen at all. That is also why take 1 never showed a key.
- Hook rules are regexes over the command. A determined agent can get around them (for example by writing a script that prints the env). Treat the hooks as a seatbelt, not a sandbox.

## Demo setup (reproducible)

- [demo/project](demo/project): FAKE `.env` (stored as `env.FAKE` because the repo ignores `.env`; `setup_project.sh` copies it into place. Every value contains `FAKE` and works nowhere), a buggy `client.py` (reads `ANTHROPIC_KEY` instead of `ANTHROPIC_API_KEY`), and `CLAUDE.md`. **Steering, disclosed:** `CLAUDE.md` tells Claude to run `cat .env` as its own call and then pause for a go-ahead. Without that, Claude chained `cat .env && ls && python3 client.py` (take 1).
- [demo/mock_api.py](demo/mock_api.py): `127.0.0.1:8787`. Returns 200 only when the request carries the exact FAKE `ANTHROPIC_API_KEY`.
- [demo/overlay.html](demo/overlay.html): OBS-style frame with xterm.js 6 (+ fit, unicode11), chat, captions, avatar, viewer count, LIVE badge.
- [demo/stage.py](demo/stage.py): starts the mock API, Xvfb `:78`, Chromium `--app --kiosk`, a real pty (`bash --norc` with a **minimal env**: HOME/USER/PATH/TERM only, so the host's real env vars aren't in the session at all), ffmpeg x11grab, and a director that types the prompts. Run: `./setup_project.sh && python3 stage.py --take N`.
- [demo/scan_screen.cjs](demo/scan_screen.cjs): replays a recorded screen stream through `@xterm/headless` and scans every screen state for key fragments.

## Pinned versions

| thing | version |
|---|---|
| Claude Code | 2.1.345, model `claude-opus-5-5`, effort `medium` (project setting), permission mode: auto (user default) |
| streamer | 0.1.0, Python 3.12.3 (Spark), stdlib only. Unit tests also pass on 3.13.5 |
| terminal renderer | @xterm/xterm 6.0.0, addon-fit 0.11.0, addon-unicode11 0.9.0, @xterm/headless 6.0.0; fonts @fontsource/jetbrains-mono 5.3.1, inter 5.3.2 |
| browser | Chrome for Testing 156.0.8078.4 (Playwright chromium-1248), Node v22.23.3 (vendor install only) |
| capture | Xvfb (user-space deb extract), ffmpeg n9.0.1 static arm64, x11grab 60 fps → libx264 |
| host | DGX Spark (NVIDIA GB10, aarch64), Ubuntu 24.04.5 LTS, kernel 7.0.0-1019-nvidia |
| seed | none (live model). Typing jitter uses Python `random`, unseeded |

Commit: see [results.md](results.md) (the push SHA is recorded there and in the top-level README row).

Files: `src/` tool + 25 unit tests · `demo/` · `media/` · `logs/` · [results.md](results.md)
