$fn = 72;

phone_w = 158.0;
phone_h = 120.0;
phone_t = 5.7;
phone_r = 9.0;

clearance = 0.45;
side_wall = 2.6;
lip_thickness = 2.4;
lip_overlap = 1.2;
lip_land = 0.8;
back_gap = 0.25;
back_rim_w = 2.0;
back_rim_t = 2.4;

grip_ext = 27.0;
pod_w = 30.0;
pod_h = 122.0;
pod_r = 14.0;
grip_depth = 32.0;

inner_w = phone_w + 2*clearance;
inner_h = phone_h + 2*clearance;
frame_w = inner_w + 2*side_wall;
frame_h = inner_h + 2*side_wall;
frame_r = phone_r + clearance + side_wall;

phone_front_z = lip_thickness;
phone_back_z = phone_front_z + phone_t;
cavity_back_z = phone_back_z + back_gap;
body_depth = cavity_back_z + back_rim_t;

module rrect(w,h,r) {
    rr = min(r, min(w,h)/2 - 0.01);
    hull() {
        translate([-w/2+rr,-h/2+rr]) circle(rr);
        translate([ w/2-rr,-h/2+rr]) circle(rr);
        translate([-w/2+rr, h/2-rr]) circle(rr);
        translate([ w/2-rr, h/2-rr]) circle(rr);
    }
}

module body_blank() {
    linear_extrude(height=body_depth)
        rrect(frame_w, frame_h, frame_r);
}

module phone_pocket() {
    translate([0,0,phone_front_z])
        linear_extrude(height=cavity_back_z-phone_front_z+0.1)
            rrect(inner_w, inner_h, phone_r+clearance);
}

module back_opening() {
    translate([0,0,cavity_back_z])
        linear_extrude(height=body_depth-cavity_back_z+1.0)
            rrect(inner_w-2*back_rim_w, inner_h-2*back_rim_w,
                  max(2, phone_r+clearance-back_rim_w));
}

module lead_in() {
    lip_open_w = phone_w-2*lip_overlap;
    lip_open_h = phone_h-2*lip_overlap;
    lip_open_r = max(2, phone_r-lip_overlap);
    hull() {
        translate([0,0,-0.1])
            linear_extrude(height=0.04)
                rrect(inner_w, inner_h, phone_r+clearance);
        translate([0,0,lip_thickness-lip_land])
            linear_extrude(height=0.04)
                rrect(lip_open_w, lip_open_h, lip_open_r);
        translate([0,0,lip_thickness+0.05])
            linear_extrude(height=0.04)
                rrect(lip_open_w, lip_open_h, lip_open_r);
    }
}

module lip_slots() {
    slot_z = (lip_thickness+0.3)/2 - 0.1;
    for (y=[-42,-21,0,21,42])
        translate([0,y,slot_z])
            cube([frame_w+6, 0.8, lip_thickness+0.3], center=true);
    for (x=[-55,-27.5,0,27.5,55])
        translate([x,0,slot_z])
            cube([0.8, frame_h+6, lip_thickness+0.3], center=true);
}

module pod_slice(z,w,h,r,outer_x,yc=0) {
    translate([outer_x-w/2, yc, z])
        linear_extrude(height=0.04)
            rrect(w,h,r);
}

module right_pod() {
    max_x = frame_w/2 + grip_ext;
    hull() {
        pod_slice(0, pod_w-1.6, pod_h-1.6, pod_r-0.8, max_x-0.8);
        pod_slice(1.0, pod_w, pod_h, pod_r, max_x);
        pod_slice(7.0, pod_w, pod_h, pod_r, max_x);
        pod_slice(16.0, pod_w-1.2, pod_h-1.2, pod_r-0.6, max_x-0.6);
        pod_slice(24.0, pod_w-4.0, pod_h-4.0, pod_r-2.0, max_x-2.0);
        pod_slice(grip_depth-0.1, pod_w-11.0, pod_h-18.0,
                  pod_r-4.0, max_x-5.5);
    }
}

module left_pod() {
    mirror([1,0,0]) right_pod();
}

module finger_grooves() {
    pod_cx = frame_w/2 + grip_ext - pod_w/2;
    for (sx=[-1,1])
        for (y=[-32,-11,11,32])
            translate([sx*pod_cx, y, grip_depth+4.0])
                rotate([0,90,0])
                    cylinder(h=46, r=7.0, center=true);
}

module part() {
    difference() {
        union() {
            body_blank();
            right_pod();
            left_pod();
        }
        phone_pocket();
        back_opening();
        lead_in();
        lip_slots();
        finger_grooves();
    }
}

part();
