# Phiếu kiểm chứng firmware trên thiết bị thật

Firmware viết từ 17/11 tới 20/11 mới chỉ được kiểm thử trên máy tính. Phiếu này là trình tự cho buổi nạp lần đầu: làm từng bước, ghi kết quả vào cột cuối. Dừng lại ở bước đầu tiên không đạt và ghi nguyên văn dòng log.

Thời gian: khoảng 1 giờ cho phần A–C (chỉ cần board và hai cảm biến đang có), thêm 1–2 giờ cho phần D khi có WiFi 2,4 GHz.

## Chuẩn bị

1. Dừng ghi log: nhấn Ctrl+C trong cửa sổ "Ghi log AQM". Cổng COM3 chỉ một chương trình dùng được.
2. Ghi lại giờ dừng vào `docs/logbook/2026-11.md`.
3. Mở PowerShell tại `D:\LVT_HTT\firmware` và chạy:

```
$env:TEMP = "D:\LVT_HTT_build\tmp"; $env:TMP = $env:TEMP
C:\Users\Admin\.platformio\penv\Scripts\pio.exe run -t upload
C:\Users\Admin\.platformio\penv\Scripts\pio.exe device monitor
```

Nếu muốn quay về firmware cũ: chưa có bản lưu file nhị phân của firmware cũ; mã nguồn hiện tại chạy được ở chế độ tương đương bằng cách đặt `kCo2ControlMode = Off` (đã là mặc định) và không tạo `secrets.h`.

## A. Khởi động (5 phút)

| Bước | Việc làm | Phải thấy | Kết quả |
|---|---|---|---|
| A1 | Mở monitor sau khi nạp | `# aqm-indoor firmware, build <ngày giờ hôm nay>` | |
| A2 | Đọc dòng bus I2C | `# i2c lines idle: sda=high scl=high` | |
| A3 | Đọc danh sách địa chỉ | `# i2c device at 0x44` (SHT30) và `0x64` (STCC4) | |
| A4 | Đọc dòng cảm biến | `# sensor stcc4 ok`, `# sensor sht30 ok`; `apm2000`, `bmp180`, `ags10` báo `missing` là đúng với phần cứng hiện có | |
| A5 | Đọc dòng điều khiển | `# control co2=off purifier=off humidity=off` | |
| A6 | Đọc dòng lưu trữ. Lần đầu có thể mất 10–30 giây vì bộ nhớ được định dạng | `# storage boot_id=1 pending=0` | |
| A7 | Đọc dòng mạng | `# network disabled: include/secrets.h not found` | |
| A8 | Đọc dòng tiêu đề | 16 cột, kết thúc bằng `tvoc_raw,tvoc_filt,voc_level` | |
| A9 | Thiết bị không tự khởi động lại trong 5 phút | Dòng `# aqm-indoor firmware` chỉ xuất hiện một lần | |

Nếu A6 báo `# storage unavailable`: thiết bị vẫn đo, chỉ mất chức năng lưu đệm. Ghi lại và làm tiếp.

## B. Đo và lọc (40 phút, phần lớn là chờ)

| Bước | Việc làm | Phải thấy | Kết quả |
|---|---|---|---|
| B0 | Hai phút đầu sau khi khởi động (cửa sổ ấm máy) | Dù `co2_raw`/`co2_filt` có cao, cột `co2_level` vẫn là `normal` và còi không kêu; đúng phút thứ 2 xuất hiện dòng `# co2 warm-up over at <ms> ms; alerts live`, sau đó mức báo động mới bám theo số đo | |
| B1 | Xem các dòng số liệu | Mỗi giây một dòng; `co2_raw` và `co2_filt` gần nhau; `pm25`, `press`, `tvoc` là `nan` | |
| B2 | Chờ dòng chẩn đoán đầu tiên (sau 60 giây) | `# health samples=60 max_jitter_ms=<nhỏ> dropped=0 free_heap=<số> link=down fan_rpm=0` | |
| B3 | Ghi lại `max_jitter_ms` và `free_heap` của 5 dòng chẩn đoán liên tiếp | `dropped` luôn 0; `free_heap` không giảm dần | |
| B4 | Thổi nhẹ vào cảm biến CO2 trong 5 giây | `co2_raw` vọt lên hàng nghìn; `co2_filt` chỉ tăng tối đa khoảng 1 ppm mỗi giây (khâu giới hạn tốc độ) | |
| B5 | Chờ tới phút thứ 35 sau khi khởi động | Xuất hiện dòng `# forecast co2 now=... p15=... p30=... limit=... eta_min=...` mỗi phút | |
| B6 | Ghi lại 3 dòng `# forecast` liên tiếp | `p15` và `p30` chỉ lệch `now` vài chục ppm (bộ dự báo độ trôi), không nhảy hàng trăm ppm | |

