"""Writes the silkscreen legends of the carrier board (re-runnable).

    D:\\KiCad\\bin\\python.exe tools\\silk_labels.py aqm_carrier_v1.kicad_pcb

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


def per_pin(ref, x, y_first):
    """One right-aligned label per pin of a vertical header."""
    return [(label, x, y_first + 2.54 * n, 0, 0.8, "right")
            for n, (label, _) in enumerate(params.MODULES[ref][2])]


def name(ref):
    return f"{ref} {params.MODULES[ref][0]}"


# (text, x, y, angle, size[, justify]) -- keep the order: legends already on
# the board are updated in place by index
LABELS = [
    ("12V DC IN  CENTER(+)", 13.5, 6.3, 0, 0.8),
    ("12V", 41.91, 28.9, 0, 0.8),
    ("5V", 37.465, 63.9, 0, 0.8),
    ("3V3", 41.91, 6.7, 0, 0.8),
    ("GND", 12.7, 73.95, 0, 0.8),
    (legend("J7"), 18.2, 3.2, 0, 0.8),
    (name("J9"), 30.48, 35.9, 0, 0.8),
    (name("J8"), 38.3, 35.9, 0, 0.8),
    (name("J10"), 30.48, 46.0, 0, 0.8),
    (name("J11"), 38.1, 48.6, 0, 0.8),
    (legend("J6"), 29.2, 78.75, 0, 0.8),
    (legend("J4"), 79.0, 73.6, 0, 0.8),
    (name("J3"), 92.0, 7.5, 0, 0.8),
    (name("J2"), 92.0, 25.4, 0, 0.8),
    (name("J5"), 92.4, 53.4, 0, 0.8),
    (name("JP1"), 85.6, 53.4, 0, 0.8),
    ("SW1 BTN1", 85.6, 9.0, 0, 0.8),
    ("SW2 BTN2", 85.6, 17.5, 0, 0.8),
    (f"AQM CARRIER {params.BOARD_STAGE}", 57.15, 70.5, 0, 1.5),
    ("USB CABLE - KEEP CLEAR", 57.15, 76.8, 0, 0.8),
    *per_pin("J9", 28.8, 38.1),
    *per_pin("J10", 28.8, 48.26),
    *per_pin("J8", 36.4, 38.1),
    *per_pin("J11", 36.4, 50.8),
    *per_pin("J3", 92.3, 10.16),
    *per_pin("J2", 92.3, 27.94),
    *per_pin("J5", 92.3, 55.88),
    *per_pin("JP1", 84.7, 55.88),
]
HIDE_REFERENCE = ["J2", "J3", "J4", "J5", "J6", "J7", "J8", "J9", "J10", "J11", "JP1",
                  "SW1", "SW2", "TP1", "TP2", "TP3", "TP4", "H1", "H2", "H3", "H4"]
# reference text moved to a free spot: ref -> (x, y)
MOVE_REFERENCE = {"Q1": (32.6, 12.065), "C1": (27.9, 33.6), "D1": (20.5, 18.9), "D2": (41.275, 75.0)}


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
        text.SetHorizJustify(pcbnew.GR_TEXT_H_ALIGN_RIGHT if justify == "right"
                             else pcbnew.GR_TEXT_H_ALIGN_CENTER)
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
