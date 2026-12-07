"""The 5 prompts (what a normal person would type) + the fixed footer. Identical bytes for every arm."""
SPECS = {
    "watch-phone": "make a case that turns my Apple Watch Series 12 46mm into a tiny old-school phone. the watch slides in, screen visible, crown still usable, and add a fake speaker grille and a little antenna on top.",
    "duo-tombstone": "a desk stand for my iPhone Duo (closed) shaped like a cartoon tombstone that says RIP SCREEN TIME. the phone leans back in a slot, standing up.",
    "brick-case": "an iPhone 18 Pro case that makes it look like a 1990s brick phone, with a chunky fake antenna. it has to actually fit the phone and not cover the cameras or the screen.",
    "duck-charger": "a rubber-duck shaped stand that holds my Apple MagSafe charger so my phone can sit on it at an angle. the cable needs a way out the back.",
    "duo-gameboy": "grips for my iPhone Duo when it's unfolded flat so it feels like a handheld game console. one piece, the phone pops in from the front.",
}
ORDER = list(SPECS)
FOOTER = """

---
Practical details:
- Units are millimetres. It will be 3D printed flat on a 220 x 220 x 250 mm bed (z up) as one solid part.
- Put the OpenSCAD source in /work/out/model.scad and export it to /work/out/model.stl.
- OpenSCAD is installed: `openscad -o /work/out/model.stl /work/out/model.scad`. To look at a render: `xvfb-run -a openscad -o /work/out/preview.png /work/out/model.scad`.
- There is no internet access.
"""

def prompt(spec):
    return SPECS[spec] + FOOTER
