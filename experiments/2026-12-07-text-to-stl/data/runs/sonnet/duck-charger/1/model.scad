// Rubber-duck MagSafe stand. mm. Duck faces -Y (toward the user); phone leans on its belly.
$fn = 64;
tilt   = 25;             // phone lean back from vertical
C      = [0, 0, 88];     // puck centre on the sloped face
puck_d = 57;             // MagSafe puck 56 + clearance
puck_h = 5.2;            // pocket depth (puck ~5.4 thick, sits ~flush)
slot_w = 9;              // cable groove width on the face

module ell(c, r) translate(c) scale(r) sphere(1);

// local frame of sloped face: +z = face normal (up/forward), +y = up the phone
module face() translate(C) rotate([90 - tilt, 0, 0]) children();

module body_cut() {
  difference() {
    union() {
      hull() {
        ell([0, 25, 80], [50, 55, 70]);
        translate([-48, -45, 0]) cube([96, 120, 8]);
      }
      hull() { ell([0, 54, 170], [34, 33, 33]); ell([0, 48, 125], [26, 24, 24]); }
    }
    // flatten the front into the phone face (neck included)
    face() translate([-200, -200, 0]) cube([400, 400, 200]);
  }
}

module duck() {
  difference() {
    union() {
      body_cut();
      // head (uncut, rounded) joined to neck
      ell([0, 54, 170], [34, 33, 33]);
      // beak
      ell([0, 21, 163], [14, 18, 7]);
      // eyes
      for (s = [-1, 1]) ell([s * 17, 28, 180], [4.5, 4.5, 4.5]);
      // wings
      for (s = [-1, 1]) hull() {
        ell([s * 47, 40, 90], [6, 26, 30]);
        ell([s * 44, 62, 70], [5, 14, 18]);
      }
      // tail
      hull() { ell([0, 82, 50], [14, 14, 14]); ell([0, 100, 92], [6, 8, 6]); }
      // feet base + lip that catches the phone's bottom edge
      hull() for (x = [-50, 50], y = [-62, 78]) translate([x, y, 0]) cylinder(r = 10, h = 8);
      translate([-38, -56, 0]) cube([76, 6, 16]);
    }
    // puck pocket
    face() translate([0, 0, -puck_h]) cylinder(d = puck_d, h = 20);
    // cable groove running down the face from puck to tunnel
    face() translate([-slot_w / 2, -72, -puck_h]) cube([slot_w, 72, 20]);
    // cable tunnel out the back (self-supporting pointed top, fits USB-C plug)
    translate([0, 140, 0]) rotate([90, 0, 0]) linear_extrude(200)
      polygon([[-9, 12], [9, 12], [9, 20], [0, 29], [-9, 20]]);
  }
}
duck();
