// Enclosure for the AQM carrier board V2  --  DRAFT, nothing measured.
//
// Coordinates: x = KiCad X - 100, y = 140 - KiCad Y (board corner bottom-left,
// seen from above like the PCB editor), z = 0 at the underside of the PCB.
// Board numbers come from aqm_carrier_v2.kicad_pcb and tools/params.py
// (all still "DOAN"). Sensor sizes are not known yet: the sensor bay is a
// plain compartment with vents.
//
// Render one part:   openscad -D "part=\"base\"" -o base.stl this_file.scad
// part = "base" | "lid" | "lid_print" | "assembly" | "open" | "exploded"

part = "assembly";
$fn = 48;

// ---- shell -----------------------------------------------------------------
W    = 2.4;     // wall
FL   = 2.4;     // floor
LID  = 2.4;     // lid plate
R    = 4;       // inner corner radius
SH   = 6;       // board standoff height
PCB  = 1.6;
HEAD = 24;      // free height above the board (tallest part: C1, guessed 20 mm)
FIT  = 0.25;    // lid lip clearance

X0 = -2;  X1 = 140;     // inner space; x > BAYX is the sensor bay
Y0 = -38; Y1 = 90;      // y < 0 holds the display and the USB cable
BAYX = 102;             // partition between electronics and sensors
PART_T = 1.6;

ZB = -SH;               // floor surface
ZT = PCB + HEAD;        // underside of the lid

// ---- board (from the PCB file) ----------------------------------------------
BOARD = [100, 80];
HOLES = [[3.6, 3.6], [96.4, 3.6], [3.6, 76.4], [96.4, 76.4]];
POSTS = [[X0 + R, Y0 + R], [X1 - R, Y0 + R], [X1 - R, Y1 - R], [X0 + R, Y1 - R]];

LCD_C    = [19.0, -16.2];   // display centre (check_mechanical.py)
LCD_D    = 38;              // display board diameter   (DOAN)
LCD_SEAT = 11;              // underside above the board (DOAN)
LCD_T    = 5;               // board + glass thickness  (DOAN)
LCD_WIN  = 33;              // visible window
LCD_TOP  = PCB + LCD_SEAT + LCD_T;

JACK_Y = 67.3;  JACK_Z = PCB + 6.5;     // DC jack axis (DOAN height)
USB_X  = [46, 71]; USB_Z = [9.5, 20.5]; // opening for the two USB plugs
BTN    = [[78.2, 71.4], [78.2, 62.5]];  // SW1, SW2
SLOT_Y = [-12, 24, 52, 70];             // cable slots in the partition (J4, J5, J2, J3)

module rrect(x0, y0, x1, y1, r) {
    translate([x0 + r, y0 + r]) offset(r) square([x1 - x0 - 2 * r, y1 - y0 - 2 * r]);
}

// ---- base ------------------------------------------------------------------
module base() {
    difference() {
        union() {
            difference() {
                translate([0, 0, ZB - FL]) linear_extrude(ZT - ZB + FL)
                    rrect(X0 - W, Y0 - W, X1 + W, Y1 + W, R + W);
                translate([0, 0, ZB]) linear_extrude(ZT - ZB + 1)
                    rrect(X0, Y0, X1, Y1, R);
            }
            for (p = HOLES) translate([p[0], p[1], ZB]) cylinder(d = 7, h = SH);
            for (p = POSTS) translate([p[0], p[1], ZB]) cylinder(d = 2 * R, h = ZT - ZB);
            translate([BAYX, Y0, ZB]) cube([PART_T, Y1 - Y0, ZT - ZB - 0.3]);
        }
        // screw pilots (M3 self-tapping)
        for (p = HOLES) translate([p[0], p[1], ZB + 0.8]) cylinder(d = 2.8, h = SH);
        for (p = POSTS) translate([p[0], p[1], ZT - 14]) cylinder(d = 2.8, h = 15);
        // DC jack, left wall
        translate([X0 - W - 1, JACK_Y, JACK_Z]) rotate([0, 90, 0]) cylinder(d = 12, h = W + 2);
        // USB cables, front wall
        translate([USB_X[0], Y0 - W - 1, USB_Z[0]])
            cube([USB_X[1] - USB_X[0], W + 2, USB_Z[1] - USB_Z[0]]);
        // relay cable notch (left wall) and fan cable notch (back wall)
        translate([X0 - W - 1, 43, 12]) cube([W + 2, 10, ZT]);
        translate([29, Y1 - 1, 12]) cube([11, W + 2, ZT]);
        // cable slots through the partition
        for (y = SLOT_Y) translate([BAYX - 1, y - 6, 8]) cube([PART_T + 2, 12, ZT]);
        // sensor bay vents: right wall and front wall
        for (y = [Y0 + 12 : 8 : Y1 - 12])
            translate([X1 - 1, y - 1.5, ZB + 4]) cube([W + 2, 3, ZT - ZB - 10]);
        for (x = [BAYX + 8 : 8 : X1 - 8])
            translate([x - 1.5, Y0 - W - 1, ZB + 4]) cube([3, W + 2, ZT - ZB - 10]);
    }
}

