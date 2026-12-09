"""Draws the block diagrams used in the report.

    D:\\LVT_HTT\\analysis\\python\\.venv\\Scripts\\python.exe make_diagrams.py

Writes PNG (for Word) and SVG next to this file. Edit the text and positions
here rather than retouching the images, so the diagrams stay in step with
the design.
"""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

OUT = Path(__file__).resolve().parent

INK = "#0b0b0b"
INK_SECONDARY = "#52514e"
LINE = "#898781"
SURFACE = "#ffffff"
FILL = {
    "sensor": "#e6f0fc",
    "mcu": "#fdeee6",
    "actuator": "#e4f5ee",
    "cloud": "#f1eefb",
    "user": "#f4f3ef",
    "power": "#fdf3d9",
    "store": "#f4f3ef",
}
EDGE = {
    "sensor": "#2a78d6",
    "mcu": "#eb6834",
    "actuator": "#1baf7a",
    "cloud": "#6250d6",
    "user": "#898781",
    "power": "#c98500",
    "store": "#898781",
}


def new_canvas(width: float, height: float):
    figure, axis = plt.subplots(figsize=(width, height))
    axis.set_xlim(0, width)
    axis.set_ylim(0, height)
    axis.axis("off")
    figure.patch.set_facecolor(SURFACE)
    return figure, axis


def box(axis, x, y, w, h, text, kind, size=9, weight="normal"):
    axis.add_patch(FancyBboxPatch(
        (x, y), w, h, boxstyle="round,pad=0,rounding_size=0.08",
        facecolor=FILL[kind], edgecolor=EDGE[kind], linewidth=1.2))
    axis.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=size,
              color=INK, fontweight=weight, linespacing=1.35)


def group(axis, x, y, w, h, title):
    axis.add_patch(FancyBboxPatch(
        (x, y), w, h, boxstyle="round,pad=0,rounding_size=0.12",
        facecolor="none", edgecolor=LINE, linewidth=1.0, linestyle=(0, (4, 3))))
    axis.text(x + 0.12, y + h - 0.12, title, ha="left", va="top", fontsize=9,
              color=INK_SECONDARY, fontweight="bold")


def arrow(axis, start, end, label=None, label_offset=(0.0, 0.12), both=False, size=8):
    axis.add_patch(FancyArrowPatch(
        start, end, arrowstyle="<|-|>" if both else "-|>", mutation_scale=11,
        color=LINE, linewidth=1.2, shrinkA=0, shrinkB=0))
    if label:
        mid = ((start[0] + end[0]) / 2 + label_offset[0], (start[1] + end[1]) / 2 + label_offset[1])
        axis.text(*mid, label, ha="center", va="center", fontsize=size, color=INK_SECONDARY)


def save(figure, name: str) -> None:
    for suffix in ("png", "svg"):
        figure.savefig(OUT / f"{name}.{suffix}", dpi=220, bbox_inches="tight", pad_inches=0.1)
    plt.close(figure)
    print(OUT / f"{name}.png")


