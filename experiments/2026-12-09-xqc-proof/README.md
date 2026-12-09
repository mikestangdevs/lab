# xqc-proof

a claude code statusline + hook that yells at you when your session $ goes vertical. built off the "$564.40 burned, 0% of weekly limit used" xqc meme.

one file. python3 stdlib only. no deps.

![xqc-proof live demo](demo.gif)

Full recording: [demo.mp4](demo.mp4) (1280×784, 30 fps, silent — real screen capture, no audio track)

`demo.mp4` is a real screen recording (1280x784, 17.5s, silent): a real terminal window (xfce4-terminal in Xvfb, captured with ffmpeg x11grab) running a real Claude Code 2.1.341 session on Opus 5.5 inside tmux. the prompt is `write a python fizzbuzz one-liner`, the threshold is `XQC_THRESHOLD_USD=0.01`, and the real cost of that one turn was **$0.16**, which trips the yell live. nothing is rendered or mocked. the only edit: x11grab sometimes catches the tmux popup mid-repaint, so `export_clip.py` records at 60fps and, for the 30fps cut, swaps a torn frame for the neighbouring clean real frame (10 swaps, 1 repeat, out of 525 frames). `record_demo.sh` is the capture script.

## install (one command)

```bash
curl -O https://raw.githubusercontent.com/mikestangdevs/lab/main/experiments/2026-12-09-xqc-proof/xqc-proof.py
python3 xqc-proof.py --install          # add --dry-run to just print the diff
```

that merges a `statusLine` and `PostToolUse` + `Stop` hooks into `~/.claude/settings.json` (backup: `settings.json.xqc-bak`). it keeps your existing statusLine unless you pass `--force`. restart claude code.

see the gag without installing anything: `python3 xqc-proof.py --demo` (needs a 62x26+ terminal).

## what it does

| mode | how | what you get |
|---|---|---|
| statusline | default, reads claude code's statusLine JSON on stdin | `xqc-proof \| $0.42 burned \| 0% weekly \| OK`, green → amber → orange as $ climbs. once tripped it adds a flashing red `XQC ALERT` banner under it (6 rows; 12 with block letters on tall terminals) that claude code draws itself. with `XQC_TTY=1` it also takes over the whole window (see below) |
| `--hook` | `PostToolUse` + `Stop` | returns `systemMessage` (the ascii yell, shown in the transcript) + `terminalSequence` (bell + window title). `--block` / `XQC_BLOCK=1` also returns `continue:false` so claude stops |
| `--install` | settings merge | see above |
| `--demo` | pure ansi | the whole 15s gag in your terminal |
| `--takeover [--cost N]` | pure ansi | fire the full-screen strobe right now |
| `--watch` | spare pane | strobes *this* terminal whenever any session trips. run it in a tmux split / second terminal |

## trip logic

it trips when session cost (`cost.total_cost_usd`) is `>= XQC_THRESHOLD_USD`, **or** when fast mode / extra-credit burn is detected and cost is `>= XQC_FAST_MIN_USD`.

extra-credit detection (honest version): claude code doesn't expose your extra-usage balance to scripts. what it does expose, and what we use:

