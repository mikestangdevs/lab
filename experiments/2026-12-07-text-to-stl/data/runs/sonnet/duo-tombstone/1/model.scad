// RIP SCREEN TIME tombstone phone stand. Units mm.
// ASSUMPTION: "iPhone Duo" closed ~ 146 x 72 x 12 mm. Edit these if different.
ph_h=146; ph_w=72; ph_t=12; clr=1.5;
tilt=12;            // lean back from vertical
sw=124; st=16;      // slab width/thickness
H=235;              // slab height (local)
pl_w=150; pl_d=70; pl_h=28;  // plinth
$fn=64;
slot_w=ph_w+2*clr; slot_t=ph_t+2*clr; slot_z=12;

module slab2d(){ hull(){ translate([-sw/2+4,0]) square([sw-8,1]); translate([0,H-sw/2]) circle(d=sw);
  translate([-sw/2,0]) square([sw,H-sw/2]);} }
module slab(){ // local frame: front face at y=0, slab occupies y 0..st, z up
  difference(){
    rotate([90,0,0]) translate([0,0,-st]) linear_extrude(st) slab2d();
    // engraved text
    translate([0,0.01,0]) rotate([90,0,0]) translate([0,0,-1.4]) linear_extrude(1.4+0.01) {
      translate([0,198]) text("RIP",size=26,halign="center",valign="center",font="Liberation Sans:style=Bold");
      translate([0,172]) text("SCREEN TIME",size=11,halign="center",valign="center",font="Liberation Sans:style=Bold");
    }
  }
}
module body(){
  difference(){
    union(){
      // plinth
      translate([-pl_w/2,-pl_d+st+10,0]) cube([pl_w,pl_d,pl_h]);
      rotate([tilt,0,0]) slab();
    }
    // slot (local frame)
    rotate([tilt,0,0]) translate([-slot_w/2,-slot_t,slot_z]) cube([slot_w,slot_t+0.3,40]);
    // below bed
    translate([-200,-200,-100]) cube([400,400,100]);
  }
}
// keep slab from leaning behind-out: trim below z=0 done above
body();
