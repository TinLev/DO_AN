"""Generates the two project-specific footprints of the carrier board.

    python make_footprints.py

All dimensions come from params.py (none of them has been measured yet).
After changing one: run this script, then "Update footprints from library"
in the PCB editor, then rebuild.ps1.
"""

from pathlib import Path

import params

OUT = Path(__file__).resolve().parent.parent / "lib" / "aqm_carrier.pretty"

ESP_ROW_SPACING = params.dim("ESP_ROW_SPACING")
ESP_ROW_SPACING_ALT = params.dim("ESP_ROW_SPACING_ALT")
ESP_BOARD_ABOVE_PIN1 = params.dim("ESP_BOARD_ABOVE_PIN1")
ESP_BOARD_BELOW_PIN22 = params.dim("ESP_BOARD_BELOW_PIN22")
ESP_ANTENNA_OVERHANG = params.dim("ESP_ANTENNA_OVERHANG")
BUCK_PAD_DX = params.dim("BUCK_PAD_DX")
BUCK_PAD_DY = params.dim("BUCK_PAD_DY")
BUCK_PAD_DRILL = params.dim("BUCK_PAD_DRILL")
BUCK_BODY_MARGIN = 3.0

PITCH = 2.54
LEFT = params.ESP_LEFT
RIGHT = params.ESP_RIGHT

def text(kind, value, x, y, layer, size=1.0, justify=None, angle=0):
    j = f" (justify {justify})" if justify else ""
    thick = round(size * 0.15, 3)
    head = f'(property "{kind}" "{value}"' if kind in ("Reference", "Value") else f'(fp_text user "{value}"'
    return (f'  {head} (at {x:.3f} {y:.3f} {angle}) (layer "{layer}")\n'
            f'    (effects (font (size {size} {size}) (thickness {thick})){j}))')


def line(x1, y1, x2, y2, layer, width=0.12):
    return (f'  (fp_line (start {x1:.3f} {y1:.3f}) (end {x2:.3f} {y2:.3f}) '
            f'(stroke (width {width}) (type solid)) (layer "{layer}"))')


def rect(x1, y1, x2, y2, layer, width=0.12):
    return "\n".join([line(x1, y1, x2, y1, layer, width), line(x2, y1, x2, y2, layer, width),
                      line(x2, y2, x1, y2, layer, width), line(x1, y2, x1, y1, layer, width)])


def pad(number, x, y, size, drill, shape="circle"):
    return (f'  (pad "{number}" thru_hole {shape} (at {x:.3f} {y:.3f}) (size {size} {size}) '
            f'(drill {drill}) (layers "*.Cu" "*.Mask"))')


def footprint(name, description, body):
    return "\n".join([
        f'(footprint "{name}" (version 20240108) (generator "aqm_make_footprints") (layer "F.Cu")',
        f'  (descr "{description}")',
        "  (attr through_hole)",
        *body,
        ")", ""])


def esp32_socket():
    row = ESP_ROW_SPACING
    alt = ESP_ROW_SPACING_ALT
    right = (alt if alt else row) + 1.5
    top = -ESP_BOARD_ABOVE_PIN1
    bottom = 21 * PITCH + ESP_BOARD_BELOW_PIN22
    body = [
        text("Reference", "REF**", row / 2, 8.0, "F.SilkS"),
        text("Value", "ESP32-S3-DevKitC-1", row / 2, 30.0, "F.Fab", angle=90),
        rect(-1.5, top, right, bottom, "F.SilkS"),
        rect(-1.5, top, right, bottom, "F.Fab", 0.1),
        rect(-1.75, top - 0.25, right + 0.25, bottom + 0.25, "F.CrtYd", 0.05),
        # antenna part of the module, hanging past the dev board: drawing only
        rect(row / 2 - 9.0, top - ESP_ANTENNA_OVERHANG, row / 2 + 9.0, top, "Dwgs.User", 0.1),
        text("", "ANTENNA", row / 2, top - ESP_ANTENNA_OVERHANG / 2, "Dwgs.User", 0.8),
        text("", "ANT", row / 2, 1.2, "F.SilkS", 1.0),
        text("", "USB", row / 2, bottom - 1.5, "F.SilkS", 1.0),
        text("", "ESP32-S3-DevKitC-1", row / 2, 30.0, "F.SilkS", 1.0, angle=90),
    ]
    for i, name in enumerate(LEFT):
        y = i * PITCH
        body.append(pad(i + 1, 0, y, 1.7, 1.0, "rect" if i == 0 else "circle"))
        body.append(text("", name, 1.45, y, "F.SilkS", 0.8, "left"))
    for i, name in enumerate(RIGHT):
        y = i * PITCH
        body.append(pad(44 - i, row, y, 1.7, 1.0))
        if alt:
            body.append(pad(44 - i, alt, y, 1.7, 1.0))
        body.append(text("", name, row - 1.45, y, "F.SilkS", 0.8, "right"))
    if alt:
        body.append(text("", f"{row:.2f}", row, bottom - 1.3, "F.SilkS", 0.8, "right"))
        body.append(text("", f"{alt:.1f}", alt - 0.9, bottom - 2.6, "F.SilkS", 0.8, "right"))
    return footprint("ESP32-S3-DevKitC-1_Socket",
                     "Two 1x22 female headers, 2.54 mm, for an ESP32-S3-DevKitC-1. "
                     "Row spacing is an assumption, see tools/make_footprints.py", body)


def buck_module():
    dx, dy, m = BUCK_PAD_DX, BUCK_PAD_DY, BUCK_BODY_MARGIN
    body = [
        text("Reference", "REF**", dx / 2, dy / 2 - 3.0, "F.SilkS"),
        text("Value", "TPS54560 module", dx / 2, dy / 2 + 3.0, "F.Fab"),
        rect(-m, -m, dx + m, dy + m, "F.SilkS"),
        rect(-m, -m, dx + m, dy + m, "F.Fab", 0.1),
        rect(-m - 0.25, -m - 0.25, dx + m + 0.25, dy + m + 0.25, "F.CrtYd", 0.05),
        pad(1, 0, 0, 3.0, BUCK_PAD_DRILL, "rect"),
        pad(2, dx, 0, 3.0, BUCK_PAD_DRILL),
        pad(3, 0, dy, 3.0, BUCK_PAD_DRILL),
        pad(4, dx, dy, 3.0, BUCK_PAD_DRILL),
        text("", "IN+", 0, 2.8, "F.SilkS", 1.0),
        text("", "IN-", dx, 2.8, "F.SilkS", 1.0),
        text("", "OUT+", 0, dy - 2.8, "F.SilkS", 1.0),
        text("", "OUT-", dx, dy - 2.8, "F.SilkS", 1.0),
        text("", "12V > 5V", dx / 2, dy / 2, "F.SilkS", 1.0),
    ]
    return footprint("TPS54560_Module_4Pad",
                     "Step-down module on four solder points: 1 IN+, 2 IN-, 3 OUT+, 4 OUT-. "
                     "Pad positions are an assumption, see tools/make_footprints.py", body)


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "ESP32-S3-DevKitC-1_Socket.kicad_mod").write_text(esp32_socket(), encoding="utf-8")
    (OUT / "TPS54560_Module_4Pad.kicad_mod").write_text(buck_module(), encoding="utf-8")
    print("wrote", *sorted(p.name for p in OUT.glob("*.kicad_mod")))
