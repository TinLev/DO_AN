"""Generates the carrier-board schematic for KiCad from a net table.

The schematic is the one specified in docs/hardware/carrier_board.md. Every
pin gets a global label carrying its net name, so there are no wires to
route: the drawing is a readable netlist that KiCad can check (ERC) and turn
into a board. Run it again after changing the table below:

    python generate_schematic.py

Symbols are copied from the KiCad installation into the schematic file.
"""

from __future__ import annotations

import re
import uuid
from dataclasses import dataclass, field
from pathlib import Path

KICAD_SYMBOLS = Path(r"D:\KiCad\share\kicad\symbols")
OUTPUT = Path(__file__).with_name("aqm_carrier.kicad_sch")
PROJECT = "aqm_carrier"
NC = None  # pin deliberately left unconnected

# ESP32-S3-DevKitC-1 headers, pin 1 at the antenna end. To be checked against
# the silkscreen of the actual (clone) board before the layout is started.
ESP_LEFT = ["3V3", "3V3", "RST", "4", "5", "6", "7", "15", "16", "17", "18", "8", "3", "46",
            "9", "10", "11", "12", "13", "14", "5V", "GND"]
ESP_RIGHT = ["GND", "43", "44", "1", "2", "42", "41", "40", "39", "38", "37", "36", "35", "0",
             "45", "48", "47", "21", "20", "19", "GND", "GND"]

GPIO_NETS = {
    "3V3": "+3V3", "5V": "+5V_ESP", "GND": "GND",
    "8": "I2C_SDA", "9": "I2C_SCL", "41": "I2C2_SDA", "42": "I2C2_SCL",
    "4": "FAN_PWM_GPIO", "5": "FAN_TACH", "6": "RELAY1", "7": "RELAY2",
    "10": "LCD_CS", "11": "LCD_MOSI", "12": "LCD_SCK", "14": "LCD_DC", "21": "LCD_RST",
    "47": "LCD_BL", "15": "BUZZER", "1": "BTN1", "2": "BTN2",
    "16": "PIR", "17": "UART_TX", "18": "UART_RX",
}


@dataclass
class Part:
    ref: str
    lib: str          # "Library:Symbol"
    value: str
    nets: dict        # pin number or pin name -> net name, or NC
    column: int
    footprint: str = ""
    position: tuple = field(default=(0.0, 0.0))


def header(nets: list) -> dict:
    return {str(i + 1): net for i, net in enumerate(nets)}


def conn(count: int) -> str:
    return f"Connector_Generic:Conn_01x{count:02d}"