def system_block_diagram() -> None:
    figure, axis = new_canvas(13.0, 8.2)

    # --- device ---------------------------------------------------------
    group(axis, 0.2, 2.9, 12.6, 5.1, "Thiết bị trong phòng")

    sensors = [
        "CO2\nSTCC4",
        "Nhiệt độ, độ ẩm\nSHT30",
        "Bụi PM\nAPM2000",
        "TVOC\nAGS10",
    ]
    sensor_y = [6.6, 5.7, 4.8, 3.5]
    for text, y in zip(sensors, sensor_y):
        box(axis, 0.5, y, 2.3, 0.58, text, "sensor", size=8)
    # The first three parts share the main bus; the AGS10 needs a slow bus of its own.
    axis.plot([3.25, 3.25], [5.09, 6.89], color=LINE, linewidth=1.2)
    for y in sensor_y[:3]:
        axis.plot([2.8, 3.25], [y + 0.29, y + 0.29], color=LINE, linewidth=1.2)
    arrow(axis, (3.25, 5.99), (4.5, 5.99), "I2C\n100 kHz", label_offset=(0.0, 0.3), both=True)
    arrow(axis, (2.8, 3.79), (4.5, 3.79), "I2C riêng\n15 kHz", label_offset=(0.0, 0.3), both=True)

    box(axis, 4.5, 3.1, 4.0, 4.3, "", "mcu")
    axis.text(6.5, 7.12, "ESP32-S3 (FreeRTOS)", ha="center", va="center", fontsize=10,
              fontweight="bold", color=INK)
    stages = [
        "Lấy mẫu chu kỳ 1 giây",
        "Lọc số: Kalman, trung vị, IIR",
        "Cảnh báo ngưỡng có vùng trễ",
        "Dự báo CO2 và cảnh báo sớm",
        "Điều khiển: hai vị trí, PI, theo dự báo",
        "Lưu đệm trên flash, gửi bù",
    ]
    for index, text in enumerate(stages):
        y = 6.38 - index * 0.6
        axis.add_patch(FancyBboxPatch(
            (4.72, y), 3.56, 0.46, boxstyle="round,pad=0,rounding_size=0.06",
            facecolor=SURFACE, edgecolor=EDGE["mcu"], linewidth=0.8))
        axis.text(6.5, y + 0.23, text, ha="center", va="center", fontsize=8, color=INK)

    outputs = [
        ("Quạt thông gió 12 V", "PWM"),
        ("Relay máy lọc không khí", ""),
        ("Relay thiết bị hút ẩm", ""),
        ("Màn hình tròn GC9A01", "SPI"),
        ("Còi, nút nhấn", ""),
    ]
    for index, (text, label) in enumerate(outputs):
        y = 6.75 - index * 0.8
        box(axis, 10.2, y, 2.35, 0.58, text, "actuator", size=8)
        arrow(axis, (8.5, y + 0.29), (10.2, y + 0.29), label or None,
              both=text.startswith("Còi"))

    box(axis, 10.2, 3.05, 2.35, 0.42, "Nguồn 12 V, hạ áp 5 V", "power", size=8)

    # --- cloud ----------------------------------------------------------
    group(axis, 0.2, 0.2, 9.6, 2.35, "Đám mây (AWS)")
    box(axis, 0.5, 1.2, 1.9, 0.7, "Broker MQTT\nAWS IoT Core", "cloud", size=8)
    box(axis, 2.95, 1.2, 1.9, 0.7, "Dịch vụ\nnhận dữ liệu", "cloud", size=8)
    box(axis, 5.4, 1.2, 1.9, 0.7, "Cơ sở dữ liệu\nPostgreSQL", "store", size=8)
    box(axis, 7.6, 1.45, 1.9, 0.62, "Giao diện Grafana", "cloud", size=8)
    box(axis, 7.6, 0.45, 1.9, 0.62, "Dự báo và cảnh báo", "cloud", size=8)
    arrow(axis, (2.4, 1.55), (2.95, 1.55))
    arrow(axis, (4.85, 1.55), (5.4, 1.55))
    arrow(axis, (7.3, 1.68), (7.6, 1.76))
    arrow(axis, (7.3, 1.42), (7.6, 0.86), both=True)

    box(axis, 10.5, 1.45, 2.2, 0.62, "Trình duyệt web", "user", size=8)
    box(axis, 10.5, 0.45, 2.2, 0.62, "Điện thoại (Telegram)", "user", size=8)
    arrow(axis, (9.5, 1.76), (10.5, 1.76))
    arrow(axis, (9.5, 0.76), (10.5, 0.76))

    axis.plot([5.6, 5.6, 1.45], [3.1, 2.72, 2.72], color=LINE, linewidth=1.2)
    arrow(axis, (1.45, 2.72), (1.45, 1.9))
    axis.text(5.75, 2.72, "WiFi, MQTT trên TLS: số liệu mỗi 5 giây, gửi bù, sự kiện", ha="left",
              va="center", fontsize=8, color=INK_SECONDARY,
              bbox={"facecolor": SURFACE, "edgecolor": "none", "pad": 1.5})

    save(figure, "hinh_2_1_so_do_khoi")