- `fast_mode: true` in the statusLine JSON. per claude's docs, fast mode on a pro/max/team plan is billed as usage credits, not included in plan rate limits
- `usage.speed == "fast"` in the latest assistant turn of the transcript JSONL (real transcripts have `"speed":"standard"` otherwise; fast is best-effort, i couldn't flip fast mode on to see it)
- `"fastMode": true` in `~/.claude/settings.json` (only used if the payload has no `fast_mode` field)
- `rate_limits.five_hour` / `seven_day` at `>= 100%`: you're past the plan, anything after is extra usage

"fast + a subscriber (`rate_limits` present)" is badged `FAST+EXTRA CREDITS`. on a plain api key it just says `FAST`. cost is claude code's own client-side estimate, so it can differ from your bill.

## env vars

| var | default | |
|---|---|---|
| `XQC_THRESHOLD_USD` | `50` | session $ that trips the yell |
| `XQC_FAST_MIN_USD` | `5` | session $ that trips it when fast mode / extra credits are on |
| `XQC_TRIP_ON_FAST` | `1` | `0` = only the plain $ threshold trips |
| `XQC_BLOCK` | `0` | `1` = hook stops claude (`continue:false`) when tripped |
| `XQC_TTY` | `0` | `1` = also strobe the whole terminal when tripped. inside tmux (3.2+) that's a full-window `display-popup`, which overlays Claude Code cleanly and disappears afterwards. outside tmux it writes to the terminal directly (see caveat) |
| `XQC_TTY_SECS` | `5` | takeover length |
| `XQC_STROBE_HZ` | `4` | strobe cycles/sec for the full-screen takeover. `0` = steady red, no flashing |
| `XQC_COOLDOWN_SECS` | `600` | min seconds between takeovers/hook yells per session |
| `XQC_STATE_DIR` | `~/.claude/xqc-proof` | per-session state (the statusline writes cost here so hooks, which aren't handed cost, can read it) |

## things i learned running it in real claude code (v2.1.341)

- statusline and hook commands run **with no controlling tty**, so `/dev/tty` fails. the docs say so for hooks; it's true for the statusline too. `xqc-proof` walks up the parent chain (`ps`) to claude's own tty and writes there. it works, but...
- ...if claude code is in fullscreen (alt-screen) mode and you're not in tmux, drawing over it leaves a stale frame until claude repaints. that's why `XQC_TTY` is **off** by default. in tmux the takeover is a `display-popup` instead, which has no such problem (this is what the video shows). `--watch` in a second pane is the other clean option.
- the tty takeover runs in a detached child (`setsid`) because claude reaps the statusline's process group after a few seconds.
- the in-band banner flips red/black once per statusline refresh (`refreshInterval: 1`), so about 1 Hz. that's claude code's minimum. claude truncates statusline lines that are wider than the window, so the banner measures the terminal (via the ancestor tty) and sizes itself.
- hooks only get `session_id`, `transcript_path` etc., not cost, so cost comes from the state file the statusline writes. install both or the hook can't see dollars.

## photosensitivity

the full-screen takeover flashes red/black at 4 Hz by default. set `XQC_STROBE_HZ=0` if that's not for you. the video has the same strobe.

## verified

- `python3 test_xqc_proof.py` (9 tests): plan usage stays calm, over-threshold banner, fast-mode/extra-credit badge, fast detection from transcript, garbage stdin, hook reads statusline state + `--block`, hook quiet under threshold, install merge keeps your existing config, demo frames fit 62x26.
- ran it as the real statusline + `Stop`/`PostToolUse` hooks inside claude code 2.1.341 (tmux, `--settings`, threshold lowered to $0.0005): the 12-line banner rendered under the prompt, the hook's `systemMessage` showed in the transcript, and the ancestor-tty takeover strobed the whole pane.
- recorded the live demo described above (real prompt, real $0.16, real tmux popup takeover).
- not verified: a real fast-mode session (no extra credits were burned to test this). `fast_mode` is a documented statusLine field; `usage.speed:"fast"` is inferred from the `"standard"` value real transcripts carry.

## re-shoot the video

`record_demo.sh` shows how it was captured (Xvfb + xfce4-terminal + ffmpeg x11grab at 60fps, ssh into a box with Claude Code, tmux, type a prompt with xdotool). it needs `SSH_TARGET` and a run script that starts `claude` with `XQC_THRESHOLD_USD=0.01 XQC_TTY=1`. then `python3 export_clip.py raw.mp4 demo.mp4 <start> <secs> <popup_start> <popup_end>` cuts the 30fps clip. needs ffmpeg + numpy.
