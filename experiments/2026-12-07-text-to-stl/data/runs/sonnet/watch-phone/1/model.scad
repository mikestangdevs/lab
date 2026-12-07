// Apple Watch (46mm) "retro phone" case. Units: mm. Print flat, back on bed, as-is.
$fn=48;
// ---- watch (assumed ~46 x 39 x 10; check against your watch) ----
ww=39; wl=46; wt=10;
clr=0.4;
cw=ww+2*clr; cl=wl+2*clr; ct=wt+2*clr;      // pocket
wall=2.4; back=2; lip=2;
W=cw+2*wall; H=back+ct+lip;                 // body width / thickness
topz=18;  L=cl+wall+topz;                   // body length (grille zone on top)
rt=9; rb=1.5;                               // plan corner radii (top / bottom)
cham=2.5;

module plan(){
  hull(){
    for(s=[-1,1]){
      translate([s*(W/2-rt),L-rt]) circle(rt);
      translate([s*(W/2-rb),rb]) circle(rb);
    }
  }
}
module body(){
  hull(){
    linear_extrude(H-cham) plan();
    linear_extrude(H) offset(delta=-cham) plan();
  }
}
// window (screen)
winw=ww-3.2; winl=wl-4;
module window(){
  translate([0,clr+2+winl/2,0]) 
    linear_extrude(H+1) offset(r=7) square([winw-14,winl-14],center=true);
}
module grille(){
  gy=cl+wall+topz/2;
  for(r=[-1,1]) for(i=[-3:3])
    translate([i*4.2, gy+r*2.6, H-1.6]) hull(){
      translate([0,-0.6,0]) cylinder(d=1.6,h=2);
      translate([0,0.6,0]) cylinder(d=1.6,h=2);
    }
}
module antenna(){
  ax=W/2-9; r=2.2;
  // flat-bottomed rod along +y with ball tip
  hull(){
    translate([ax,L-4,r]) rotate([-90,0,0]) cylinder(r=r,h=1);
    translate([ax-r*0.8,L-4,0]) cube([r*1.6,1,1]);
  }
  hull(){
    translate([ax,L-4,r]) rotate([-90,0,0]) cylinder(r=r,h=1);
    translate([ax,L+17,r]) rotate([-90,0,0]) cylinder(r=1.5,h=0.1);
    translate([ax-1.2,L-4,0]) cube([2.4,21,0.5]);
  }
  translate([ax,L+17.5,r]) sphere(2.2);
}
module pocket(){
  translate([-cw/2,-1,back]) cube([cw,cl+1,ct]);
}
module crownslot(){
  // right wall opening for crown + side button
  translate([cw/2-1,cl-34,back+3.5]) cube([wall+2,27,ct-3.5]);
}
module bumps(){
  for(s=[-1,1]) translate([s*(cw/2-0.1),11.5,back+ct/2]) sphere(r=1.2,$fn=24);
}
union(){
  difference(){
    body();
    pocket(); window(); crownslot(); grille();
  }
  bumps();
  antenna();
}
