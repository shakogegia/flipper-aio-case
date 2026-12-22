// Flipper Zero AIO board v1.4 case. Remix of Victor's "Case for the Flipper Zero 3-in-1
// Expansion Board" (CC BY-SA 4.0). Lengths in mm. z = 0 is the original floor's outside.
part = "assembly"; // bottom, bottom_labels, lid, lid_labels, rxtx_button, slide_button, assembly, outsides
$fn = 64;

floor_extra = 1.2;   // extra floor, so M3x12 screws don't bottom out
label_d     = 0.4;   // two 0.2 mm layers
floor_z     = 1.5;   // inside of the floor
post_top    = 4.7;   // the board rests here
closed_h    = 11.6;  // original floor to lid outside, closed
bore_z      = -0.6;  // bottom of the screw holes, 0.6 mm of floor left
insert_d    = 4.4;   // for 5 mm OD x 4 mm brass inserts
insert_z    = 0.3;   // insert hole bottom: 4 mm insert + 0.4 mm for melt
relief_d    = 3.4;
tap_d       = 2.6;   // M3 cuts its own thread

// x, y, post diameter, push towards the case corner. Diameters keep clear of the radio modules.
insert_posts = [
    [ 5.65,  6.65, 7.6, [-1.2, -1.2]],  // USB-C corner
    [77.15,  6.65, 7.6, [ 1.2, -1.2]],  // Wi-Fi corner
    [77.15, 36.75, 6.6, [ 1.2,  1.2]],  // LF corner, CC1101 module 3.6 mm from the hole
];
tap_post = [5.65, 36.75, 5.5];          // RF corner, NRF24 module 2.8 mm from the hole

module o_bottom() translate([-94.2, -129, 0]) import("original/bottom.stl");
module o_lid()    translate([-94.2, -81.6, 0]) import("original/top.stl");
module o_rxtx()   translate([-149.74, -154.8, 0.25]) import("original/button_1.stl");
module o_slide()  translate([-142.57, -166.37, -5.9]) import("original/button_2.stl");

module slice2d(z) projection(cut = true) translate([0, 0, -z]) children();
module label2d() offset(0.02) offset(-0.02) difference() { slice2d(0.7) children(); slice2d(0.2) children(); }

module bottom_labels() translate([0, 0, -floor_extra]) linear_extrude(label_d) label2d() o_bottom();
module lid_labels() linear_extrude(label_d) label2d() o_lid();

module bottom() difference() {
    union() {
        o_bottom();
        // new outside layers with the label recesses, then plain floor up through the old recesses
        translate([0, 0, -floor_extra]) linear_extrude(label_d) slice2d(0.2) o_bottom();
        translate([0, 0, label_d - floor_extra]) linear_extrude(floor_extra + 0.2) slice2d(0.7) o_bottom();
        for (p = insert_posts) translate([p.x, p.y, floor_z - 0.1]) linear_extrude(post_top - floor_z + 0.1)
            hull() { circle(d = p[2]); translate(p[3]) circle(d = p[2]); }
        translate([tap_post.x, tap_post.y, floor_z - 0.1]) cylinder(d = tap_post.z, h = post_top - floor_z + 0.1);
    }
    for (p = insert_posts) translate([p.x, p.y, 0]) {
        translate([0, 0, insert_z]) cylinder(d = insert_d, h = 10);
        translate([0, 0, bore_z]) cylinder(d = relief_d, h = 10);
    }
    translate([tap_post.x, tap_post.y, bore_z]) cylinder(d = tap_d, h = 10);
}

module lid() o_lid();  // its label recesses are already there

// The knob passes through the floor, so it grows by the same amount as the floor.
module rxtx_button() {
    o_rxtx();
    translate([0, 0, -floor_extra]) intersection() { o_rxtx(); cube([20, 20, 1]); }
    translate([0, 0, 1 - floor_extra - 0.01]) linear_extrude(floor_extra + 0.02) slice2d(1) o_rxtx();
}

if (part == "bottom") bottom();
if (part == "bottom_labels") bottom_labels();
if (part == "lid") lid();
if (part == "lid_labels") lid_labels();
if (part == "rxtx_button") rxtx_button();
if (part == "slide_button") o_slide();
if (part == "assembly") {
    color("#F1E9DA") bottom(); color("#F99963") bottom_labels();
    translate([0, 45.4, closed_h + 12]) rotate([180, 0, 0]) { color("#F1E9DA") lid(); color("#F99963") lid_labels(); }
}
if (part == "outsides") {
    translate([0, 100, 0]) rotate([180, 0, 0]) { color("#F1E9DA") lid(); color("#F99963") lid_labels(); }
    translate([0, 45.4, 0]) rotate([180, 0, 0]) { color("#F1E9DA") bottom(); color("#F99963") bottom_labels(); }
}