// ---- lid -------------------------------------------------------------------
module lid() {
    difference() {
        union() {
            translate([0, 0, ZT]) linear_extrude(LID)
                rrect(X0 - W, Y0 - W, X1 + W, Y1 + W, R + W);
            // lip that drops into the base
            difference() {
                translate([0, 0, ZT - 3]) linear_extrude(3) difference() {
                    rrect(X0 + FIT, Y0 + FIT, X1 - FIT, Y1 - FIT, R - FIT);
                    rrect(X0 + FIT + 1.6, Y0 + FIT + 1.6, X1 - FIT - 1.6, Y1 - FIT - 1.6, R - FIT - 1.6);
                }
                for (p = POSTS) translate([p[0], p[1], ZT - 4]) cylinder(d = 2 * R + 0.8, h = 5);
                translate([BAYX - 0.3, Y0 - 1, ZT - 4]) cube([PART_T + 0.6, Y1 - Y0 + 2, 5]);
                translate([X0 - 1, 42.5, ZT - 4]) cube([4, 11, 5]);
                translate([28.5, Y1 - 3, ZT - 4]) cube([12, 4, 5]);
            }
            // collar from the lid down to the display
            translate([LCD_C[0], LCD_C[1], LCD_TOP + 0.4]) cylinder(d = LCD_D, h = ZT - LCD_TOP);
        }
        // display window
        translate([LCD_C[0], LCD_C[1], LCD_TOP]) cylinder(d = LCD_WIN, h = ZT + LID);
        // lid screws, countersunk
        for (p = POSTS) {
            translate([p[0], p[1], ZT - 1]) cylinder(d = 3.4, h = LID + 2);
            translate([p[0], p[1], ZT + LID - 1.6]) cylinder(d1 = 3.4, d2 = 6.6, h = 1.7);
        }
        // buttons
        for (p = BTN) translate([p[0], p[1], ZT - 1]) cylinder(d = 5, h = LID + 2);
        // vents over the sensor bay
        for (y = [Y0 + 14 : 8 : Y1 - 14])
            translate([BAYX + 7, y - 1.5, ZT - 1]) cube([X1 - BAYX - 14, 3, LID + 2]);
        // warm air out, above the buck converter
        for (y = [12 : 6 : 48]) translate([10, y - 1.25, ZT - 1]) cube([20, 2.5, LID + 2]);
        // marking
        translate([46, -20, ZT + LID - 0.6]) linear_extrude(1)
            text("AQM-01", size = 9, font = "Liberation Sans:style=Bold");
        translate([46, -31, ZT + LID - 0.6]) linear_extrude(1)
            text("V2 DRAFT", size = 5, font = "Liberation Sans");
    }
}

// ---- what sits inside (picture only) ------------------------------------------
module mock() {
    color("seagreen") cube([BOARD[0], BOARD[1], PCB]);
    translate([0, 0, PCB]) {
        // ESP32 DevKit on sockets
        color("dimgray") translate([43.9, 13.7, 0]) cube([2.6, 56, 8.5]);
        color("dimgray") translate([69.4, 13.7, 0]) cube([2.6, 56, 8.5]);
        color("black") translate([43.9, 13.7, 9]) cube([29, 64.5, 1.6]);
        color("silver") translate([49.4, 53, 10.6]) cube([18, 20, 3]);
        color("silver") translate([50, 12.7, 10.6]) cube([9, 7, 3.2]);
        color("silver") translate([60, 12.7, 10.6]) cube([9, 7, 3.2]);
        // buck converter module
        color("royalblue") translate([8.8, 7.5, 3]) cube([23.6, 46.6, 1.6]);
        color("dimgray") translate([13, 22, 4.6]) cube([13, 13, 7]);
        // capacitors
        color("midnightblue") translate([38.1, 50.2, 0]) cylinder(d = 10, h = 20);
        color("midnightblue") translate([36.7, 29.2, 0]) cylinder(d = 8, h = 12);
        // DC jack
        color("black") translate([0.6, 60.5, 0]) cube([14.5, 9, 11]);
        // headers: fan, relay, buzzer, spares, sensors, display, buttons
        color("ivory") translate([28.7, 71.1, 0]) cube([11.2, 7.1, 8]);
        color("black") for (b = [[42.6, 11.3], [32.5, 8.7], [22.3, 8.7], [9.6, 11.3]])
            translate([2, b[0], 0]) cube([3.6, b[1], 8.5]);
        color("black") for (b = [[42.6, 11.3], [60.4, 11.3], [14.7, 11.3]])
            translate([92.2, b[0], 0]) cube([3.6, b[1], 8.5]);
        color("black") translate([78.2, 2, 0]) cube([13.8, 3.6, 8.5]);
        color("black") translate([8.3, 2, 0]) cube([21.4, 3.6, 8.5]);
        color("gray") for (p = BTN) translate([p[0] - 3, p[1] - 3, 0]) cube([6, 6, 5]);
    }
    // round display plugged into J6
    color("navy") translate([LCD_C[0], LCD_C[1], PCB + LCD_SEAT]) cylinder(d = LCD_D, h = 1.6);
    color("black") translate([LCD_C[0], LCD_C[1], PCB + LCD_SEAT + 1.6]) cylinder(d = 35, h = LCD_T - 1.6);
    color("deepskyblue") translate([LCD_C[0], LCD_C[1], LCD_TOP]) cylinder(d = 32.4, h = 0.1);
    // sensors in the bay: sizes guessed
    color("slategray") translate([108, 44, ZB + 2]) cube([26, 40, 13]);     // PM sensor
    color("crimson") translate([110, 8, ZB + 2]) cube([22, 27, 6]);         // CO2 sensor
    color("orange") translate([110, -30, ZB + 2]) cube([22, 27, 6]);        // VOC sensor
}

if (part == "base") base();
else if (part == "lid") lid();
else if (part == "lid_print") translate([0, 0, ZT + LID]) rotate([180, 0, 0]) lid();
else if (part == "open") { color("gainsboro") base(); mock(); }
else if (part == "exploded") {
    color("gainsboro") base(); mock();
    color("whitesmoke") translate([0, 0, 45]) lid();
}
else { color("gainsboro") base(); mock(); color("whitesmoke") lid(); }
