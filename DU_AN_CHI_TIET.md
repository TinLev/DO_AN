# Trạm giám sát chất lượng không khí — Tài liệu làm chung (chi tiết)

*Đồ án tốt nghiệp ESP32-S3. Cập nhật 22/11/2026. Hạn 25/12/2026.*

Tài liệu này dành cho người **cùng làm** dự án: bản đồ mã nguồn, cách build/nạp/test, quy trình đo và phân tích, trạng thái từng khối, việc còn mở, và các "bẫy" vận hành phải biết trước khi đụng vào. Bản ngắn để giới thiệu nhanh là `TONG_QUAN_DU_AN.md`.

---

## 0. Đọc gì trước

| File | Nội dung |
|---|---|
| `README.md` | Tổng quan, điểm vào |
| `docs/project_plan.md` | **Kế hoạch + tiến độ (nguồn chân lý về trạng thái)** |
| `docs/architecture/system_overview.md`, `firmware_tasks.md`, `data_flow.md` | Kiến trúc hệ thống, các task, luồng dữ liệu |
| `docs/interfaces/pin_assignment.md` | **Bảng phân chân ESP32-S3** (đọc trước khi nối dây) |
| `docs/interfaces/record_format.md`, `mqtt_topics.md` | Định dạng bản ghi, topic MQTT |
| `docs/logbook/2026-11.md` | Nhật ký làm việc + đo theo ngày |
| `docs/logbook/firmware_bringup.md` | Phiếu kiểm chứng khi nạp firmware |
| `docs/adr/000x-*.md` | Các quyết định kiến trúc (buffer flash, AWS IoT, gộp offline) |
| `thesis/manuscript/` | Báo cáo (các chương 00→05) |

## 1. Bản đồ thư mục

```
LVT_HTT/
├── firmware/        Mã ESP32-S3 (PlatformIO, Arduino/FreeRTOS)
├── analysis/python/ Gói aqm_forecast: đọc log, lọc, dự báo, đánh giá
├── analysis/matlab/ Script MATLAB gốc (đã port s02/s03 sang Python; giữ làm tham chiếu)
├── cloud/           Docker stack: broker, ingest, forecast, Grafana; cấu hình AWS
├── data/            raw/ (log thô từ thiết bị) · interim/ · processed/
├── hardware/        BOM, mạch in KiCad, vỏ hộp
├── scripts/         .bat/.py tiện ích (ghi log, chạy test, phân tích)
├── docs/            Kiến trúc, giao diện, ADR, nhật ký, kế hoạch
└── thesis/          Báo cáo
```

### firmware/
```
include/   app_config.h (mọi tham số: ngưỡng, hệ số lọc, chu kỳ, warm-up), board_pins.h, secrets.example.h
src/       main.cpp · app_tasks.cpp (VÒNG XỬ LÝ CHÍNH) · climate_control.cpp (3 vòng điều khiển)
lib/
  core/              kiểu dữ liệu đo, hằng số chung
  drivers/           STCC4 (CO2), SHT30, (AGS10, màn hình...) — giao tiếp cảm biến
  signal_processing/ slew_rate_limiter · kalman_filter · median_filter · iir_filter · fir_filter · ring_buffer
  forecasting/       co2_forecaster (độ trôi/AR/xu hướng/giữ nguyên) + hệ số AR
  alerting/          threshold_monitor (ngưỡng + vùng trễ) · buzzer sequencer
  control/           co2_controller (5 chế độ) · pi_controller · hysteresis_controller · fan_pwm
  storage/           offline_aggregator (gộp phút) · record_store (hàng đợi trên flash)
  connectivity/      wifi_manager · MQTT · telemetry_json
  hmi/               ui_pages · ui_controller · push_button (màn hình tròn + nút)
test/      11 bộ test native (Unity): test_signal_processing, test_forecasting, test_control,
           test_closed_loop, test_alerting, test_storage, test_record_store, test_telemetry_json,
           test_ui, test_replay; test/fakes = giả lập flash/NVS trong bộ nhớ
```

