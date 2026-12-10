# repo-to-artifact

![repo-to-artifact live demo](demo.gif)

Full recording: [demo.mp4](demo.mp4) (1264×784, 28.8s, 30 fps, H.264, silent, real screen capture)

a claude code skill. `/repo-to-artifact <path-or-github-url>` turns any repo into a single-file interactive web page with a **Make your own** button. type a remix prompt, hit **Remix**, and a real `claude -p` rewrites the file while the page reloads into the new version.

zero deps. python 3 stdlib + one `SKILL.md`. built riding the claude explore "make your own" wave.

## install (one command)

```bash
git clone https://github.com/mikestangdevs/lab && sh lab/experiments/2026-12-09-repo-to-artifact/install.sh
```

that copies `skill/` into `~/.claude/skills/repo-to-artifact/` (set `CLAUDE_HOME` to change the root). then in claude code:

```
/repo-to-artifact https://github.com/bradymholt/cRonstrue
```

claude clones the repo shallow, reads it, writes `./artifact.html`, injects the widget, and starts the remix server on `http://localhost:8765`.

## what's in the box

| file | what |
|---|---|
| `skill/SKILL.md` | the skill: clone/read the repo, distill one mechanic, write `artifact.html` (one file, no build, no network), inject the widget, start the server |
| `skill/scripts/inject_remix.py` | idempotent: drops the **Make your own** widget (shadow-DOM, so it can't clash with the page's CSS) in before `</body>` |
| `skill/scripts/remix_server.py` | stdlib `http.server` on `127.0.0.1`. serves `artifact.html`, `POST /api/remix` runs `claude -p` in the artifact folder (keeps the old file as `artifact.prev.html`), re-injects the widget if the remix dropped it |
| `skill/assets/widget.html` | the button + panel. **Remix**, plus instant tweaks that need no claude (hue slider, invert), **Export my copy** (downloads the page as html) and **Copy Claude Code remix command** (the fallback when no server is running, e.g. on `file://`) |
| `install.sh` | the one-command install |
| `examples/` | the two files from the demo run, untouched |
| `cut_demo.py` | the ffmpeg cut list used for `demo.mp4` |

## the demo (what's real)

repo: [`bradymholt/cRonstrue`](https://github.com/bradymholt/cRonstrue) (cron expression → english).

1. **claude code, real terminal.** xfce4-terminal in Xvfb, real Claude Code 2.1.341 (Opus 5.5, high effort) on the Spark, real `/repo-to-artifact https://github.com/bradymholt/cRonstrue`. claude cloned the repo, read it, wrote [`examples/cronstrue-generated.html`](examples/cronstrue-generated.html) (a live cron-to-english page with an every-field breakdown, next run times, 12 one-click examples) and started the server. took **2m44s** real time.
2. **real Chrome** (same Xvfb screen) open on `localhost:8765`. clicked a preset, typed `0 9 * * MON`, got "At 09:00 AM, only on Monday" and the next Monday's date.
3. **real remix.** clicked **Make your own**, typed `turn it into a neon cyberpunk arcade cabinet: magenta and cyan on black, pixel font, scanlines, glowing`, hit **Remix**. the server ran a real `claude -p`, rewrote the file ([`examples/cronstrue-remixed-cyberpunk.html`](examples/cronstrue-remixed-cyberpunk.html), 21 KB → 34 KB), the page reloaded into the arcade cabinet, and the presets still work. the remix took **5m03s** real time.

what is edited in `demo.mp4`: only cuts and speed-ups of real frames, each speed-up labelled on screen (`sped up 45x` for claude working, `76x` for the remix wait, `2.5x` for typing the prompt). no rendered or mocked frames. the ffmpeg cut list is `cut_demo.py`; the 76 MB raw capture isn't committed. cursor and keystrokes are xdotool driving the real windows.

## caveats

- one take of the counted recording. before it, one full rehearsal run. the rehearsal found a real bug: `claude` isn't on `PATH` inside claude code's shell, so the first remix returned an error. `remix_server.py` now finds the binary (`CLAUDE_BIN`, `PATH`, `~/.local/bin`, `~/.claude/local`).
- the Spark has no JS runtime, so claude couldn't run the page it wrote. it said so, checked its own logic by reading, and fixed two bugs it found that way. i only checked the cron outputs shown in the video by eye (`0 9 * * MON`, a few presets). not a correctness test of the cron logic.
- the generated page is claude's own small re-implementation of the idea, not cRonstrue itself. nothing from the repo is run or imported.
- `claude -p` runs with `--permission-mode acceptEdits` and tools limited to Read/Edit/Write, inside the artifact folder. the server only listens on `127.0.0.1`. the skill treats repo contents as data. still: it clones and reads a repo you point it at, so point it at repos you'd read anyway.
- the `file://` fallback (no server) shows an error and points at the copy-command button. i saw that message once when the server couldn't run claude; i didn't separately record the pure `file://` flow.
