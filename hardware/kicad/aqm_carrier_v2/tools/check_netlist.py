"""Compares a netlist exported by KiCad with the wiring table of
docs/hardware/carrier_board.md (section 2).

    kicad-cli sch export netlist --format kicadsexpr -o output/aqm_carrier_v2.net aqm_carrier_v2.kicad_sch
    python tools/check_netlist.py output/aqm_carrier_v2.net
    D:\\KiCad\\bin\\python.exe tools/check_netlist.py --board aqm_carrier_v2.kicad_pcb

The expected netlist is built from two sources:
  * params.py : pin order of the ESP32 and of every plug-in part (assumptions)
  * FIXED below: the discrete parts, whose pins do not depend on a module
so a pin order changed in params.py but not in the schematic is reported here.
"""

import re
import sys
from pathlib import Path

import params

# GPIO name printed on the ESP32 board -> net of the wiring table
ESP_NETS = {
    "3V3": "+3V3", "5V": "+5V_ESP", "GND": "GND",
    "8": "I2C_SDA", "9": "I2C_SCL", "41": "I2C2_SDA", "42": "I2C2_SCL",
    "4": "FAN_PWM_GPIO", "5": "FAN_TACH", "6": "RELAY1", "7": "RELAY2",
    "10": "LCD_CS", "11": "LCD_MOSI", "12": "LCD_SCK", "14": "LCD_DC", "21": "LCD_RST",
    "47": "LCD_BL", "15": "BUZZER", "1": "BTN1", "2": "BTN2",
    "16": "PIR", "17": "UART_TX", "18": "UART_RX",
}
# Discrete parts. D_Schottky: pin 1 = K, pin 2 = A. C_Polarized: pin 1 = +.
FIXED = {
    "+12V_IN": "J1.1 F1.1",
    "+12V_F": "F1.2 D1.2",
    "+12V": "D1.1 C1.1 TP1.1",
    "+5V": "C2.1 D2.2 TP2.1",
    "+5V_ESP": "D2.1",
    "+3V3": "R2.1 R4.1 R5.1 R6.1 R7.1 TP3.1",
    "GND": "J1.2 C1.2 C2.2 R3.2 SW1.2 SW2.2 TP4.1",
    "I2C_SDA": "R4.2", "I2C_SCL": "R5.2", "I2C2_SDA": "R6.2", "I2C2_SCL": "R7.2",
    "FAN_PWM_GPIO": "R1.1", "FAN_PWM_B": "R1.2 R3.1", "FAN_TACH": "R2.2",
    "BTN1": "SW1.1", "BTN2": "SW2.1",
}
FIXED_UNCONNECTED = ["J1.3"]


def expected():
    nets = {net: set(pins.split()) for net, pins in FIXED.items()}
    loose = set(FIXED_UNCONNECTED)
    names = list(enumerate(params.ESP_LEFT, 1)) + [(44 - i, n) for i, n in enumerate(params.ESP_RIGHT)]
    for number, name in names:
        net = ESP_NETS.get(name)
        if net:
            nets.setdefault(net, set()).add(f"A1.{number}")
        else:
            loose.add(f"A1.{number}")
    for ref, (_, _, pins) in params.MODULES.items():
        for number, (_, net) in enumerate(pins, 1):
            nets.setdefault(net, set()).add(f"{ref}.{number}")
    return nets, loose


def from_schematic_netlist(path: Path) -> dict:
    text = path.read_text("utf-8")
    section = text[text.index("(nets"):]
    nets: dict = {}
    for block in re.split(r"\(net\s+\(code", section)[1:]:
        name = re.search(r'\(name\s+"([^"]*)"\)', block)[1].lstrip("/")
        nodes = re.findall(r'\(node\s+\(ref\s+"([^"]+)"\)\s+\(pin\s+"([^"]+)"\)', block)
        nets[name] = {f"{ref}.{pin}" for ref, pin in nodes}
    return nets


def from_board(path: Path) -> dict:
    import pcbnew
    board = pcbnew.LoadBoard(str(path))
    nets: dict = {}
    for fp in board.GetFootprints():
        for pad in fp.Pads():
            if pad.GetNumber():
                name = pad.GetNetname().lstrip("/") or f"unconnected-{fp.GetReference()}-{pad.GetNumber()}"
                nets.setdefault(name, set()).add(f"{fp.GetReference()}.{pad.GetNumber()}")
    return nets


def main() -> int:
    args = [a for a in sys.argv[1:] if a != "--board"]
    got = from_board(Path(args[0])) if "--board" in sys.argv else from_schematic_netlist(Path(args[0]))
    want_nets, want_loose = expected()
    ok = True
    pins = 0
    for net, want in want_nets.items():
        have = got.get(net, set())
        pins += len(want)
        if want != have:
            ok = False
            print(f"MISMATCH {net}: missing {sorted(want - have)}, extra {sorted(have - want)}")
    stray = sorted(n for n in got if n not in want_nets and not n.startswith("unconnected"))
    if stray:
        ok = False
        print("nets not in the table:", stray)
    loose = {p for n, ps in got.items() if n.startswith("unconnected") for p in ps}
    if loose != want_loose:
        ok = False
        print("unconnected-pin list differs:", sorted(loose ^ want_loose))
    refs = {p.split(".")[0] for ps in got.values() for p in ps}
    print(f"{len(want_nets)} nets expected, {len([n for n in got if n in want_nets])} found; "
          f"{pins} pins expected; {len(refs)} parts with pins")
    print("NETLIST OK" if ok else "NETLIST FAILED")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