def firmware_task_diagram() -> None:
    figure, axis = new_canvas(15.2, 6.6)

    box(axis, 0.3, 4.55, 1.9, 0.9, "Cảm biến", "sensor")
    box(axis, 2.9, 4.4, 2.3, 1.2, "Tác vụ lấy mẫu\nưu tiên 3\nchu kỳ 1 giây", "mcu", weight="bold")
    arrow(axis, (2.2, 5.0), (2.9, 5.0))

    box(axis, 6.3, 3.3, 3.0, 2.9, "", "mcu")
    axis.text(7.8, 5.92, "Tác vụ xử lý, ưu tiên 2", ha="center", va="center", fontsize=9,
              fontweight="bold", color=INK)
    for index, text in enumerate(["Lọc số", "Giám sát ngưỡng", "Dự báo, cảnh báo sớm",
                                  "Điều khiển"]):
        y = 5.15 - index * 0.55
        axis.add_patch(FancyBboxPatch(
            (6.55, y), 2.5, 0.42, boxstyle="round,pad=0,rounding_size=0.06",
            facecolor=SURFACE, edgecolor=EDGE["mcu"], linewidth=0.8))
        axis.text(7.8, y + 0.21, text, ha="center", va="center", fontsize=8, color=INK)
    arrow(axis, (5.2, 5.0), (6.3, 5.0), "hàng đợi\nbản ghi đo", label_offset=(0.0, 0.33))

    box(axis, 10.4, 5.35, 2.3, 0.6, "Quạt, relay", "actuator")
    box(axis, 10.4, 4.1, 2.3, 1.0, "Tác vụ hiển thị\nưu tiên 1\nvẽ trang, đọc nút", "mcu", size=8,
        weight="bold")
    box(axis, 10.4, 3.25, 2.3, 0.6, "Log cổng nối tiếp", "user")
    arrow(axis, (9.3, 5.65), (10.4, 5.65))
    arrow(axis, (9.3, 4.6), (10.4, 4.6))
    arrow(axis, (9.3, 3.55), (10.4, 3.55))
    axis.text(9.85, 4.83, "mẫu\nmới nhất", ha="center", va="center", fontsize=7,
              color=INK_SECONDARY)
    box(axis, 13.3, 4.25, 1.7, 0.7, "Màn hình tròn,\nhai nút bấm", "actuator", size=8)
    arrow(axis, (12.7, 4.6), (13.3, 4.6), both=True)

    box(axis, 3.4, 0.9, 2.6, 1.2, "Tác vụ lưu trữ\nưu tiên 1\ngộp 60 mẫu khi mất mạng", "mcu",
        size=8, weight="bold")
    box(axis, 9.0, 0.9, 2.9, 1.2, "Tác vụ truyền thông\nưu tiên 1\nWiFi, đồng bộ giờ, MQTT", "mcu",
        size=8, weight="bold")
    box(axis, 6.5, 1.1, 2.0, 0.8, "Bộ đệm trên flash\n(LittleFS)", "store", size=8)

    axis.plot([7.0, 7.0, 4.7], [3.3, 2.75, 2.75], color=LINE, linewidth=1.2)
    arrow(axis, (4.7, 2.75), (4.7, 2.1))
    axis.text(5.75, 2.93, "hàng đợi mẫu", ha="center", va="center", fontsize=8,
              color=INK_SECONDARY)
    axis.plot([8.6, 8.6, 10.45], [3.3, 2.75, 2.75], color=LINE, linewidth=1.2)
    arrow(axis, (10.45, 2.75), (10.45, 2.1))
    axis.text(8.72, 2.93, "hàng đợi bản tin (mỗi 5 mẫu)", ha="left", va="center", fontsize=8,
              color=INK_SECONDARY)

    arrow(axis, (6.0, 1.5), (6.5, 1.5), "ghi", label_offset=(0.0, 0.15))
    arrow(axis, (8.5, 1.5), (9.0, 1.5), "đọc", label_offset=(0.0, 0.15))
    axis.text(7.5, 0.82, "dùng chung qua khóa loại trừ", ha="center", va="center", fontsize=8,
              color=INK_SECONDARY)

    box(axis, 12.1, 1.15, 0.75, 0.7, "Máy\nchủ", "cloud", size=8)
    arrow(axis, (11.9, 1.5), (12.1, 1.5))

    axis.plot([10.45, 10.45, 2.2, 2.2], [0.9, 0.38, 0.38, 2.75], color=LINE, linewidth=1.0,
              linestyle=(0, (4, 3)))
    axis.plot([2.2, 3.9], [2.75, 2.75], color=LINE, linewidth=1.0, linestyle=(0, (4, 3)))
    arrow(axis, (3.9, 2.75), (3.9, 2.1))
    axis.text(6.3, 0.2, "trạng thái liên kết (có mạng hay không)", ha="center", va="center",
              fontsize=8, color=INK_SECONDARY)

    save(figure, "hinh_2_2_tac_vu_firmware")


if __name__ == "__main__":
    plt.rcParams["font.family"] = "DejaVu Sans"
    system_block_diagram()
    firmware_task_diagram()
