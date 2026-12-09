"""Writes the silkscreen legends of the carrier board (re-runnable).

    D:\\KiCad\\bin\\python.exe tools\\silk_labels.py aqm_carrier_v2.kicad_pcb

Pin names come from params.py, so the board always prints the same pin order
that check_netlist.py verifies. Positions are in mm from the top-left corner
of the board.
"""

import sys

import pcbnew

import params

BOARD_X, BOARD_Y = 100.0, 60.0


def legend(ref):
    return f"{ref} {params.MODULES[ref][0]} {params.pin_text(ref)}"


def per_pin(ref, x, y_first, justify="right"):
    """One label per pin of a vertical header, beside the pin."""
    return [(label, x, y_first + 2.54 * n, 0, 0.8, justify)
            for n, (label, _) in enumerate(params.MODULES[ref][2])]


def reversed_pins(ref):
    """'8:BL 7:RST ... 1:VCC' for a header whose pin 1 is at the right end."""
    pins = list(enumerate(params.MODULES[ref][2], 1))
    return " ".join(f"{n}:{label}" for n, (label, _) in reversed(pins))


def name(ref):
    return f"{ref} {params.MODULES[ref][0]}"


# (text, x, y, angle, size[, justify]) -- keep the order: legends already on
# the board are updated in place by index
LABELS = [
    ("12V DC IN  CENTER(+)", 13.5, 6.3, 0, 0.8),
    ("12V", 41.275, 35.3, 0, 0.8),
    ("5V", 36.83, 60.0, 0, 0.8),
    ("3V3", 41.91, 6.7, 0, 0.8),
    ("GND", 34.29, 68.9, 0, 0.8),
    (legend("J7"), 18.2, 3.2, 0, 0.8),
    (name("J9"), 4.0, 38.1, 0, 0.8),
    (name("J8"), 4.0, 25.4, 0, 0.8),
    (name("J10"), 4.0, 48.26, 0, 0.8),
    (name("J11"), 4.0, 58.42, 0, 0.8),
    (reversed_pins("J6"), 21.5, 78.75, 0, 0.8),
    (legend("J4"), 79.5, 73.6, 0, 0.8),
    (name("J3"), 92.0, 7.5, 0, 0.8),
    (name("J2"), 92.0, 25.4, 0, 0.8),
    (name("J5"), 92.4, 53.4, 0, 0.8),
    (name("JP1"), 85.6, 53.4, 0, 0.8),
    ("SW1 BTN1", 85.6, 9.0, 0, 0.8),
    ("SW2 BTN2", 85.6, 17.5, 0, 0.8),
    (f"AQM CARRIER {params.BOARD_STAGE}", 57.15, 70.5, 0, 1.5),
    ("USB CABLE - KEEP CLEAR", 57.15, 76.8, 0, 0.8),
    *per_pin("J9", 5.5, 40.64, "left"),
    *per_pin("J10", 5.5, 50.8, "left"),
    *per_pin("J8", 5.5, 27.94, "left"),
    *per_pin("J11", 5.5, 60.96, "left"),
    *per_pin("J3", 92.3, 10.16),
    *per_pin("J2", 92.3, 27.94),
    *per_pin("J5", 92.3, 55.88),
    *per_pin("JP1", 84.7, 55.88),
    (name("J6"), 32.55, 76.2, 0, 0.8),
]
HIDE_REFERENCE = ["J2", "J3", "J4", "J5", "J6", "J7", "J8", "J9", "J10", "J11", "JP1",
                  "SW1", "SW2", "TP1", "TP2", "TP3", "TP4", "H1", "H2", "H3", "H4"]
# reference text moved to a free spot: ref -> (x, y)
MOVE_REFERENCE = {"Q1": (32.6, 12.065), "C1": (34.3, 35.8), "D1": (20.5, 18.9), "D2": (41.275, 75.0)}


def at(x, y):
    return pcbnew.VECTOR2I(pcbnew.FromMM(x + BOARD_X), pcbnew.FromMM(y + BOARD_Y))


def style(text, size):
    text.SetTextSize(pcbnew.VECTOR2I(pcbnew.FromMM(size), pcbnew.FromMM(size)))
    text.SetTextThickness(pcbnew.FromMM(max(0.12, round(size * 0.15, 2))))


def main():
    path = sys.argv[1]
    board = pcbnew.LoadBoard(path)
    # Existing legends are updated in place (in the order of LABELS): removing
    # items through this API crashes the Python wrapper. To drop a legend,
    # delete its gr_text in the PCB editor.
    existing = [item for item in board.GetDrawings()
                if isinstance(item, pcbnew.PCB_TEXT) and item.GetLayer() == pcbnew.F_SilkS]
    if len(existing) > len(LABELS):
        raise SystemExit(f"the board has {len(existing)} legends, LABELS only {len(LABELS)}: "
                         "delete the extra ones in the PCB editor")
    for index, label in enumerate(LABELS):
        value, x, y, angle, size = label[:5]
        justify = label[5] if len(label) > 5 else "center"
        fresh = index >= len(existing)
        text = pcbnew.PCB_TEXT(board) if fresh else existing[index]
        text.SetText(value)
        text.SetLayer(pcbnew.F_SilkS)
        text.SetPosition(at(x, y))
        text.SetTextAngle(pcbnew.EDA_ANGLE(angle, pcbnew.DEGREES_T))
        text.SetHorizJustify({"right": pcbnew.GR_TEXT_H_ALIGN_RIGHT, "left": pcbnew.GR_TEXT_H_ALIGN_LEFT}
                             .get(justify, pcbnew.GR_TEXT_H_ALIGN_CENTER))
        style(text, size)
        if fresh:
            board.Add(text)
    for fp in board.GetFootprints():
        ref = fp.GetReference()
        field = fp.Reference()
        if ref in HIDE_REFERENCE:
            field.SetVisible(False)
        elif ref in MOVE_REFERENCE:
            field.SetPosition(at(*MOVE_REFERENCE[ref]))
            field.SetTextAngle(pcbnew.EDA_ANGLE(0, pcbnew.DEGREES_T))
        elif ref.startswith("R"):
            pads = list(fp.Pads())
            x = sum(p.GetPosition().x for p in pads) // len(pads)
            y = sum(p.GetPosition().y for p in pads) // len(pads)
            field.SetPosition(pcbnew.VECTOR2I(int(x), int(y)))
            field.SetTextAngle(pcbnew.EDA_ANGLE(0, pcbnew.DEGREES_T))
            style(field, 0.8)
    pcbnew.SaveBoard(path, board)
    print(f"{len(LABELS)} labels written")


if __name__ == "__main__":
    main()
