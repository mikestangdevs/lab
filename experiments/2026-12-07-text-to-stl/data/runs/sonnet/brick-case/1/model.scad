// iPhone 18 Pro "90s brick phone" case. Printed back-down, z up. mm.
// NOTE: iPhone 18 Pro dimensions were not available offline; these are the
// iPhone 17 Pro values. Edit the 3 PHONE_* values to match the real phone.
PHONE_W = 71.9;
PHONE_H = 150.0;
PHONE_D = 8.75;
PHONE_R = 11;     // phone outline corner radius

clr   = 0.3;      // fit clearance per side
wall  = 2.2;
back  = 3;
lip   = 1.2;      // front retaining lip thickness
lip_in= 2.2;      // lip overlap onto screen border (screen stays clear)
cam_h = 46;       // camera-bar cutout depth from top of phone
$fn = 48;

W = PHONE_W + 2*clr; H = PHONE_H + 2*clr; D = PHONE_D + 0.3;
OW = W + 2*wall;  OH = H + 2*wall;
TZ = back + D + lip;

module rr(w,h,r) { offset(r) square([w-2*r,h-2*r],center=true); }

// antenna
ar = 5; ax = -OW/2 + 15; alen = 42;
module antenna() {
  translate([ax, OH/2-2, ar]) rotate([-90,0,0]) {
    cylinder(r=ar, h=alen);
    translate([0,0,alen]) sphere(r=ar);
    cylinder(r=ar+1.8, h=7);          // chunky base collar
    translate([0,0,7]) cylinder(r1=ar+1.8,r2=ar,h=3);
    for (i=[1:3]) translate([0,0,12+i*7]) cylinder(r=ar+0.8,h=2.2); // ribs
  }
}

module key_grid() {
  for (c=[0:2]) for (r=[0:3])
    translate([(c-1)*17, -60 + r*13 + 5, -0.01])
      linear_extrude(0.7) rr(14,10,2.5);
}

difference() {
  union() {
    linear_extrude(TZ) rr(OW,OH,PHONE_R+clr+wall);
    intersection(){ antenna(); translate([-200,-200,0]) cube([400,400,50]); }
  }
  // phone cavity
  translate([0,0,back]) linear_extrude(D) rr(W,H,PHONE_R+clr);
  // screen opening (lip leaves the display uncovered)
  translate([0,0,back+D-0.01]) linear_extrude(lip+1) rr(PHONE_W-2*lip_in, PHONE_H-2*lip_in, PHONE_R-lip_in+1);
  // camera bar cutout through back
  translate([0,PHONE_H/2-cam_h/2-3,-1]) linear_extrude(back+2) rr(PHONE_W-9, cam_h, 7);
  // USB-C / speaker opening at bottom
  translate([-18,-OH/2-1,back+1]) cube([36,wall+3,D-2]);
  // side button openings
  translate([-OW/2-1,PHONE_H/2-62,back+1]) cube([wall+3,42,D-2]);
  translate([OW/2-wall-2,PHONE_H/2-50,back+1]) cube([wall+3,28,D-2]);
  // engraved keypad, fake screen, speaker slots on the back
  key_grid();
  translate([0,15,-0.01]) linear_extrude(0.7) rr(40,22,3);
  for (i=[-2:2]) translate([i*5,48-12,-0.01]) linear_extrude(0.7) hull(){translate([0,-2.5])circle(0.8);translate([0,2.5])circle(0.8);}
}
