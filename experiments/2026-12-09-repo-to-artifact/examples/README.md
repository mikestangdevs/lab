# examples

the files from the recorded run, untouched.

- `sculta-studio-generated.html`: what `/repo-to-artifact https://github.com/wrong-nebula/sculta` wrote (a live Sculta-Pipe studio)
- `sculta-enclosure-remixed.html`: the same file after the on-camera remix (parametric 3D-printable enclosure generator)
- `enclosure-103x60x87-plate.stl`: the STL downloaded on camera (base + lid side by side, mm)

both pages load `sculta.wasm` from their own folder and aren't bundled with it here. to run one, copy `wasm/sculta.wasm` from [wrong-nebula/sculta](https://github.com/wrong-nebula/sculta) (GPL-3.0) next to it, rename the page to `artifact.html`, and run `python3 ../skill/scripts/remix_server.py --dir .` (`file://` can't fetch the wasm).
