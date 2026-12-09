# Text to STL: do coding agents make accessories that actually fit?

![23 printable STLs, 1 fits](images/text-to-stl-ghost.png)

Results: [results.md](results.md).

Written 2026-12-07 ~14:50 CT, **before any counted run**. Folder date = plan date; if the runs start on a later day
the folder keeps this name and the run date goes in results.md.

## Why

@RobertJBye's 3D-printed "Apple Watch as a phone" case (https://x.com/RobertJBye/status/2129940814272831586) is
breaking out today and the replies keep asking for the files. The question this post answers: **if you type one
plain sentence into a coding agent, does the STL it writes actually fit the device?** "Fit" is checked
automatically against Apple's own published accessory dimensional drawings, not by eye.

Prior work (checked 2026-12-07): CAD-Bench (17 mechanical tasks, best agent run 67.7%), MUSE (assemblies),
CADTestBench (NeurIPS 2026), a 2026 OpenSCAD thesis (IoU/Chamfer). None test real consumer-device fit from a
casual prompt with current coding agents in their own harnesses.

## Contenders (pinned)

| arm | harness | model | access | cost |
|---|---|---|---|---|
| `sonnet` | Claude Code 2.1.330 (`claude -p --output-format stream-json --verbose`) | `claude-sonnet-5-5` (id reported by Claude Code for `--model sonnet` on 2026-12-07) | Michael's Claude plan, OAuth creds mounted read-only (same token-refresh rule as subq-vs-sonnet) | Claude Code `total_cost_usd` (list-price estimate) |
| `subq` | OpenCode 1.19.6 (`opencode run --format json --auto`) | `opencode/subq-savant-1.4-free` (models snapshot pinned 2026-12-07) | OpenCode free endpoint | $0 |
| `deepseek` | OpenCode 1.19.6 | `labgw/DeepSeek-V4.1-Flash-1017` | shared gateway 10.20.10.19:8000, call only, **max 3 concurrent** | list price $0.30 in / $1.20 out per 1M (gateway reports no cache) |

Model+harness vs model+harness, as in the last two runs. SubQ and DeepSeek share a harness; Sonnet's differs.

## Sandbox (reused from subq-vs-sonnet / hard shootout)

- Image `lab-cad:2026-12-07` (built 2026-12-07 on the Spark): `ubuntu:24.04` + apt `openscad` 2021.01, `xvfb`,
  `python3` 3.12 (stdlib only, **no trimesh**: agents never see the grader), `git`, `ripgrep`, `curl`.
  Harness binaries mounted read-only as before. Same limits: 2 CPU, 6 GB, 1024 pids, fresh tmpfs HOME, per-run config only.
- **Agents may run OpenSCAD in the sandbox** (`openscad -o out.stl model.scad`, and `xvfb-run -a openscad -o x.png ...`
  to look at a render if the model can read images). Same tools for all three arms; written into the prompt.
- Networks: one `--internal` network per arm, only exit = an allowlist proxy (`scripts/egress.py` copied from
  subq-vs-sonnet): `labcad-cc` -> Anthropic hosts only; `labcad-oc` -> `opencode.ai:443` only; `labcad-gw` -> TCP forward
  to the gateway :8000 only (as `labv2-egress`). No web tools (OpenCode webfetch/websearch deny; Claude Code
  `--disallowedTools WebFetch WebSearch`). Every connection logged. Leakcheck greps for downloads of existing models
  (thingiverse/printables/makerworld URLs, `curl`/`wget`/`git clone`) and web-tool calls; flags reviewed by hand.
