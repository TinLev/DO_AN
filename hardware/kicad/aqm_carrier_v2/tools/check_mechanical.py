"""Mechanical check of what plugs into the carrier board, from above.

    D:\\KiCad\\bin\\python.exe tools\\check_mechanical.py aqm_carrier_v2.kicad_pcb

Two envelopes are built from params.py (all still assumptions):
  * the round display board that plugs into J6 and lies parallel to the board
  * the USB plug + stiff cable that sticks out of the ESP32's USB end
Both float above the board, so only TALL parts may not lie under them (every
footprint except resistors, diodes, test points and mounting holes counts as
tall). The envelopes are drawn on the Dwgs.User layer so they show up in the
assembly drawing. Exit code 1 when an envelope hits a tall part or the two
envelopes hit each other.
"""

import math
import os
import sys

import pcbnew

import params

LOW_PREFIXES = ("R", "D", "TP", "H")
LAYER_NAME = "Dwgs.User"
MARGIN = 1.0      # mm kept free around each envelope


def mm(v):
    return pcbnew.ToMM(v)


def strip_drawings(text):
    """Board file text without the top-level graphics on Dwgs.User (the
    envelopes drawn by an earlier run)."""
    out, i, n = [], 0, len(text)
    while True:
        start = text.find("\n\t(gr_", i)
        if start < 0:
            out.append(text[i:])
            return "".join(out)
        depth, j, in_string = 0, start + 2, False
        while True:
            c = text[j]
            if in_string:
                if c == "\\":
                    j += 1
                elif c == '"':
                    in_string = False
            elif c == '"':
                in_string = True
            elif c == "(":
                depth += 1
            elif c == ")":
                depth -= 1
                if depth == 0:
                    break
            j += 1
        block = text[start:j + 1]
        out.append(text[i:start])
        if f'(layer "{LAYER_NAME}")' not in block:
            out.append(block)
        i = j + 1


def pad_xy(fp, number):
    for pad in fp.Pads():
        if pad.GetNumber() == number:
            p = pad.GetPosition()
            return mm(p.x), mm(p.y)
    raise SystemExit(f"{fp.GetReference()}: no pad {number}")


def courtyard(fp):
    """Axis-aligned box of a footprint: (x1, y1, x2, y2) in mm."""
    try:
        box = fp.GetCourtyard(pcbnew.F_CrtYd).BBox()
        if box.GetWidth() <= 0:
            raise ValueError
    except Exception:
        box = fp.GetBoundingBox(False)
    return mm(box.GetX()), mm(box.GetY()), mm(box.GetX() + box.GetWidth()), mm(box.GetY() + box.GetHeight())


def circle_box_gap(cx, cy, r, box):
    dx = max(box[0] - cx, 0, cx - box[2])
    dy = max(box[1] - cy, 0, cy - box[3])
    return math.hypot(dx, dy) - r


def box_box_gap(a, b):
    dx = max(b[0] - a[2], a[0] - b[2], 0)
    dy = max(b[1] - a[3], a[1] - b[3], 0)
    if dx == 0 and dy == 0:
        return -min(a[2] - b[0], b[2] - a[0], a[3] - b[1], b[3] - a[1])
    return math.hypot(dx, dy)


def add_line(board, layer, a, b):
    s = pcbnew.PCB_SHAPE(board)
    s.SetShape(pcbnew.SHAPE_T_SEGMENT)
    s.SetStart(pcbnew.VECTOR2I(pcbnew.FromMM(a[0]), pcbnew.FromMM(a[1])))
    s.SetEnd(pcbnew.VECTOR2I(pcbnew.FromMM(b[0]), pcbnew.FromMM(b[1])))
    s.SetLayer(layer)
    s.SetWidth(pcbnew.FromMM(0.15))
    board.Add(s)


def add_text(board, layer, value, x, y):
    t = pcbnew.PCB_TEXT(board)
    t.SetText(value)
    t.SetLayer(layer)
    t.SetPosition(pcbnew.VECTOR2I(pcbnew.FromMM(x), pcbnew.FromMM(y)))
    t.SetTextSize(pcbnew.VECTOR2I(pcbnew.FromMM(1.2), pcbnew.FromMM(1.2)))
    t.SetTextThickness(pcbnew.FromMM(0.15))
    board.Add(t)