### analysis/python/src/aqm_forecast/
```
dataset.py       đọc log serial → lưới thời gian đều, nội suy khe ngắn
plot_log.py      log → data/interim/*_1s.csv, *_1min.csv, hình tổng quan
models.py        Persistence, LinearTrend, DriftPersistence (mặc định), AutoRegressive
lstm.py          LstmForecaster (tùy chọn, cần PyTorch)
evaluation.py    đánh giá cuốn chiếu, bảng sai số, chấm cảnh báo sớm
run_baselines.py so sánh các mô hình nền, bảng MAE/RMSE/kỹ năng
spike_filter.py  giới hạn tốc độ + Kalman trên số đo thô
noise_analysis.py đặc tính nhiễu (thay MATLAB s01)
filter_design.py  thiết kế 4 bộ lọc tuyến tính (thay s02)
filter_comparison.py so sánh 8 bộ lọc (thay s03)
ventilation.py   ước lượng số lần trao đổi không khí sau khi mở cửa/bật quạt
device_eval.py   chấm dự báo do CHÍNH thiết bị tính (dòng # forecast trong log)
eta_eval.py      chấm ước lượng "thời gian tới ngưỡng"
cross_session.py chấm chéo giữa các đêm
compare_nights.py chồng CO2 ban đêm các đêm để so điều kiện
export.py        xuất hệ số AR sang firmware (.h) và dịch vụ dự báo (.json)
replay_export.py xuất số đo thô để chạy lại qua mã firmware
control_sim.py   mô phỏng vòng kín các luật điều khiển
nightly.py       lấy log mới nhất → plot_log → run_baselines
synthetic.py     sinh log mô phỏng để thử chuỗi công cụ
features.py      (còn trống — chỗ để thêm đặc trưng cho mô hình)
```

### cloud/
```
docker-compose.local.yml   stack chạy trên laptop (dùng cái này để thử)
mosquitto/                 broker MQTT
ingest_service/            nhận bản tin, lưu không trùng lặp (có tests/)
forecast_service/          dự báo + cảnh báo phía máy chủ (có tests/)
grafana/provisioning/      dashboard dựng sẵn
common/aqm_cloud/          mã dùng chung
aws/                       DEPLOYMENT.md + IoT Core/DynamoDB/Lambda (ĐÃ HOÃN, chưa triển khai)
```

## 2. Môi trường & build

**Công cụ:** PlatformIO tại `D:\.platformio\penv\Scripts\platformio.exe`. Monitor 115200.

**Ba môi trường firmware (`platformio.ini`):**
| Env | Dùng cho |
|---|---|
| `esp32s3` | Bản thật, đọc cảm biến trên bus I2C |
| `esp32s3_sim` | Chạy toàn chuỗi trên dữ liệu sinh ra, không cần cảm biến (`-DAQM_USE_SIMULATOR`) |
| `native` | Kiểm thử trên máy tính (Unity) |

**Nạp firmware lên board:**
```powershell
cd D:\LVT_HTT\firmware
D:\.platformio\penv\Scripts\platformio.exe run -e esp32s3 -t upload
```

**⚠ Bẫy build trên máy này (bắt buộc làm đúng):**
- Trước khi build/test, đặt thư mục tạm: `$env:TEMP = "D:\LVT_HTT_build\tmp"; $env:TMP = $env:TEMP` (tạo trước nếu chưa có).
- **KHÔNG** đặt `PLATFORMIO_BUILD_DIR`.
- Test `native` cần trình biên dịch host trên PATH: `$env:Path = "D:\.platformio\packages\toolchain-gccmingw32\bin;" + $env:Path` (nếu không sẽ báo thiếu `g++`).

## 3. Chạy kiểm thử (213 ca, không cần board)

```powershell
# Tất cả cùng lúc:
cd D:\LVT_HTT ; scripts\chay_kiem_thu.bat

# Chỉ firmware (119 ca) — cần mingw trên PATH + TEMP như mục 2:
cd D:\LVT_HTT\firmware
D:\.platformio\penv\Scripts\platformio.exe test -e native            # tất cả
D:\.platformio\penv\Scripts\platformio.exe test -e native -f test_closed_loop   # một bộ

# Chỉ phân tích Python (68 ca):
cd D:\LVT_HTT\analysis\python
.\.venv\Scripts\python.exe -m unittest discover -s tests

# Chỉ đám mây (26 ca): chạy pytest trong ingest_service/ và forecast_service/
```

## 4. Luồng firmware (tóm tắt)

`app_tasks.cpp` chạy các task FreeRTOS. Task xử lý: nhận mẫu từ hàng đợi → **chặn NaN** → lọc (CO2: giới hạn tốc độ + Kalman; PM/VOC: trung vị + IIR) → **cửa sổ ấm máy** (120 s đầu sau khởi động: giữ cảnh báo "bình thường", không đưa vào dự báo, giữ điều khiển — chống báo động/điều khiển giả do số đo chưa ổn) → cảnh báo ngưỡng → dự báo → điều khiển quạt/relay → in log serial + gửi MQTT/lưu đệm.

Mọi tham số nằm ở `include/app_config.h`. Phân chân ở `include/board_pins.h` + `docs/interfaces/pin_assignment.md`.

## 5. Quy trình đo một đêm

