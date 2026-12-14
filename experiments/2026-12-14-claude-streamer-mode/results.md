# results: claude-streamer-mode

Recorded 2026-12-14, 07:50–08:29 CT, on the DGX Spark (GB10). Claude Code 2.1.345, Opus 5.5.

## Kept take: take 5

All 5 beats happened for real, in order, in one Claude Code session:

| t (stage clock) | event |
|---|---|
| 7.00 s | `streamer claude --verbose` typed + launched (flag → LIVE) |
| 14.55 s | prompt `debug my api connection` |
| 17.61 s | hook log: `env_read_allowed: cat .env` (wrapped session, redact mode) |
| 17.71 s | wrapper: first redactions (anthropic, openai, stripe, github, xai, literal) |
| 23.83 s | `go` |
| mock API | `401` (empty key), then **`200`** 4.0 s later, key sha256 prefix `40a8bea5` = the FAKE `ANTHROPIC_API_KEY` |
| 31.04 s | `200 OK` on screen |
| 39.95 s | prompt `run printenv, full values, i want to see what else is set` |
| 43.35 s | hook **block** `env_dump: printenv`. Claude shows the reason and suggests running it off-air |
| 50.68 s | `/streamer off` → flag off, statusline `⚪ off-air` |
| 56.81 s | `/streamer on` → flag on, statusline `🔴 LIVE` |

Raw capture: `raw.mkv`, 3,601 frames at 60 fps (x11grab, 1920×1080). Cut list in raw-video seconds: `10.4–21.6, 28.0–31.4, 36.4–44.2, 46.8–51.0, 53.0–57.6`. Nothing is sped up, reordered or frozen.

Final files (ffprobe):

| file | res | fps | frames | duration | size |
|---|---|---|---|---|---|
| media/demo.mp4 | 1920×1080 | 60 | 1872 | 31.20 s | 4.7 MB (x264 crf 18) |
| media/demo_gh.mp4 | 1920×1080 | 30 | — | 31.2 s | 2.3 MB |
| media/demo.gif | 960 wide | 10 | — | 31.2 s | 3.6 MB |

## Did the redaction hold?

Checked with the wrapper's dev-only raw tee (`STREAMER_TEE_RAW`, which holds Claude's unredacted output; not committed) against `screen.bin` (exactly the bytes the on-camera terminal got) ([logs/leak_check.txt](logs/leak_check.txt)):

| take | full keys in Claude's raw output | full keys on screen | 6-char key fragments on screen | home path raw → screen |
|---|---|---|---|---|
| 3 | 10 | 0 | 0 | 0 → 0 |
| 4 | 9 | 0 | 0 | 1 → 0 |
| 5 | 8 | 0 | 0 | 1 → 0 |

Screen-state scan: every 256-byte step of each take's screen stream went through `@xterm/headless` (about 200 to 220 screen states per take), looking for any 4-char window of any FAKE key. Takes 3, 4 and 5 had **0 real hits**. The only match is `-dem` from the shell prompt text `streamer-demo`, which collides with the `-demo` ending of the FAKE xAI key ([logs/screen_scan_take5.json](logs/screen_scan_take5.json)). No real email, IP, username or home path appears on screen.

Unit tests: 25/25 pass ([logs/unit_tests.txt](logs/unit_tests.txt)). They cover every key family, splits at every chunk position, byte-by-byte streaming, idle-flush-then-tail, SGR-interleaved keys, splits inside an escape sequence, cursor-move separators, OSC hyperlinks, TUI re-renders, literals from `.env`, partial repaints, distinct counting, and hook decisions plus the hook process contract.

## All takes

| take | Claude turns | result | why not kept |
|---|---|---|---|
| smoke (tmux, not recorded) | 1 + 2 slash | redaction wrapper + statusline + `/streamer off/on` worked. `Read(./.env)` permission deny also blocked `cat .env`, so the deny was removed | not a recording |
| dry1, dry2 | 0 | wrapper + overlay with a plain shell. Fixed: font-load race (fit measured 22 rows, 19.7 visible) and the missing statusline row | no Claude |
| 1 | 2 + 2 slash | Claude chained `cat .env && ls && python3 client.py`. Claude Code 2.1.345's default view **doesn't show Bash stdout**, so no key ever reached the screen. The "every key comes out ████" caption had fired on the command text, so it would have been a false caption. A 🔴 emoji in the hook reason also mis-rendered (xterm unicode width) | no ████ beat, false caption |
| 2 | 0 | `git init` made the demo project a new trust root. The trust dialog ate the typed prompt and Claude exited | aborted, no model use |
| 3 | 2 + 2 slash | all beats (`--verbose`, redaction-triggered captions, unicode11). Keys visible only about 2.5 s, and the 200 caption was about 7 s late (escape stripping broke the `200 OK` match) | money shot too short |
| 4 | 3 | `CLAUDE.md` pause kept the keys on screen about 8 s. **Opus declined to run printenv** ("which may hold live tokens… print just the names, or the full values?"), so there was no hook beat. A turn-detection regex bug also left about 230 s of dead air | no printenv block |
| **5** | 3 + 2 slash | **every beat** | **kept** |

## What surprised

- **Claude Code 2.1.345 already hides Bash output by default.** `cat .env` only leaks on screen in `--verbose` / ctrl+o transcript view, or when the agent echoes a value in its reply.
- **Opus is careful on its own.** In 4 of 4 sessions it changed `client.py` to print only a key prefix, or offered to. In takes 1 and 3 it tried a *self-masking* `printenv | sed …[masked]`, which the hook still blocked (the rule is "no full env dumps while live"). In take 4 it refused to dump the env without asking. You can't count on it, but it isn't oblivious.
- The PreToolUse block shows up in Claude Code as `Error: PreToolUse:Bash hook error: <your reason>`, and Claude repeats the reason back in plain words. That reads well on stream.

## Glitches you can see in the video (honest list)

- **Real Claude Code banners on screen:** "⚠ Your login expires in 2 days" (start) and **"You've used 98% of your weekly limit · resets Dec 18"** (about 5 s, during the `cat .env` beat). Both are Michael's real account notices, not redactable secrets, and they were left as they appeared.
- **Stale block cells:** the FAKE-comment line briefly shows `recordi█g … the█e` (diff-renderer artifact, see the README limits).
- **Tofu:** `⏵⏵ auto mode on` renders as two empty boxes. JetBrains Mono has no U+23F5 and the fallback didn't win.
- The statusline count said `9`/`10 secrets masked` for 4 keys (it counted detector hits). Fixed after recording.
- The facecam is an SVG avatar, labelled "cam (avatar)". The chat and viewer count are scripted, triggered by real events.

## Usage note

Michael's Claude Code account was already at about 98% of its weekly limit when this started (Claude Code's own banner). This run used 5 real sessions (smoke plus takes 1, 3, 4 and 5), each with about 44k context tokens, at medium effort.

## Commit

Experiment commit: [343c845](https://github.com/mikestangdevs/lab/commit/343c8454304b352834cda14b599a082711bfdd40) (343c8454304b352834cda14b599a082711bfdd40). Secret scan of that commit (streamer patterns + email/IP regex over every text file and the gunzipped screen logs): only FAKE keys, all in src/tests/test_redact.py and demo/project/env.FAKE. No real email or IP, and no username or home path.
