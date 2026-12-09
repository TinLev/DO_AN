"""Brings the project-specific footprints on the board in line with the
library generated from params.py ("Update Footprints from Library", scripted).

    D:\\KiCad\\bin\\python.exe tools\\update_footprints.py aqm_carrier_v2.kicad_pcb
    D:\\KiCad\\bin\\python.exe tools\\update_footprints.py aqm_carrier_v2.kicad_pcb --check

Without --check: every footprint of the library "aqm_carrier" whose pads or
drawings differ from the library file is replaced (same position, rotation,
reference, value, schematic link and pad nets). Prints one line per footprint.
With --check: changes nothing, exit code 1 when a footprint differs.

The old footprint is not removed through the pcbnew API (that corrupts the
Python session): the new one is added, the board is saved, and the old block
is then cut out of the file text by its uuid.
"""

import os
import sys
from pathlib import Path

import pcbnew

LIBRARY = "aqm_carrier"
LIB_DIR = Path(__file__).resolve().parent.parent / "lib" / f"{LIBRARY}.pretty"


def shape_of(pad):
    try:
        return pad.GetShape(pcbnew.F_Cu)
    except TypeError:
        return pad.GetShape()


def size_of(pad):
    try:
        s = pad.GetSize(pcbnew.F_Cu)
    except TypeError:
        s = pad.GetSize()
    return s.x, s.y


def signature(fp):
    """Geometry of a footprint in its own coordinates (independent of where
    and at which angle it sits on the board)."""
    pads = []
    for pad in fp.Pads():
        pos = pad.GetFPRelativePosition()
        drill = pad.GetDrillSize()
        pads.append((pad.GetNumber(), pos.x, pos.y, size_of(pad), drill.x, drill.y, int(shape_of(pad))))
    drawings = {}
    for item in fp.GraphicalItems():
        key = (item.GetClass(), item.GetLayer())
        drawings[key] = drawings.get(key, 0) + 1
    texts = sorted(item.GetText() for item in fp.GraphicalItems() if hasattr(item, "GetText"))
    return sorted(pads), sorted(drawings.items()), texts


def cut_footprint(text, uuid):
    """File text without the top-level (footprint ...) block that owns uuid."""
    marker = f'(uuid "{uuid}")'
    at = text.find(marker)
    while at >= 0:
        start = text.rfind("\n\t(footprint ", 0, at)
        # the uuid must be the footprint's own (first uuid after its header)
        if start >= 0 and text.find("(uuid ", start) == at:
            depth, i, in_string = 0, start + 2, False
            while True:
                c = text[i]
                if in_string:
                    if c == "\\":
                        i += 1
                    elif c == '"':
                        in_string = False
                elif c == '"':
                    in_string = True
                elif c == "(":
                    depth += 1
                elif c == ")":
                    depth -= 1
                    if depth == 0:
                        return text[:start] + text[i + 1:]
                i += 1
        at = text.find(marker, at + 1)
    raise SystemExit(f"cannot find the old footprint {uuid} in the board file")


def main():
    path = sys.argv[1]
    check_only = "--check" in sys.argv
    board = pcbnew.LoadBoard(path)
    stale = []
    for fp in board.GetFootprints():
        fpid = fp.GetFPID()
        if str(fpid.GetLibNickname()) != LIBRARY:
            continue
        name = str(fpid.GetLibItemName())
        fresh = pcbnew.FootprintLoad(str(LIB_DIR), name)
        if fresh is None:
            raise SystemExit(f"{fp.GetReference()}: {name} is not in {LIB_DIR}")
        same = signature(fp) == signature(fresh)
        print(f"{fp.GetReference()} {name}: {'up to date' if same else 'DIFFERS from the library'}")
        if not same:
            stale.append((fp, fresh))
    if check_only:
        sys.stdout.flush()
        os._exit(1 if stale else 0)
    if not stale:
        sys.stdout.flush()
        os._exit(0)

    old_ids = []
    for old, new in stale:
        nets = {pad.GetNumber(): pad.GetNet() for pad in old.Pads()}
        new.SetFPID(old.GetFPID())
        new.SetReference(old.GetReference())
        new.SetValue(old.GetValue())
        new.SetPath(old.GetPath())
        for getter, setter in (("GetSheetname", "SetSheetname"), ("GetSheetfile", "SetSheetfile"),
                               ("GetAttributes", "SetAttributes")):
            if hasattr(old, getter) and hasattr(new, setter):
                getattr(new, setter)(getattr(old, getter)())
        # schematic fields (Description, Datasheet, ...) so that the parity
        # check finds the same texts as before
        for field_name, field_text in dict(old.GetFieldsText()).items():
            if field_name in ("Reference", "Value", "Footprint"):
                continue
            if new.HasField(field_name):
                new.GetField(field_name).SetText(field_text)
            else:
                new.SetField(field_name, field_text)
                new.GetField(field_name).SetVisible(False)
        new.SetPosition(old.GetPosition())
        new.SetOrientation(old.GetOrientation())
        for pad in new.Pads():
            net = nets.get(pad.GetNumber())
            if net is not None:
                pad.SetNet(net)
        board.Add(new)
        old_ids.append(old.m_Uuid.AsString())
        print(f"{old.GetReference()}: replaced with the library version")
    pcbnew.SaveBoard(path, board)
    with open(path, encoding="utf-8") as handle:
        text = handle.read()
    for uuid in old_ids:
        text = cut_footprint(text, uuid)
    with open(path, "w", encoding="utf-8", newline="\n") as handle:
        handle.write(text)
    print(f"updated {len(old_ids)} footprint(s)")
    sys.stdout.flush()
    os._exit(0)          # skip interpreter teardown of the half-owned objects


if __name__ == "__main__":
    main()
