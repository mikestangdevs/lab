Update from Michael: the 25-minute time budget is lifted. There is no time limit now (only a 90-minute safety ceiling against hangs). Take the time you need.

Do a deep polish pass on Orbital Mech Extraction until it genuinely looks like a polished indie game trailer and plays well:
1. Render the full 1500-frame `-- --demo` with Movie Maker, look at at least 12 frames spread across it with Read, and list honestly what looks like coder art or reads poorly.
2. Fix them: canyon scale and depth (big mesas, layered haze, strata), the ringed planet + twin moons composition, mech silhouette and detail (more panels, greebles, emissive accents, believable walk cycle and foot plants), railgun beam/shockwave and the orbital strike as the money shot (blinding, huge, readable, with debris/sparks and screen shake), drones readable as menacing silhouettes with crimson eyes, dust storm atmosphere, HUD polish. Keep camera framing cinematic: action always visible, nothing blocking it, no clipping.
3. Make sure normal play (not demo) is fun and responsive with the specified controls, and the Web/Compatibility fallback does not crash.
4. Re-run the demo render and inspect again. Repeat until you are satisfied (at least 2 more inspect-fix loops). Keep the demo at exactly 1500 frames, deterministic, solid 60 fps on this GPU (verify with `-- --bench`).
5. Keep using the Godot MCP tools (run_project + get_debug_output after major changes, scene edits via create_scene/add_node/save_scene where it fits).
6. Update NOTES.md (best-moment frame numbers for hero wide shot, mech close-up, railgun shot, orbital strike; the latest BENCH line; MCP tool usage; known issues). Delete leftover frame dumps in _shots/ when done.

Specific notes from reviewing your pass-1 frame 180:
- The HUD FPS readout shows "FPS 12" in Movie Maker frames (it measures wall-clock while the movie writer encodes). In `--demo` mode hide the FPS readout entirely (keep it in normal play and print it in `--bench`). Never fake the number.
- The mech still reads as stacked boxes. Give it a sculpted silhouette: beveled/chamfered armor plates (custom ArrayMesh or SurfaceTool), cylinders and prisms for joints and barrels, layered panel lines, emissive trim, a distinct cockpit visor shape, visible railgun barrel and missile pod, thrusters with real flame cones. It should look like a mech from a game, not a block-out.
- The atmosphere/planet/haze direction is good; push depth and contrast further.
- Check real-time performance with `-- --bench` and fix it if it is well under 60 fps on this GPU at 1920x1080.
