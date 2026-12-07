$fn = 64;

phone_h = 160;
phone_t = 14;
phone_lean = 20;
slot_w = 84;
slot_t = 15;

tomb_w = 128;
tomb_t = 18;
tomb_front = 30;
tomb_back = tomb_front + tomb_t;
arch_z = 170;
tomb_h = arch_z + tomb_w / 2;

base_w = 158;
base_d = 108;
base_h = 12;
base_r = 18;
base_y = -2;

lip_w = 104;
lip_d = 30;
lip_y = -40;
lip_h = 26;

phone_z = 6.5;
phone_y = tomb_front - phone_h * sin(phone_lean) - (phone_t / 2) * cos(phone_lean);

text_depth = 1.2;
border_depth = 1.0;

module rounded_rect(w, d, r) {
  hull() {
    for (x = [-1, 1])
      for (y = [-1, 1])
        translate([x * (w / 2 - r), y * (d / 2 - r)])
          circle(r = r);
  }
}

module rounded_slab(w, d, h, r, ch) {
  hull() {
    linear_extrude(height = h - ch)
      rounded_rect(w, d, r);
    translate([0, 0, h - ch])
      linear_extrude(height = ch)
        rounded_rect(w - 2 * ch, d - 2 * ch, max(0.5, r - ch));
  }
}

module base_shape() {
  translate([0, base_y, 0])
    rounded_slab(base_w, base_d, base_h, base_r, 3);
}

module front_lip() {
  translate([0, lip_y, 0])
    rounded_slab(lip_w, lip_d, lip_h, 8, 4);
}

module tombstone_2d() {
  hull() {
    translate([-tomb_w / 2, 0])
      square([tomb_w, arch_z]);
    translate([0, arch_z])
      circle(r = tomb_w / 2);
  }
}

module tombstone_solid() {
  translate([0, tomb_back, 0])
    rotate([90, 0, 0])
      linear_extrude(height = tomb_t)
        tombstone_2d();
}

module border_ring_2d() {
  intersection() {
    difference() {
      offset(delta = -4) tombstone_2d();
      offset(delta = -8) tombstone_2d();
    }
    translate([-tomb_w / 2, base_h + 1])
      square([tomb_w, tomb_h]);
  }
}

module slot_cut() {
  translate([0, phone_y, phone_z])
    rotate([-phone_lean, 0, 0])
      translate([-slot_w / 2, -slot_t / 2, -0.5])
        cube([slot_w, slot_t, 50]);
}

module engraved_text(t, s, z) {
  translate([0, tomb_front, z])
    rotate([90, 0, 0])
      translate([0, 0, -text_depth])
        linear_extrude(height = text_depth)
          text(t, size = s, font = "DejaVu Sans:style=Bold",
               halign = "center", valign = "center");
}

module tombstone_engraving() {
  translate([0, tomb_front, 0])
    rotate([90, 0, 0])
      translate([0, 0, -border_depth])
        linear_extrude(height = border_depth)
          border_ring_2d();
  engraved_text("RIP", 26, 199);
  engraved_text("SCREEN TIME", 10.2, 173);
}

difference() {
  union() {
    base_shape();
    front_lip();
    tombstone_solid();
  }
  slot_cut();
  tombstone_engraving();
}