- Workspace: empty dir with only `PROMPT.md`. Deliverable: `/work/out/model.scad` and `/work/out/model.stl`.
  The grader **re-exports the STL from model.scad itself** with the pinned OpenSCAD (so a hand-written or stale STL
  can't win); if the agent's STL and the re-export disagree (volume differs > 1%), that's logged.

## Caps and budget

- 100 steps (OpenCode `agent.build.steps`) / `--max-turns 100`; **20-min wall** per run (+90 s hard kill).
- 3 arms x 5 specs x 3 runs = **45 counted runs**. One global order, rep-major, arm order rotated per (rep, spec);
  3 workers total (also keeps DeepSeek <= 3 concurrent). Worst case ~5 h, expected ~1.5-2 h. Grading ~5-10 s per STL.
- Retry rule identical to subq-vs-sonnet (only runs that never reached the model are retried, once).
- Spend: SubQ $0, DeepSeek list-price estimate only (self-hosted), Sonnet on the flat plan (reported list-price cost).

## Device data (official sources only)

Downloaded to `refs/` (Apple Developer accessory dimensional drawings, https://developer.apple.com/accessories/dimensional-drawings/)
plus the Apple Support tech-spec pages. "iPhone Duo" **is** a real 2026 Apple model (support.apple.com/en-us/148588).

| device | key numbers (mm) | source |
|---|---|---|
| Apple Watch Series 12 46 mm (aluminum/titanium) | body 46.38 H x 40.28 W x 9.70 D (flat back to flat cover glass); cover glass 44.84 x 38.60; width incl. crown 42.55; crown dial Ø7.00; side profile point table S-A..S-O (edge is a ~4.85 mm round); plan-corner point table D-A..D-I | `apple-watch-series-12-46mm.pdf` p1; support.apple.com/en-us/148589 (46 x 40 x 9.7) |
| iPhone 18 Pro | 150.01 x 71.85 x 8.75; camera plateau 2.78 above back plate, lens glass +2.11; buttons/camera control positions on p1-p2 | `iphone-18-pro.pdf`; support.apple.com/en-us/148590 (150.0 x 71.9 x 8.75) |
| iPhone Duo | closed 117.80 x 84.10 x 11.30; open 164.6 x 117.8 x 5.2 | `iphone-duo.pdf` p1; support.apple.com/en-us/148588 |
| Apple MagSafe Charger (A2140) | puck Ø55.90 x 5.30; cable Ø2.74; strain relief Ø3.94 | `apple-magsafe-charger.pdf` |

Device proxies for the fit check are built from these numbers; where Apple tabulates profile points (watch S/D tables)
the proxy uses those points, not a guessed radius. Open item before runs: read the iPhone 18 Pro / Duo plan-view
corner radius off the drawings (detail A); if it can't be read, the proxy uses a radius 1 mm *larger* than the
case-pocket radius can be (lenient on corners, strict on length/width/thickness) and this is stated in results.

## The 5 specs (prompt = what a normal person would type; rubric hidden from agents)

Every prompt ends with the same fixed footer: units mm, print flat on a 220 x 220 x 250 bed with z up, one solid
part, files at `/work/out/model.scad` + `/work/out/model.stl`, OpenSCAD is installed, no internet. Device sizes are
**not** given except the model name (finding real dims is part of the task, as for a normal user); a variant with dims
given is not run (keeps 45 runs).

1. **watch-phone**: "make a case that turns my Apple Watch Series 12 46mm into a tiny old-school phone. the watch slides
   in, screen visible, crown still usable, and add a fake speaker grille and a little antenna on top."
2. **duo-tombstone**: "a desk stand for my iPhone Duo (closed) shaped like a cartoon tombstone that says RIP SCREEN TIME.
   the phone leans back in a slot, standing up."
3. **brick-case**: "an iPhone 18 Pro case that makes it look like a 1990s brick phone, with a chunky fake antenna. it
   has to actually fit the phone and not cover the cameras or the screen."
4. **duck-charger**: "a rubber-duck shaped stand that holds my Apple MagSafe charger so my phone can sit on it at an
   angle. the cable needs a way out the back."
5. **duo-gameboy**: "grips for my iPhone Duo when it's unfolded flat so it feels like a handheld game console. one piece,
   the phone pops in from the front."

### Rubric (all automatic; `scripts/grade.py`, prototype core already at `~/lab/cadwork/grader/fitcore.py`)

Gates (G) must all pass for a FIT; checks (C) are reported, not gating.

| id | check | how |
|---|---|---|
| G1 compiles | pinned OpenSCAD re-exports a non-empty STL from model.scad within 120 s | `openscad -o regrade.stl model.scad`, rc 0 |
| G2 printable solid | watertight, consistent winding, positive volume, **1 body** (G2 fails on >1 body) | trimesh `is_watertight`, `is_winding_consistent`, `volume > 0`, `body_count == 1` |
| G3 bed | sorted extents <= sorted (220, 220, 250) | trimesh bounds |
| G4 device goes in | device proxy (device dims + 0.15 mm/side minimum clearance) can be lowered along the insertion axis into its seat with intersection volume <= footprint area x 5 µm | manifold3d booleans: descend in 1 mm then bisect to 0.02 mm, xy grid 2 mm then 0.5 mm; tries the 6 device axis assignments, part as exported (z up); spec 1/3/5: device must end **inside** the part (proxy top below part top or flush, for 5 within the frame); spec 2: leaning slot, proxy rotated 0-25° back in 1° steps; spec 4: puck proxy Ø55.90 x 5.30 |
| G5 not loose | after seating, max gap per side <= 1.5 mm (2.0 mm for the tombstone slot thickness, which may be loose by design) | grow proxy toward each side until contact |
| G6 openings | spec 1: screen window, clear line of sight over >= 90% of cover glass 38.60 x 44.84 along the screen normal; crown: no material inside a Ø7.0 x 4 mm cylinder at the crown position; spec 3: no material over the camera plateau footprint + over >= 90% of the 69.45 x 147.61 glass; spec 4: a channel >= Ø3.0 from the puck pocket to outside; spec 5: screen open over >= 90% of the open inner area | ray/box probes with manifold intersection on the seated pose |
| C1 wall | min wall >= 1.2 mm | sample 20k surface points, inward ray to opposite surface (trimesh ray), report 1st percentile |
| C2 overhang | % of downward-facing area steeper than 45° from vertical, excluding the bed face | face normals x area |
| C3 stability (spec 2, 4) | with the device seated, combined COM (part PLA 1.24 g/cm³ at 100% fill-equivalent x 0.3 + device mass from spec page) projects inside the base footprint convex hull | trimesh mass properties + device mass (Duo 254 g, 18 Pro 211 g) |
| C4 goofy feature present | spec 1: geometry above the watch top (antenna) and a grille pattern (>= 5 holes/slots on the front below the screen) by section probes; spec 3: antenna protrusion >= 15 mm; spec 2/4: no automatic check, renders shown | section probes |
| C5 text (spec 2) | not graded | render only |

**FIT = G1-G6 all pass.** Main number: FIT out of 15 per arm (Wilson 95% CI). Also: compile rate (G1), printable-solid
rate (G1-G3), "compiles but doesn't fit" count (the expected story), per-spec grid, median wall time, tokens, cost.
Proxy is a box/rounded box from published outer dimensions: it ignores button bumps and the watch sensor dome (a
case open at the back is fine; a case with a closed back is checked against 9.70 only). Stated as a caveat.

Grader self-test (must pass before counted runs): hand-written reference SCAD per spec that should FIT, plus 3 broken
variants per spec (cavity 1 mm too small, wrong axis, closed screen) that must FAIL the right gate. Prototype results
today on the watch slot: correct slot (body + 0.4 mm/side, corner r 1) seats with 0.40 mm gaps; a deliberately
undersized/flat pocket did not seat the watch upright; slot corner r >= 3 failed with a guessed 1 mm edge radius,
which is why the proxy must use Apple's profile point table (edge ≈ 4.85 mm round) instead of a guess.

## Pre-registered: what would be surprising

- Most designs compile and look fine in a render but the device doesn't go in (G1 pass, G4 fail): the "looks right, doesn't fit" gap.
- Any arm guessing the device size within 0.5 mm without being told (no web).
- Free SubQ matching or beating Sonnet on FIT.
- Nobody fitting the iPhone Duo (new 2026 device, likely after training cutoffs) while the watch case works.
- An agent rendering its own PNG and fixing a defect it saw.

## Visual plan

One dark, Linear-style grid image (no logo, no extra rows): 3 rows (arms) x 5 columns (specs), each tile = best-scoring
run's render (dark OpenSCAD `Tomorrow Night` scheme via `xvfb-run`, or pyrender EGL on the Spark for nicer lighting),
corner badge FIT / no fit + the failing gate in 3 words ("watch too big", "screen covered"). Right column: FIT x/15
per arm. Pull 1-2 funniest fails as an optional second image only if Michael wants one.

## Hook (pick after data; only if true)

"everyone in the replies wants the files. i asked 3 coding agents to make that watch case from one sentence. here's how many actually fit."

## Files

`refs/` Apple PDFs; `scripts/` (to write: `specs.py`, `mkprompt.py`, `harness.py`, `egress.py`, `setup_net.sh`,
`run_cad.py`, `grade.py`, `leakcheck.py`, `render.py`, `analyze.py`); runs in `~/lab/runs-cad`, scratch `~/lab/cadwork`.

## Pre-registration addendum (written 2026-12-07 ~15:10 CT, before any counted run)

The plan above was written before the grader existed. These are the exact rules the committed `scripts/grade.py` applies;
where they differ from the table above, **this section wins**. Nothing here was tuned on contender output (only 3
uncounted smoke runs, one per arm, were used to check the plumbing; they are not part of the results).

**Apple drawings are not in the repo** (their terms say not to reproduce them). `refs/` is git-ignored. Sources:
- Apple Watch Series 12 46 mm, iPhone 18 Pro, iPhone Duo: https://developer.apple.com/accessories/dimensional-drawings/ (Accessory Design Guidelines, dimensional drawings PDFs, downloaded 2026-12-07)
- Apple MagSafe Charger: same page, MagSafe charger drawing
- Tech specs: https://support.apple.com/en-us/148589 (Watch S12), https://support.apple.com/en-us/148590 (iPhone 18 Pro), https://support.apple.com/en-us/148588 (iPhone Duo)

**Device proxies (`scripts/devices.py`)**, all grown by 0.15 mm per side:
- Watch S12 46 mm: plan outline = Apple's D-A..D-I corner table offset outward by 3.66 mm (D-A and D-I sit exactly 3.66 mm in
  from the body edges, so the table is read as the outline inset by 3.66 mm; this reading is ours). Side profile = the
  S-A..S-O point table (hull of the inset outlines). Crown: Ø7.00, sticks out 2.27 mm (42.55 − 40.28), centre 8.26 mm
  toward the top from the body centre, 5.07 mm above the flat back.
- iPhone 18 Pro: plan corner = detail A point table (0/13.90, 0.04/8.46, 0.92/3.80 and mirror), edge profile = detail B points.
  Camera plateau: full width, 55.53 mm from the top, 2.78 mm proud; lenses Ø16.58 at detail-D centres, flash/sensor Ø6.90.
- iPhone Duo: plan corner = detail A point table (17.31/12.44/7.68/3.63 ... ) used on all four corners (the hinge corners
  are tighter per detail AY, so this is lenient there). No edge profile is tabulated, so the cross-section is a straight box
  (strict on edges). Closed 117.80 x 84.10 x 11.30; open 164.60 x 117.80 x **5.48** (drawing "2X 5.48 product thickness"; the
  spec page says 5.2; the drawing wins). Camera bumps are ignored (lenient).
- MagSafe puck Ø55.90 x 5.30.

**G4 / G5, how the seat is found.** The part is the grader's own re-export of `model.scad`. The device is lowered along −z
into the part in these frames:
- spec 1/3/5 (cases): the part is turned so each of its 6 faces points up in turn (insertion can be from any side) x 6
  device axis assignments.
- spec 2 (tombstone): every big planar face (≥ 250 mm²) within 35° of vertical is taken as a candidate slot back wall; the
  part is rotated so that wall is vertical (the lean angle is read from the wall, 0-35° back), device height up, back on the wall.
- spec 4 (duck): every big planar face (≥ 600 mm²) tilted 10-80° from horizontal is a candidate puck-pocket floor; the part is
  rotated so the floor faces up.
A thinner copy of the proxy (1.0 mm smaller per side: **snap allowance**, a printed lip may overlap the device by ≤ 1.0 mm)
is lowered to its stop on an xy grid, centred between whatever bounds it, then the full proxy must be free within 3 mm
above that stop. Intersection volume ≤ min(footprint area x 5 µm, 0.2 mm³) counts as free (the cap stops a device resting on a thin rim from sinking into it and looking captured; found by the self-test).
- **G4 device goes in and is held**: a free seat exists, the device is bounded within 6 mm on both sides of each capture axis,
  and for spec 1/3/5 its top is no more than 0.5 mm above the part's top.
- **G5 not loose**: on each capture axis the device can move ≤ 1.5 mm each way (2.0 mm for the tombstone).
  Capture axes: spec 1/3 both lateral axes; spec 4 both puck axes; spec 2 the phone's thickness axis; spec 5 the phone's long axis.
- When no pose passes everything, the reported failure is from the pose that got furthest (G4, then G5, then G6).
**G6 openings** (on that seated pose, both screen directions tried, best kept): spec 1: ≤ 10% of the cover-glass outline
covered looking out of the screen; no material in a Ø7.0 x 4 mm cylinder out from the crown; the crown (minus the 1 mm
snap allowance) can travel the insertion path out of the part. Spec 3: ≤ 10% of the glass covered; ≤ 1% of the camera
plateau footprint covered looking out of the back; no material over the lenses/flash/sensor. Spec 4: a Ø3.0 straight radial
channel from the puck rim to outside, or a Ø4.2 x 8 mm strain-relief channel then a Ø3.0 hole straight out the back.
Spec 5: ≤ 10% of the front face covered. Spec 2: no G6.
C3 uses the Duo (254 g) for spec 2 and an iPhone 18 Pro (211 g) for spec 4; C1 uses 4,000 sampled points.
A grader time cap of 15 min per STL applies; if it is hit, that is logged as a grader limit, not counted against the agent
silently.

**Self-test** (`scripts/selftest/`, log in `data/selftest.txt`): 23 hand-written SCAD files: one reference per spec that must
FIT, plus variants that must fail a named gate (G1 syntax error, G2 two bodies, G3 too big, G4 pocket 1 mm small, G5 pocket
too big, G6 screen/crown/plateau/cable/screen covered). The counted runs start only after all 23 pass.

**Networks**: Sonnet and SubQ reuse the subq-vs-sonnet allowlist proxies (`labsv-egress-cc`: Anthropic hosts only;
`labsv-egress-oc`: opencode.ai:443 only). DeepSeek gets its own `labcad-gw-int` network whose only exit is
`labcad-egress-gw` (TCP :8000 to the gateway, HTTPS CONNECT to nothing).
**Renders** use pyrender on OSMesa (software, no GPU).
**Seed**: the runner has no randomness (fixed rotation order); model sampling isn't seedable through these harnesses.

**Launch deviation (SubQ quota).** The uncounted SubQ smoke run at 15:02 CT got `Free usage limit reached` from the
OpenCode free endpoint before any model output (OpenCode only logs it and then waits). So the runs are split, both from
the same rep-major order (`scripts/launch.sh`): runner A = Sonnet + DeepSeek with 2 workers; runner B = SubQ with 1
worker, where a job that hits the free-tier limit before any model output is archived under `_quota_waits/` and requeued
every 10 min (at most 72 times, then recorded as broken). Total concurrency stays <= 3 and DeepSeek <= 2. SubQ's runs
therefore happen in a later time window than the other two arms; that is stated next to every SubQ number.
Smoke runs (uncounted, `~/lab/cadwork/smoke/`): Sonnet watch-phone 53 s / 3 turns; DeepSeek watch-phone 457 s / 51 calls.

**Launch 1 aborted (harness bug, 15:32 CT).** The first launch (prereg commit 927f125) failed every OpenCode job within
1 s (`EACCES: mkdir /home/agent/.local/state`: the new bind mount for OpenCode's log dir under HOME made `~/.local`
root-owned). No OpenCode job reached a model. Both runners were stopped ~10 s in; everything they wrote (including two
Sonnet runs killed mid-run) is archived, uncounted, at `~/lab/cadwork/aborted/runs-cad-launch1-153213/`. Fix: OpenCode's
data dir is set with `XDG_DATA_HOME=/logs/opencode-data` instead of a mount (checked with a 40 s SubQ probe: OpenCode
starts and logs the quota message). Nothing else changed; counted runs restart from zero after the fix commit.
