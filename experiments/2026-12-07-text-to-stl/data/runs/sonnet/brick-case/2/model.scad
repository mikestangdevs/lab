// Retro brick-phone case. ASSUMED phone size (iPhone 18 Pro specs unknown to me;
// based on iPhone 17 Pro 150.0 x 71.9 x 8.75). Edit these 3 to match your phone.
pw=71.9; pl=150.0; pt=8.75;
clr=0.4;          // clearance per side
wall=3.5; back=3; lip=1.2; lipt=1.2;
cam_h=46;         // camera window depth from top edge of phone (mm)
$fn=48;
cw=pw+2*clr; cl=pl+2*clr; ch=pt+2*clr;
ow=cw+2*wall; ol=cl+2*wall; oh=back+ch+lipt;

module rr(w,l,h,r){ translate([-w/2,-l/2,0]) hull() for(x=[r,w-r],y=[r,l-r]) translate([x,y,0]) cylinder(r=r,h=h); }

difference(){
  union(){
    rr(ow,ol,oh,9);
    // antenna: chunky stub with flat bottom, on top-left corner, running along +y
    intersection(){
      translate([-ow/2+11, ol/2-4, 0]) {
        translate([0,0,6]) rotate([-90,0,0]) cylinder(d=13,h=38);
        translate([0,38,6]) sphere(d=13);
        translate([0,38+0,6]) rotate([-90,0,0]) cylinder(d=13,h=0.01);
      }
      translate([-100,-100,0]) cube([200,300,50]);
    }
    // antenna base collar
    translate([-ow/2+11, ol/2-2, 6]) rotate([-90,0,0]) cylinder(d=16,h=6);
  }
  // phone cavity
  translate([0,0,back]) rr(cw,cl,ch+5,7);
  // screen opening
  translate([0,0,back+ch-0.01]) rr(cw-2*lip,cl-2*lip,lipt+1,6);
  // camera window (through back)
  translate([-cw/2,cl/2-cam_h,-1]) cube([cw,cam_h+0.5,back+2]);
  // engraved keypad (0.6 deep) on bed face, lower half
  for(r=[0:3],c=[0:2]) translate([(c-1)*17,-cl/2+14+r*13,-0.01]) rr(13,9,0.6,3);
  // engraved LCD
  translate([0,-cl/2+72,-0.01]) rr(40,16,0.6,2);
  // speaker slits
  for(i=[-2:2]) translate([i*4,-cl/2+100,-0.01]) rr(1.6,14,0.6,0.7);
}