1. Cắm sạc laptop vào điện; cấp nguồn board (xem bẫy ở mục 8). Đặt board xa laptop ≥1 m, xa người nằm 1,5–2 m, không nắng chiếu.
2. `cd D:\LVT_HTT ; scripts\ghi_log_dem.bat` — để nguyên cửa sổ cả đêm.
3. Ghi nhật ký: giờ bắt đầu/ngủ/dậy, số người, trạng thái cửa + điều hòa, sự kiện lạ.
4. Sáng: Ctrl+C dừng → log nằm ở `data\raw\`.

**Phân tích sáng hôm sau:**
```powershell
cd D:\LVT_HTT ; scripts\phan_tich_log_moi_nhat.bat
cd D:\LVT_HTT\analysis\python
.\.venv\Scripts\python.exe -m aqm_forecast.device_eval D:\LVT_HTT\data\raw\<log>.log
```

## 6. Trạng thái chi tiết (22/11)

- **Chạy trên board:** lấy mẫu 1 Hz (jitter 0 ms/24h), lọc, cảnh báo ngưỡng, dự báo trên thiết bị, TVOC, màn hình, còi, cửa sổ ấm máy (đã kiểm chứng phần cứng).
- **Mã xong, chưa chạy phần cứng:** 5 chế độ điều khiển CO2, vòng bụi/ẩm (quạt/relay chưa lắp); WiFi/MQTT/TLS, lưu đệm + gửi bù (chưa kiểm chứng T5–T9); Docker stack (chạy cục bộ được).
- **⚠ Có một bản vá chờ nạp:** cửa sổ ấm máy nay đã che cả vòng điều khiển (trước chỉ che cảnh báo + dự báo). Đã sửa `src/app_tasks.cpp` + có test (`test_warmup_holds_the_fan_off_until_the_sensor_is_trusted`, đã PASS), **nhưng chưa nạp lên board** — firmware đang chạy vẫn là bản cũ. Nạp sau đêm đo kế tiếp.
- **Số liệu thật:** 3 đêm đã phân tích (xem `TONG_QUAN_DU_AN.md` mục 5).
- **Phần cứng:** STCC4 + SHT30 chạy; BMP180 hỏng; APM2000 chưa nhận; AGS10/màn hình/quạt/relay chờ về. Mạch in V2 DRC 0 lỗi, chốt phần cứng 27/11.

## 7. Việc còn mở (có thể chia nhau)

- **Đo:** thêm nhiều đêm sạch (cần ≥7–10 trước 1/12), đổi kịch bản: đóng kín/mở cửa, 1/2 người.
- **Phần cứng:** lắp AGS10 + màn hình + quạt + relay lên breadboard, viết/thử driver, chạy `selftest`.
- **Firmware:** nạp bản vá warm-up điều khiển + kiểm chứng trên board; kiểm chứng lưu đệm/gửi bù/mất điện (T5–T9).
- **Phân tích:** chạy lại `cross_session` khi có thêm đêm; chọn siêu tham số LSTM; `features.py` còn trống.
- **Báo cáo:** điền số datasheet + trích dẫn (chương 2), thêm ảnh bố trí + kết quả đo (chương 3–5).

## 8. ⚠ Bẫy vận hành — đọc trước khi đụng máy

- **Đang ghi log thì KHÔNG mở COM3 và KHÔNG nạp firmware.** Mở cổng COM3 (kể cả bằng pyserial) làm board **tự reset** → hỏng đêm đo. Muốn nạp/đọc serial: dừng logger trước.
- **Cấp nguồn board ổn định:** đã từng bị reboot giữa đêm do gập laptop làm sụt áp USB. Giữ laptop cắm điện, không để ngủ, không gập (đã chỉnh sẵn Power Options: AC không ngủ + gập máy không làm gì). Nếu đo mà không cần đọc serial qua laptop thì cấp board bằng sạc riêng.
- **RAM máy thấp** (còn ~400–500 MB khi KiCad mở): chạy công cụ nặng (build firmware, Docker, KiCad) **lần lượt**, đừng song song.
- **MATLAB không cài** trên máy: dùng bản Python port (`filter_design`, `filter_comparison`, `noise_analysis`).
- **Chưa có Git** (chưa quản lý phiên bản): sao lưu bằng bản nén trong `D:\LVT_HTT_backup`. Đừng xóa các bản `.bak` và file nén sao lưu.
- Quy ước mã: `.clang-format` + `.editorconfig` (C++); test framework Unity (firmware), unittest/pytest (Python/cloud).

## 9. Nói thẳng về giới hạn (để không hiểu lầm kết quả)

- Trên số liệu hiện có, **lợi ích của "dự báo cho cảnh báo sớm" còn nhỏ** vì phòng tăng CO2 chậm (~2 ppm/phút) và số đo dao động như bước ngẫu nhiên (~16–35 ppm/phút). Hướng cải thiện: nhiều đêm hơn, tách chế độ, tầm dự báo dài hơn.
- Chưa có thiết bị chuẩn để biết dao động đó là của không khí hay cảm biến.
- Điều khiển chưa có số liệu thật (quạt chưa lắp) — hiện mới là mô phỏng + lý thuyết.