PARTS = [
    # --- power -----------------------------------------------------------
    Part("J1", "Connector:Barrel_Jack", "DC 12V 5.5x2.1", {"1": "+12V_IN", "2": "GND"}, 0),
    Part("F1", "Device:Polyfuse", "2A", {"1": "+12V_IN", "2": "+12V_F"}, 0),
    Part("D1", "Device:D_Schottky", "1N5822", {"A": "+12V_F", "K": "+12V"}, 0),
    Part("C1", "Device:C_Polarized", "470u/25V", {"1": "+12V", "2": "GND"}, 0),
    Part("U1", conn(4), "TPS54560 module (IN+ IN- OUT+ OUT-)",
         header(["+12V", "GND", "+5V", "GND"]), 0),
    Part("C2", "Device:C_Polarized", "470u/10V", {"1": "+5V", "2": "GND"}, 0),
    Part("D2", "Device:D_Schottky", "1N5819", {"A": "+5V", "K": "+5V_ESP"}, 0),
    Part("TP1", conn(1), "TP 12V", {"1": "+12V"}, 0),
    Part("TP2", conn(1), "TP 5V", {"1": "+5V"}, 0),
    Part("TP3", conn(1), "TP 3V3", {"1": "+3V3"}, 0),
    Part("TP4", conn(1), "TP GND", {"1": "GND"}, 0),
    # --- controller ------------------------------------------------------
    Part("J20", conn(22), "ESP32-S3-DevKitC-1 left row",
         header([GPIO_NETS.get(name, NC) for name in ESP_LEFT]), 1),
    Part("J21", conn(22), "ESP32-S3-DevKitC-1 right row",
         header([GPIO_NETS.get(name, NC) for name in ESP_RIGHT]), 2),
    # --- sensors ---------------------------------------------------------
    Part("J2", conn(4), "STCC4 SEN0678 (3V3 GND SCL SDA)",
         header(["+3V3", "GND", "I2C_SCL", "I2C_SDA"]), 3),
    Part("J3", conn(4), "SHT30 (3V3 GND SCL SDA)",
         header(["+3V3", "GND", "I2C_SCL", "I2C_SDA"]), 3),
    Part("J4", conn(5), "APM2000 (5V GND SET SDA SCL)",
         header(["+5V", "GND", "GND", "I2C_SDA", "I2C_SCL"]), 3),
    Part("J5", conn(4), "AGS10 MKE-S17 (VCC GND SDA SCL)",
         header(["VOC_VCC", "GND", "I2C2_SDA", "I2C2_SCL"]), 3),
    Part("JP1", conn(3), "VOC supply 5V / 3V3", header(["+5V", "VOC_VCC", "+3V3"]), 3),
    Part("R4", "Device:R", "4k7", {"1": "+3V3", "2": "I2C_SDA"}, 3),
    Part("R5", "Device:R", "4k7", {"1": "+3V3", "2": "I2C_SCL"}, 3),
    Part("R6", "Device:R", "4k7", {"1": "+3V3", "2": "I2C2_SDA"}, 3),
    Part("R7", "Device:R", "4k7", {"1": "+3V3", "2": "I2C2_SCL"}, 3),
    # --- display, buzzer, buttons ---------------------------------------
    Part("J6", conn(8), "GC9A01 (VCC GND SCL SDA DC CS RST BL)",
         header(["+3V3", "GND", "LCD_SCK", "LCD_MOSI", "LCD_DC", "LCD_CS", "LCD_RST",
                 "LCD_BL"]), 4),
    Part("J9", conn(3), "Buzzer MKE-M03 (5V GND SIG)", header(["+5V", "GND", "BUZZER"]), 4),
    Part("SW1", "Switch:SW_Push", "BTN1", {"1": "BTN1", "2": "GND"}, 4),
    Part("SW2", "Switch:SW_Push", "BTN2", {"1": "BTN2", "2": "GND"}, 4),
    Part("J10", conn(3), "PIR spare (3V3 GND OUT)", header(["+3V3", "GND", "PIR"]), 4),
    Part("J11", conn(4), "UART spare (3V3 GND TX RX)",
         header(["+3V3", "GND", "UART_TX", "UART_RX"]), 4),
    # --- actuators -------------------------------------------------------
    Part("J7", conn(4), "Fan 12V 4-pin (GND 12V TACH PWM)",
         header(["GND", "+12V", "FAN_TACH", "FAN_PWM"]), 5),
    Part("Q1", "Device:Q_NPN", "2N2222", {"B": "FAN_PWM_B", "C": "FAN_PWM", "E": "GND"}, 5),
    Part("R1", "Device:R", "1k", {"1": "FAN_PWM_GPIO", "2": "FAN_PWM_B"}, 5),
    Part("R2", "Device:R", "10k", {"1": "+3V3", "2": "FAN_TACH"}, 5),
    Part("R3", "Device:R", "10k", {"1": "FAN_PWM_B", "2": "GND"}, 5),
    Part("J8", conn(4), "Relay module (5V GND IN1 IN2)",
         header(["+5V", "GND", "RELAY1", "RELAY2"]), 5),
]

_PIN = re.compile(
    r'\(pin\s+\S+\s+\S+\s*\(at\s+(\S+)\s+(\S+)\s+(\S+)\)\s*\(length\s+\S+\)'
    r'.*?\(name\s+"([^"]*)".*?\(number\s+"([^"]*)"',
    re.DOTALL,
)
_library_cache: dict = {}


def uid() -> str:
    return str(uuid.uuid4())


def extract_symbol(lib_id: str) -> str:
    """The text of one symbol definition, renamed for embedding."""
    library, name = lib_id.split(":")
    if library not in _library_cache:
        _library_cache[library] = (KICAD_SYMBOLS / f"{library}.kicad_sym").read_text("utf-8")
    text = _library_cache[library]
    start = text.find(f'(symbol "{name}"')
    if start < 0:
        raise SystemExit(f"symbol {lib_id} not found")
    depth = 0
    in_string = False
    for i in range(start, len(text)):
        c = text[i]
        if c == '"' and text[i - 1] != "\\":
            in_string = not in_string
        elif not in_string:
            if c == "(":
                depth += 1
            elif c == ")":
                depth -= 1
                if depth == 0:
                    body = text[start:i + 1]
                    break
    if "(extends" in body:
        raise SystemExit(f"symbol {lib_id} is derived from another one; pick the base symbol")
    return body.replace(f'(symbol "{name}"', f'(symbol "{lib_id}"', 1)


