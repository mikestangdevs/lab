// 1990s brick-phone case for "iPhone 18 Pro" -- DIMENSIONS ASSUMED (iPhone 17 Pro class). Check & edit!
$fn=48;
PL=150.0; PW=71.9; PT=8.8;   // phone length, width, thickness
PR=11;                       // phone corner radius
clr=0.4;                     // fit clearance per side
wall=3.5; floor_t=3;
ext=20;                      // earpiece housing above phone top
H=floor_t+PT;                // case height (open front, screen fully uncovered)
// camera plateau cutout (full-width bar at top of back)
cam_h=42; rail=5;
module rr(w,l,r,h){ translate([-w/2,0,0]) hull(){ for(x=[r,w-r],y=[r,l-r]) translate([x,y,0]) cylinder(r=r,h=h);} }
module body(){
  union(){
    rr(PW+2*clr+2*wall, PL+2*clr+2*wall+ext, PR+wall, H);
    // chunky antenna along +y on top-left corner of extension, flat-bottomed
    intersection(){
      translate([-(PW/2+clr+wall)+8, PL+2*clr+2*wall+ext-6, 0]) rotate([-90,0,0]) union(){
        translate([0,-5.5,0]) cylinder(r=6,h=30);
        translate([0,-5.5,30]) sphere(r=6);
      }
      translate([-100,0,0]) cube([200,300,40]);
    }
  }
}
module keypad(){
  // engraved 0.8mm into the underside (print face)
  y0=wall+clr+10; kw=15; kh=11; gx=3; gy=3;
  for(c=[0:2],r=[0:3]) translate([(c-1)*(kw+gx)-kw/2, y0+r*(kh+gy), -0.01]) rr(kw,kh,3,0.81);
  // dummy LCD
  translate([-22, y0+4*(kh+gy)+2,-0.01]) rr(44,16,2,0.81);
}
difference(){
  body();
  // phone cavity
  translate([0,wall,floor_t]) rr(PW+2*clr, PL+2*clr, PR, PT+1);
  // camera cutout
  translate([0,wall+clr+PL-cam_h-4,-1]) rr(PW-2*rail, cam_h, 6, floor_t+2);
  keypad();
  // USB-C / speaker cutout at bottom
  translate([-18,-1,floor_t+1]) cube([36,wall+2,PT]);
  // side button slots (approximate): left volume/action, right power
  translate([-PW/2-wall-1, wall+PL-65, floor_t+1.5]) cube([wall+2,45,PT]);
  translate([PW/2-1, wall+PL-75, floor_t+1.5]) cube([wall+2,30,PT]);
  // earpiece slots on top face of extension
  for(i=[-2:2]) translate([i*6-1.2, wall+PL+2*clr+6, H-1.2]) cube([2.4,ext-10,2]);
}
