// Rubber-duck MagSafe phone stand
// Units: millimetres.  Prints in the modelled orientation, flat on the bed.

$fn = 72;

// MagSafe mounting face: tilted back 18 degrees from vertical.
tilt = 18;                 // degrees from vertical
a = 90 - tilt;             // X rotation that maps local +Z to the face normal
C = [0, -50, 92];          // centre of the MagSafe puck on the mounting face

puck_d     = 55.9;         // Apple MagSafe charger diameter
puck_clear = 0.35;         // radial clearance
puck_r     = puck_d/2 + puck_clear;
puck_depth = 4.4;        // puck protrudes about 0.5 mm for the retaining tabs

cable_r    = 7.0;          // spacious enough for the USB-C plug

function l2g(v) = C + [v[0],
                       v[1]*cos(a) - v[2]*sin(a),
                       v[1]*sin(a) + v[2]*cos(a)];

module at_face() {
    translate(C) rotate([a, 0, 0]) children();
}

module ell(c, r) {
    translate(c) scale(r) sphere(1);
}

// ---------------------------------------------------------------------------
// Duck body and neck (the head and bill are added after the chest is planed)

module torso() {
    union() {
        // Main sitting body, tail end at +Y
        hull() {
            ell([0, 42, 43], [36, 40, 40]);   // rounded rear
            ell([0, 10, 32], [47, 50, 52]);   // main body
            ell([0, -25, 40], [42, 44, 48]);  // lower breast
            ell([0, -35, 65], [40, 38, 48]);  // breast
            ell([0, -35, 92], [38, 35, 40]);  // upper breast
        }

        // Neck, leaning back a little
        hull() {
            ell([0, -5, 95],  [32, 30, 30]);
            ell([0, 10, 130], [25, 25, 28]);
            ell([0, 25, 160], [24, 24, 26]);
        }

        // Side wings, just soft bulges
        ell([-45, 10, 55], [8, 30, 22]);
        ell([ 45, 10, 55], [8, 30, 22]);

        // Upturned tail
        hull() {
            ell([0, 52, 62], [20, 22, 18]);
            ell([0, 72, 79], [7, 12, 9]);
        }

        // Low, broad "puddle" foot gives the tall duck a stable footprint
        ell([0, 2, 6], [58, 70, 18]);

        // Solid pad behind the MagSafe face so the circular face is fully backed
        at_face() translate([0, 0, -32]) cylinder(h = 32, r = 37);
    }
}

// A half-space in front of the MagSafe face, used to plane the chest flat.
module front_halfspace() {
    at_face() translate([-220, -220, 0]) cube([440, 440, 220]);
}

// ---------------------------------------------------------------------------
// Head, bill and eyes

module head_and_bill() {
    difference() {
        union() {
            ell([0, 35, 185], [32, 33, 32]);

            // Broad flattened duck bill
            hull() {
                ell([0,  12, 185], [20, 16, 9]);
                ell([0, -10, 183], [18, 16, 8]);
                ell([0, -28, 181], [10, 12, 5]);
            }
        }

        // Shallow eye hollows
        translate([-23, 12, 196]) sphere(4.2);
        translate([ 23, 12, 196]) sphere(4.2);

        // Thin slot between the upper and lower bill
        translate([-30, -36, 179.5]) cube([60, 32, 1.2]);
    }
}

// ---------------------------------------------------------------------------
// MagSafe pocket and the cable route to the back

module magnet_pocket() {
    at_face() {
        // Main puck recess.  It stops just below the face so the retaining
        // tabs can overlap the front rim of the MagSafe puck.
        translate([0, 0, -puck_depth]) cylinder(h = puck_depth + 0.05, r = puck_r);

        // Open cable groove through the bottom rim of the pocket
        translate([0, -44, -4]) rotate([90, 0, 0])
            cylinder(h = 26, r = cable_r);
    }
}

// Four flexible tabs overlap the front edge of the puck.  The gaps between
// them leave the 6-o'clock cable slot clear.
module retention_tabs() {
    at_face() {
        for (s = [15, 105, 195, 295]) {
            rotate([0, 0, s])
                rotate_extrude(angle = 55, $fn = 48)
                    polygon(points = [
                        [27.9, 0.70],
                        [27.4, -0.50],
                        [29.7, -0.50],
                        [29.7, 0.70]
                    ]);
        }
    }
}

// A self-supporting, gabled tunnel section.  Its flat bottom sits at z_bottom;
// the steep roof keeps the inside of the cable route printable without support.
module cable_section(y, z_bottom) {
    translate([0, y, z_bottom]) rotate([90, 0, 0])
        linear_extrude(height = 0.2)
            polygon(points = [
                [-cable_r, 0],
                [ cable_r, 0],
                [ cable_r, 6],
                [ 0,     13.5],
                [-cable_r, 6]
            ]);
}

module cable_tunnel() {
    hull() {
        cable_section(-60, 56);
        cable_section(94, 28.5);
    }
}

// ---------------------------------------------------------------------------
// Final part

module duck_stand() {
    difference() {
        union() {
            difference() {
                torso();
                front_halfspace();
                // Flat base on the build plate
                translate([-200, -200, -120]) cube([400, 400, 120]);
            }
            head_and_bill();
            retention_tabs();
        }

        magnet_pocket();
        cable_tunnel();
    }
}

duck_stand();