def pins_of(symbol_text: str) -> list:
    """[(number, name, x, y, angle)] in symbol coordinates (y up)."""
    return [(m[5], m[4], float(m[1]), float(m[2]), int(float(m[3])))
            for m in _PIN.finditer(symbol_text)]


def snap(value: float) -> float:
    return round(round(value / 1.27) * 1.27, 4)


def place(parts: list, symbols: dict) -> None:
    """Stack the parts of each column from the top of the sheet."""
    next_y: dict = {}
    for part in parts:
        ys = [p[3] for p in pins_of(symbols[part.lib])]
        top, bottom = max(ys), min(ys)
        y = next_y.get(part.column, 30.48) + top + 10.16
        part.position = (snap(40.64 + 66.04 * part.column), snap(y))
        next_y[part.column] = y - bottom + 7.62


def label_angle(pin_angle: int) -> tuple:
    # The pin's own angle points from its free end towards the body; the
    # label goes on the opposite side.
    return {0: (180, "right"), 180: (0, "left"), 90: (270, "right"), 270: (90, "left")}[pin_angle]


def build() -> str:
    symbols = {lib: extract_symbol(lib) for lib in sorted({p.lib for p in PARTS})}
    place(PARTS, symbols)
    root = uid()
    out = [
        "(kicad_sch",
        "\t(version 20250114)",
        '\t(generator "aqm_generate_schematic")',
        '\t(generator_version "1.0")',
        f'\t(uuid "{root}")',
        '\t(paper "A2")',
        "\t(title_block",
        '\t\t(title "Indoor air quality monitor - carrier board")',
        '\t\t(rev "0.1 draft")',
        '\t\t(comment 1 "Generated by generate_schematic.py; edit the table there")',
        "\t)",
        "\t(lib_symbols",
    ]
    out += ["\t\t" + text for text in symbols.values()]
    out.append("\t)")

    font = "(effects (font (size 1.27 1.27)))"
    for part in PARTS:
        x, y = part.position
        pins = pins_of(symbols[part.lib])
        used = set()
        for number, name, px, py, angle in pins:
            key = number if number in part.nets else name if name in part.nets else None
            if key is None:
                raise SystemExit(f"{part.ref}: no net given for pin {number} ({name})")
            used.add(key)
            net = part.nets[key]
            at_x, at_y = snap(x + px), snap(y - py)
            if net is NC:
                out.append(f'\t(no_connect (at {at_x} {at_y}) (uuid "{uid()}"))')
                continue
            rotation, justify = label_angle(angle)
            out.append(
                f'\t(global_label "{net}" (shape passive) (at {at_x} {at_y} {rotation})\n'
                f'\t\t(effects (font (size 1.27 1.27)) (justify {justify}))\n'
                f'\t\t(uuid "{uid()}")\n\t)'
            )
        unknown = set(part.nets) - used
        if unknown:
            raise SystemExit(f"{part.ref}: the symbol has no pin {sorted(unknown)}")

        top = y - max(p[3] for p in pins)
        out.append(
            f'\t(symbol (lib_id "{part.lib}") (at {x} {y} 0) (unit 1)\n'
            "\t\t(exclude_from_sim no) (in_bom yes) (on_board yes) (dnp no)\n"
            f'\t\t(uuid "{uid()}")\n'
            f'\t\t(property "Reference" "{part.ref}" (at {x} {snap(top - 6.35)} 0) {font})\n'
            f'\t\t(property "Value" "{part.value}" (at {x} {snap(top - 3.81)} 0) {font})\n'
            f'\t\t(property "Footprint" "{part.footprint}" (at {x} {y} 0)\n'
            "\t\t\t(effects (font (size 1.27 1.27)) (hide yes)))\n"
            f'\t\t(property "Datasheet" "" (at {x} {y} 0)\n'
            "\t\t\t(effects (font (size 1.27 1.27)) (hide yes)))\n"
            + "".join(f'\t\t(pin "{number}" (uuid "{uid()}"))\n' for number, *_ in pins)
            + f'\t\t(instances (project "{PROJECT}" (path "/{root}" '
              f'(reference "{part.ref}") (unit 1))))\n\t)'
        )

    out += [
        '\t(sheet_instances (path "/" (page "1")))',
        "\t(embedded_fonts no)",
        ")",
        "",
    ]
    return "\n".join(out)


if __name__ == "__main__":
    OUTPUT.write_text(build(), encoding="utf-8")
    print(f"wrote {OUTPUT} with {len(PARTS)} parts")