## C. Lệnh và ngõ ra (10 phút)

Gõ lệnh vào monitor rồi nhấn Enter. Chưa nối quạt, relay, còi, màn hình thì vẫn làm được: chỉ kiểm tra thiết bị không treo.

| Bước | Lệnh | Phải thấy | Kết quả |
|---|---|---|---|
| C1 | `abc` | `# unknown command; available: frc [ppm], page, mute, selftest` | |
| C2 | `page` | Không có dòng lỗi; số liệu vẫn chạy | |
| C3 | `mute` | Không có dòng lỗi | |
| C4 | `selftest` | `# selftest start`, ba dòng `# selftest fan ... rpm` (0 rpm khi chưa có quạt), hai dòng relay, dòng còi, dòng màn hình, `# selftest done`; mất khoảng 25 giây; sau đó số liệu chạy tiếp, `dropped` vẫn 0 | |
| C5 | Không gõ `frc` trong buổi này | Lệnh hiệu chuẩn chỉ dùng khi thiết bị đang ở không khí ngoài trời | |

Khi đã nối phần cứng, lặp lại C4 và ghi: tốc độ quạt ở 30, 60, 100 %; relay có kêu tách; còi có kêu đúng một tiếng (nếu còi kêu liên tục và im khi lẽ ra phải kêu, đổi `kBuzzerActiveLow` trong `include/app_config.h`); màn hình lần lượt hiện bốn trang.

## D. Mạng và lưu đệm (khi có WiFi 2,4 GHz)

Làm theo `cloud/README.md` để chạy broker trên laptop, tạo `include/secrets.h` từ `secrets.example.h` (phương án A), nạp lại.

| Bước | Việc làm | Phải thấy | Kết quả |
|---|---|---|---|
| D1 | Khởi động | `# wifi connected`, rồi `# link up` | |
| D2 | Xem bản tin trên broker (`mosquitto_sub -t "aqm/#" -v`) | Mỗi 5 giây một bản tin `aqm/<id>/telemetry` có `co2`, `co2_f`, `tvoc`, `level` | |
| D3 | Tắt WiFi của điểm phát 5 phút | `# link down`; sau đó mỗi phút một dòng `# stored aggregate pending=N`, N tăng dần | |
| D4 | Bật lại WiFi | `# link up`, các dòng `# backlog sent=... pending=...` tới khi `pending=0`; broker nhận đủ N bản tin `aqm/<id>/backlog` | |
| D5 | Lặp D3, rồi rút nguồn thiết bị khi `pending` đang khác 0, cắm lại | `# storage boot_id=<tăng 1> pending=<khác 0>`; khi có mạng thì gửi hết | |

## Sau buổi kiểm chứng

- Chạy lại ghi log qua đêm (`scripts\ghi_log_dem.bat`). Log của firmware mới có 16 cột và có dòng `# forecast`; công cụ phân tích đọc được cả hai định dạng.
- Sáng hôm sau chạy `scripts\phan_tich_log_moi_nhat.bat`, rồi `python -m aqm_forecast.device_eval <log>` để chấm dự báo do chính thiết bị tính.
- Chép kết quả của phiếu này vào bảng T1–T11 ở mục 3.2 của báo cáo.
