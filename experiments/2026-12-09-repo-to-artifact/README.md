# repo-to-artifact

![repo-to-artifact live demo](demo.gif)

Full recording: [demo.mp4](demo.mp4) (1920×1080 16:9, 28.9s, 30 fps, H.264, silent, real screen capture, 4 captioned beats)

a claude code skill. `/repo-to-artifact <path-or-github-url>` turns a repo into a single-file interactive page with a **Make your own** button. type a remix prompt, hit **Remix**, and a real `claude -p` rewrites the page, which reloads into the new version.

if the repo is an engine or CLI, the page drives the **real** engine, either its own WASM build in the browser or its prebuilt binary through a local endpoint. no faked output.

zero deps: python 3 stdlib + one `SKILL.md`.

## install (one command)

```bash
git clone https://github.com/mikestangdevs/lab && sh lab/experiments/2026-12-09-repo-to-artifact/install.sh
```

copies `skill/` into `~/.claude/skills/repo-to-artifact/` (set `CLAUDE_HOME` to change the root). then in claude code:

```
/repo-to-artifact https://github.com/wrong-nebula/sculta
```

## the demo: wrong-nebula/sculta

[`wrong-nebula/sculta`](https://github.com/wrong-nebula/sculta) is a pure-Rust headless 3D modeling engine for agents (`Sculta-Pipe` language, manifold CSG, studio PNG renderer, GLB/STL export). one take, everything on screen is real:

1. **claude code, real terminal.** xfce4-terminal in Xvfb, Claude Code 2.1.341 (Opus 5.5, high effort) on the Spark, `/repo-to-artifact https://github.com/wrong-nebula/sculta`. claude cloned the repo, found its `wasm/sculta.wasm` (no imports, raw `sculta_*` exports), tested it in headless chromium, and wrote [`examples/sculta-studio-generated.html`](examples/sculta-studio-generated.html). took **3m42s**.
2. **the studio, real Chrome** on `localhost:8765`. it's a live Sculta-Pipe editor: the real engine compiled to WASM runs in the tab, evals the code and renders its own studio PNG on every change (8-52 ms evals), with the engine's stats (verts, faces, watertight, genus, volume) and GLB/STL export. on camera: flange → gear → vase presets, then `teeth = 18` edited to `32` in the code and the `hole` slider dragged, and the gear rebuilds live.
3. **the remix, real `claude -p`.** clicked **Make your own** and typed `turn this into a parametric 3D-printable enclosure generator with live sliders for width, depth, height, wall thickness, bevel, and corner screw holes, plus a 1-click STL download button`. claude rewrote the page in about **6m55s** into [`examples/sculta-enclosure-remixed.html`](examples/sculta-enclosure-remixed.html), "Sculta enclosure lab": body/shell/screw/lid sliders, rounded or chamfered corners, M-size screw bosses, a lid with a locating lip and fit clearance, print-plate/assembled/exploded layouts, 6 starting points, and a guard (`legal()`) that clamps impossible values. on camera: width, height and bevel dragged (the box morphs on every move), width dragged back, then **Download STL**.

**the STL is real.** [`examples/enclosure-103x60x87-plate.stl`](examples/enclosure-103x60x87-plate.stl), 99,684 bytes, binary STL with header `sculta-core 0.4 binary STL`, 1,992 triangles (file size = 84 + 50 × 1,992 exactly), every one of its 2,988 edges shared by exactly 2 triangles (closed, no holes), bbox 218 × 60 × 87 mm (103 mm base + lid side by side on the plate).

**what's edited in `demo.mp4`:** cuts and speed-ups of real frames only, every speed-up labelled in the caption bar (148x while claude builds, 1.6x and 2.8x for edits and drags). the 80 px caption bar is stacked above the footage, never over it. cursor and keys are xdotool driving the real windows. cut list: [`cut_demo.py`](cut_demo.py) (raw captures not committed).

**1080p re-shoot (Dec 9, 9:05 PM CT).** the first cut was 1264×784 and cropped the 3D view (the lid on the print plate was off screen). beat 1 is still the real terminal take above, scaled into 16:9. beats 2-4 were re-recorded live in Chrome at 1920×1000 (zoom 125%) on the box, using the two pages from the real run plus the repo's `sculta.wasm`, served by `remix_server.py`. three honest differences from the original run:
- **beat 3's remix is a replay.** clicking **Remix** ran the real server, but `--claude` pointed at a script that copies in the enclosure page `claude -p` had already produced at 8:52 PM CT (instead of waiting another ~7 minutes for a new remix). the spinner and reload are real; the remix code is the original one.
- **a fit fix for the render.** both pages got one injected CSS rule so the engine's PNG fits its frame (`.stage img { position:absolute; inset:0; width:100%; height:100%; object-fit:contain }`). that's the cropping bug from the caveats below. the files in `examples/` are still the untouched originals.
- **a taller remix box.** the widget's prompt box is now 150 px tall (was 84) so the whole prompt is readable; `skill/assets/widget.html` has the change.

everything else is live: the gear rebuild, the slider morphs, and the STL. the STL downloaded on camera, `enclosure-167x60x83-plate.stl` (98,084 bytes, `sculta-core 0.4 binary STL`, 1,960 triangles, every edge shared by exactly 2 triangles, bbox 346 × 60 × 83 mm), came from the engine in the tab.

## how it works

| file | what |
|---|---|
| `skill/SKILL.md` | clone and read the repo, pick **engine mode** (drive the real WASM build or the official prebuilt release binary) or **pure mode** (re-implement a small idea in JS), write `artifact.html`, inject the widget, start the server |
| `skill/scripts/remix_server.py` | stdlib server on `127.0.0.1`. serves `artifact.html` and sibling `.wasm/.js/.png/.glb/.stl` files, `POST /api/exec/<tool>` runs a binary declared in `rta-tools.json` (fixed argv, no shell, whitelisted params, output files returned base64), `POST /api/remix` runs `claude -p` and tells it to keep the real engine (WASM or binary) in the loop |
| `skill/scripts/inject_remix.py` | idempotent: drops the shadow-DOM **Make your own** widget in before `</body>` |
| `skill/assets/widget.html` | **Remix**, plus instant tweaks that need no claude (hue, invert), **Export my copy**, **Copy Claude Code remix command** (fallback with no server) |
| `install.sh` | the one-command install |
| `examples/` | the generated studio, the remixed enclosure generator, the downloaded STL |

## caveats

- **one take.** the earlier cRonstrue version of this demo is replaced (Michael: a cron parser + CSS reskin is a weak example).
- **binary vs WASM.** the v0.4.6 release assets are named `forma-*`, and the binary inside is `forma` (its own STL header says `forma-core`; the repo's WASM says `sculta-core`). claude flagged that nothing in the repo builds a `forma` program, deleted it without running it, and used the repo's own `wasm/sculta.wasm` instead. before the take i ran that release binary once myself in a scratch dir (`--no-fs`) to check the CLI route: it worked and rendered in ~30 ms, but nothing in the demo uses it. so the binary endpoint (`/api/exec` + `rta-tools.json`) is tested with stand-in tools, not with sculta.
- **mid-take skill fix.** after act 2, before clicking Remix, i noticed the remix prompt only told claude about engines declared in `rta-tools.json`, not WASM. i added the WASM note to `remix_server.py` and restarted the server off camera (the page and the claude session weren't touched). the committed skill is the one that ran the remix.
- **page layout bugs, as generated.** in both pages the studio render is larger than its frame, so the bottom of the model is cropped (in the enclosure page, the lid on the print plate is mostly cut off on screen). the STL contains both parts.
- **not print-tested.** the STL is checked for format, size and closed edges, not sliced or printed. screw-hole and lid-fit dimensions are whatever claude's generator chose.
- **what the remix had.** `claude -p` ran with Read/Edit/Write only (no shell), so it couldn't execute the WASM while remixing. it worked from the page's existing engine code and the engine's language reference. the result worked first try on camera.
- the examples don't ship `sculta.wasm` (GPL-3.0, in the sculta repo); see `examples/README.md`.