def main():
    path = sys.argv[1]
    with open(path, encoding="utf-8") as handle:
        original = handle.read()
    stripped = strip_drawings(original)
    if stripped != original:
        with open(path, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(stripped)
    board = pcbnew.LoadBoard(path)
    layer = board.GetLayerID(LAYER_NAME)
    parts = {fp.GetReference(): fp for fp in board.GetFootprints()}
    tall = {ref: courtyard(fp) for ref, fp in parts.items() if not ref.startswith(LOW_PREFIXES)}

    # display on J6
    j6 = parts["J6"]
    count = len(params.MODULES["J6"][2])
    x1, y1 = pad_xy(j6, "1")
    x8, y8 = pad_xy(j6, str(count))
    length = math.hypot(x8 - x1, y8 - y1)
    ux, uy = (x8 - x1) / length, (y8 - y1) / length
    left = (uy, -ux)                       # left of the walk from pin 1 to the last pin, seen from above
    side = 1 if params.dim("LCD_SIDE_OF_HEADER") == "left" else -1
    offset = params.dim("LCD_CENTER_FROM_HEADER")
    radius = params.dim("LCD_BOARD_DIAMETER") / 2
    mid = ((x1 + x8) / 2, (y1 + y8) / 2)
    centre = (mid[0] + side * left[0] * offset, mid[1] + side * left[1] * offset)
    other = (mid[0] - side * left[0] * offset, mid[1] - side * left[1] * offset)

    # USB plug on the ESP32
    a1 = parts["A1"]
    p1, p22 = pad_xy(a1, "1"), pad_xy(a1, "22")
    xs = [mm(pad.GetPosition().x) for pad in a1.Pads()]
    row = math.hypot(p22[0] - p1[0], p22[1] - p1[1])
    vx, vy = (p22[0] - p1[0]) / row, (p22[1] - p1[1]) / row
    if abs(vx) > 1e-6:
        raise SystemExit("A1 is not vertical: check_mechanical.py only handles the ESP32 with its long side along Y")
    end = p22[1] + vy * params.dim("ESP_BOARD_BELOW_PIN22")
    far = end + vy * params.dim("USB_PLUG_LENGTH")
    usb = (min(xs) - 1.5, min(end, far), max(xs) + 1.5, max(end, far))

    ok = True
    print(f"display: centre ({centre[0] - 100:.1f}, {centre[1] - 60:.1f}) mm from the board corner, "
          f"diameter {2 * radius:.0f} mm, underside {params.dim('LCD_SEAT_HEIGHT'):.0f} mm above the board")
    hits = sorted((circle_box_gap(centre[0], centre[1], radius, box), ref) for ref, box in tall.items() if ref != "J6")
    for gap, ref in hits:
        if gap < MARGIN:
            ok = False
            print(f"  COLLISION: display over tall part {ref} (gap {gap:.1f} mm)")
    print(f"  nearest tall part: {hits[0][1]} at {hits[0][0]:.1f} mm")
    wrong = sorted(ref for ref, box in tall.items() if ref != "J6" and circle_box_gap(other[0], other[1], radius, box) < MARGIN)
    print(f"  if the display lies on the OTHER side of its header it would cover: {', '.join(wrong) if wrong else 'nothing tall'}")

    print(f"USB plug: {usb[2] - usb[0]:.1f} x {usb[3] - usb[1]:.1f} mm from the ESP32 edge, "
          f"underside {params.dim('USB_PLUG_UNDERSIDE'):.0f} mm above the board")
    hits = sorted((box_box_gap(usb, box), ref) for ref, box in tall.items() if ref != "A1")
    for gap, ref in hits:
        if gap < MARGIN:
            ok = False
            print(f"  COLLISION: USB plug over tall part {ref} (gap {gap:.1f} mm)")
    print(f"  nearest tall part: {hits[0][1]} at {hits[0][0]:.1f} mm")
    gap = circle_box_gap(centre[0], centre[1], radius, usb)
    print(f"  gap between display and USB plug: {gap:.1f} mm")
    if gap < MARGIN:
        ok = False
        print("  COLLISION: display and USB plug")

    # drawings for the assembly sheet
    steps = 72
    ring = [(centre[0] + radius * math.cos(2 * math.pi * k / steps), centre[1] + radius * math.sin(2 * math.pi * k / steps))
            for k in range(steps + 1)]
    for a, b in zip(ring, ring[1:]):
        add_line(board, layer, a, b)
    add_text(board, layer, f"LCD GC9A01 d{2 * radius:.0f} ({params.DOAN})", centre[0], centre[1])
    corners = [(usb[0], usb[1]), (usb[2], usb[1]), (usb[2], usb[3]), (usb[0], usb[3]), (usb[0], usb[1])]
    for a, b in zip(corners, corners[1:]):
        add_line(board, layer, a, b)
    add_text(board, layer, f"USB PLUG + CABLE ({params.DOAN})", (usb[0] + usb[2]) / 2, (usb[1] + usb[3]) / 2 + 6)
    pcbnew.SaveBoard(path, board)
    print("MECHANICAL OK" if ok else "MECHANICAL FAILED")
    sys.stdout.flush()
    os._exit(0 if ok else 1)


if __name__ == "__main__":
    main()
