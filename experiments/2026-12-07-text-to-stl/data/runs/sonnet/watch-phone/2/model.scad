// Retro phone case for Apple Watch Series 12 46mm (assumed ~46 x 39 x 9.7 mm; adjust below)
$fn=48;
w_watch=39; l_watch=46; t_watch=9.7;
clr=0.4;                    // clearance per side
cw=w_watch+2*clr; cl=l_watch+2*clr; ct=t_watch+0.6;
wall=3; floor_t=2; lip_t=1.6; lip_w=2.2;
head=15;                    // solid "forehead" above the watch (speaker)
ow=cw+2*wall;
H=floor_t+ct+lip_t;
oy_top=cl+wall+head;        // top end y; cavity open at y<=0
cav_top=cl;                 // cavity ends at y=cl
cr=7;                       // corner radius of cavity/window

module rr(x0,x1,y0,y1,r){ hull() for(x=[x0+r,x1-r],y=[y0+r,y1-r]) translate([x,y]) circle(r); }

module outer(){
  r=10; y0=-5; // extends below 0, trimmed by open end
  hull(){
    linear_extrude(H-2) rr(-ow/2,ow/2,y0,oy_top,r);
    translate([0,0,H-2]) linear_extrude(2-0.01) offset(delta=-1.5) rr(-ow/2,ow/2,y0,oy_top,r);
  }
}
module body(){
  intersection(){ outer(); translate([-50,0,-1]) cube([100,200,H+2]); }
}
yc=cav_top-l_watch/2-clr; // unused helper
difference(){
  union(){
    body();
    // antenna: stub lying on the bed, top-left corner
    ax=-ow/2+7;
    translate([ax,oy_top-3,2.75]) rotate([-90,0,0]) cylinder(d=6.5,h=4);
    translate([ax,oy_top,2.75]) rotate([-90,0,0]) cylinder(d=4.5,h=20);
    translate([ax,oy_top+20,2.75]) sphere(d=5.5);
  }
  // watch cavity, open at the bottom
  translate([0,0,floor_t]) linear_extrude(ct) rr(-cw/2,cw/2,-20,cav_top,cr);
  // screen window through the front lip, open to the bottom
  translate([0,0,floor_t+ct-1]) linear_extrude(lip_t+3) rr(-cw/2+lip_w,cw/2-lip_w,-20,cav_top-lip_w,cr-lip_w+2);
  // crown + side button opening, right side
  translate([cw/2-1,cav_top-27,floor_t+0.8]) cube([wall+2,23,ct-0.8]);
  // fake speaker grille: row of slots in the forehead
  for(i=[-4:4]) translate([i*3.4,cav_top+wall+head/2+0.5,H-1.2])
    hull(){ translate([0,-2.5,0]) cylinder(d=1.6,h=2); translate([0,2.5,0]) cylinder(d=1.6,h=2); }
  // small earpiece-style round holes row under grille? (kept simple)
}
// retention bumps near the open end
for(s=[-1,1]) translate([s*(cw/2),6,floor_t+ct/2]) sphere(r=0.7,$fn=24);
