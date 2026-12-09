"""Checks the netlist KiCad exports from the generated schematic against the
net table in generate_schematic.py.

    kicad-cli sch export netlist --format kicadsexpr -o aqm_carrier.net aqm_carrier.kicad_sch
    python check_netlist.py
"""

import re
import sys
from pathlib import Path

import generate_schematic as gen

text = Path(__file__).with_name("aqm_carrier.net").read_text("utf-8")
section = text[text.index("(nets"):]

exported: dict = {}
for block in re.split(r"\(net\s+\(code", section)[1:]:
    name = re.search(r'\(name\s+"([^"]*)"\)', block)[1].lstrip("/")
    nodes = re.findall(r'\(node\s+\(ref\s+"([^"]+)"\)\s+\(pin\s+"([^"]+)"\)', block)
    exported[name] = {f"{ref}.{pin}" for ref, pin in nodes}

symbols = {part.lib: gen.extract_symbol(part.lib) for part in gen.PARTS}
expected: dict = {}
for part in gen.PARTS:
    for number, name, *_ in gen.pins_of(symbols[part.lib]):
        net = part.nets.get(number, part.nets.get(name))
        if net is not gen.NC:
            expected.setdefault(net, set()).add(f"{part.ref}.{number}")

ok = True
for net in sorted(expected):
    got = exported.get(net, set())
    if got != expected[net]:
        ok = False
        print(f"MISMATCH {net}: missing {sorted(expected[net] - got)}, extra {sorted(got - expected[net])}")
    else:
        print(f"{net:14s} {len(got):2d} pins  {' '.join(sorted(got))}")
stray = [n for n in exported if n not in expected and not n.startswith("unconnected")]
if stray:
    ok = False
    print("nets not in the table:", stray)
single = [n for n, pins in expected.items() if len(pins) < 2]
if single:
    ok = False
    print("nets with a single pin:", single)
print("OK" if ok else "FAILED")
sys.exit(0 if ok else 1)
