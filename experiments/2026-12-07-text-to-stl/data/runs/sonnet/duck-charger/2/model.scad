// Rubber-duck MagSafe charger stand
// Units: mm. Printed on its flat base, z up. Duck faces -y (toward the user).
$fn = 72;

tilt   = 65;                 // face angle from horizontal (leans back 25 deg)
L      = [0, -61.5, 12];     // bottom edge of the charging face (phone rests on lip here)
puck_d = 57.5;               // MagSafe puck 55.9 mm + clearance
puck_h = 6.2;                // puck thickness 5.5 mm + clearance
puck_s = 98;                 // puck centre distance up the face from the lip
cable_w = 10;                // cable slot width
cable_h = 7;                 // underside groove height

module local() { translate(L) rotate([tilt,0,0]) children(); }

// puck centre in global coordinates
C = L + [0, puck_s*cos(tilt), puck_s*sin(tilt)];

module body() {
    hull() {
        translate([0,-6,0]) scale([68,56,1]) cylinder(r=1,h=4);
        translate([0,16.2,84.1]) scale([1.25,1,1]) sphere(r=55);
    }
    local() translate([-38,-8,-40]) cube([76,108,40]);      // solid backing for the face
}

module head() {
    hull() {
        translate([0,31,160]) sphere(r=33);
        translate([0,24,130]) sphere(r=30);
    }
}

module duck() {
    difference() {
        union() { body(); head(); }
        // flatten the charging face
        local() translate([-200,-8,0]) cube([400,158,200]);
    }
    // phone lip
    local() translate([-36,-8.5,-3]) cube([72,8.5,10]);
    // beak (above the phone's top edge)
    translate([0,2,154]) scale([15,26,6]) sphere(r=1);
    // eyes
    for (s=[-1,1]) translate([s*16,8,170]) sphere(r=4.5);
    // tail
    hull() {
        translate([0,62,72]) sphere(r=20);
        translate([0,86,102]) sphere(r=8);
    }
    // wings
    for (s=[-1,1]) translate([s*62,28,78]) rotate([0,0,s*10]) scale([9,30,24]) sphere(r=1);
}

difference() {
    duck();
    // puck pocket
    translate(C) rotate([tilt,0,0]) translate([0,0,-puck_h]) cylinder(d=puck_d,h=20);
    // finger notch so the puck can be pried out
    translate(C) rotate([tilt,0,0]) translate([0,-puck_d/2,-puck_h]) cylinder(d=14,h=20);
    // vertical cable shaft behind the puck, open at the bottom
    translate([-cable_w/2,-22,-1]) cube([cable_w,20,C[2]-1]);
    // underside groove out the back
    translate([-cable_w/2,-22,-1]) cube([cable_w,140,cable_h+1]);
    // keep everything above the bed
    translate([-300,-300,-100]) cube([600,600,100]);
}
