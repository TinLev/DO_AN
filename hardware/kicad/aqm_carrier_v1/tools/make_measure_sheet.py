"""Writes the part-measurement sheet (phieu_do_linh_kien.md) from params.py.

    python tools/make_measure_sheet.py

The sheet lists every assumption with its status. Fill in the "Đo được"
column by hand on a printout; then put the measured values into params.py
and set their status to DA_DO.
"""

from pathlib import Path

import params

OUT = Path(__file__).resolve().parent.parent / "phieu_do_linh_kien.md"


def main():
    statuses = params.all_statuses()
    guessed = sum(1 for s in statuses if s == params.DOAN)
    lines = [
        f"# Phiếu đo linh kiện – bo mạch đế aqm_carrier ({params.BOARD_STAGE})",
        "",
        f"**{params.BOARD_STAGE}.** File này sinh ra từ `tools/params.py`; đừng sửa tay, hãy sửa "
        "`params.py` rồi chạy `rebuild.ps1`.",
        "",
        f"Trạng thái: {guessed}/{len(statuses)} mục còn là **{params.DOAN}**. Bản vẽ đang dùng "
        "nguyên các giá trị dưới đây như thể đã đo. Không đặt làm bo khi còn mục "
        f"{params.DOAN} mà chưa đối chiếu với linh kiện thật.",
        "",
        "## 1. Kích thước",
        "",
        "| Tham số | Mô tả | Bản vẽ dùng (mm) | Trạng thái | Đo được (mm) |",
        "|---|---|---|---|---|",
    ]
    for key, (value, status, text) in params.DIMENSIONS.items():
        lines.append(f"| `{key}` | {text} | {value} | {status} | |")
    lines += [
        "",
        "## 2. Thứ tự chân",
        "",
        "Đọc theo chữ in trên mô-đun, từ chân 1 của hàng chân trên bo (ô vuông).",
        "",
        "| Ký hiệu | Linh kiện | Bản vẽ dùng (chân 1 → n) | Trạng thái | Thứ tự thật |",
        "|---|---|---|---|---|",
    ]
    for ref, (part, status, pins) in params.MODULES.items():
        order = " · ".join(label for label, _ in pins)
        lines.append(f"| {ref} | {part} | {order} | {status} | |")
    lines += [
        f"| A1 hàng trái | ESP32-S3-DevKitC-1, chân 1 ở đầu ăng-ten | {' · '.join(params.ESP_LEFT)} "
        f"| {params.ESP_STATUS} | |",
        f"| A1 hàng phải | từ đầu ăng-ten xuống | {' · '.join(params.ESP_RIGHT)} "
        f"| {params.ESP_STATUS} | |",
        "",
        "## 3. Kiểm tra điện trên linh kiện (không nằm trong params.py)",
        "",
        "| Việc | Vì sao | Kết quả |",
        "|---|---|---|",
        "| Đầu ra mạch hạ áp khi chưa nối tải | Phải là 4,9–5,1 V trước khi nối vào bất cứ thứ gì | |",
        "| MKE-S17 có điện trở kéo SDA, SCL lên VCC không | Nếu có và cấp 5 V thì chân ESP32 nhận 5 V; "
        "khi đó đặt JP1 về 3,3 V | |",
        "| Mô-đun relay có kích được bằng 3,3 V không | Nếu không thì cần thêm transistor, "
        "bản v1 chưa có | |",
        "| Mức tín hiệu SDA, SCL của APM2000 | Datasheet không ghi; không được vượt 3,3 V | |",
        "",
    ]
    OUT.write_text("\n".join(lines), encoding="utf-8")
    print(f"wrote {OUT.name}: {guessed}/{len(statuses)} entries still {params.DOAN}")


if __name__ == "__main__":
    main()
