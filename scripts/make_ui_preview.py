"""Turns the screen pictures written by the firmware test into PNG files.

    set AQM_UI_OUT=<folder>   then   pio test -e native -f test_ui
    python scripts/make_ui_preview.py <folder> <output folder>

Each BMP is the 240 x 240 image the firmware would send to the panel. It is
enlarged, cut to the round shape of the display and saved as PNG; all
screens are also put side by side in one overview picture.
"""

import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

SCALE = 2
MARGIN = 24
BEZEL = (38, 40, 46)
PAPER = (255, 255, 255)


def round_screen(path):
    screen = Image.open(path).convert("RGB")
    size = screen.width * SCALE
    screen = screen.resize((size, size), Image.NEAREST)
    mask = Image.new("L", (size, size), 0)
    ImageDraw.Draw(mask).ellipse((0, 0, size - 1, size - 1), fill=255)
    tile = Image.new("RGB", (size + 2 * MARGIN, size + 2 * MARGIN), PAPER)
    ImageDraw.Draw(tile).ellipse((MARGIN - 10, MARGIN - 10, MARGIN + size + 9, MARGIN + size + 9), fill=BEZEL)
    tile.paste(screen, (MARGIN, MARGIN), mask)
    return tile


def main():
    source, target = Path(sys.argv[1]), Path(sys.argv[2])
    target.mkdir(parents=True, exist_ok=True)
    files = sorted(source.glob("*.bmp"))
    if not files:
        raise SystemExit(f"no BMP files in {source}")
    tiles = []
    for file in files:
        tile = round_screen(file)
        tile.save(target / (file.stem + ".png"))
        tiles.append((file.stem, tile))

    columns = 4
    rows = (len(tiles) + columns - 1) // columns
    width, height = tiles[0][1].size
    caption = 28
    sheet = Image.new("RGB", (columns * width, rows * (height + caption)), PAPER)
    draw = ImageDraw.Draw(sheet)
    font = ImageFont.load_default()
    for index, (name, tile) in enumerate(tiles):
        x = (index % columns) * width
        y = (index // columns) * (height + caption)
        sheet.paste(tile, (x, y))
        draw.text((x + MARGIN, y + height), name, fill=(0, 0, 0), font=font)
    sheet.save(target / "tong_hop.png")
    print(f"{len(tiles)} screens written to {target}")


if __name__ == "__main__":
    main()
