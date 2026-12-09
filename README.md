# LVT_HTT

Hệ thống giám sát chất lượng không khí trong nhà: ESP32-S3, IoT, điện toán đám mây, lọc số và dự báo chuỗi thời gian phục vụ cảnh báo sớm.

## Trạng thái

| Phần | Trạng thái |
|---|---|
| Firmware: lấy mẫu, lọc số, cảnh báo ngưỡng, số liệu giả lập | Biên dịch được, chưa chạy thử trên board |
| Firmware: driver STCC4, APM2000, SHT30, BMP180 | Biên dịch được, chưa chạy với cảm biến thật |
| Firmware: lưu đệm trên flash, WiFi, đồng bộ giờ, MQTT, gửi bù | Biên dịch được, chưa chạy trên board |
| Firmware: ba vòng điều khiển (quạt PWM cho CO2, relay cho bụi và độ ẩm) | Biên dịch được, chưa chạy trên board, chưa có cơ cấu chấp hành |
| Firmware: dự báo CO2 trên thiết bị (xu hướng, AR), cảnh báo sớm, điều khiển theo dự báo | Biên dịch được, chưa chạy trên board; hệ số AR hiện lấy từ số liệu mô phỏng |
| Firmware: màn hình, LD2410, đồng hồ thực | Chưa làm |
| Phân tích Python: đọc log, mô hình nền, khung đánh giá, mô phỏng vòng kín | Chạy trên số liệu mô phỏng |
| Đám mây: dịch vụ nhận dữ liệu, dịch vụ dự báo và cảnh báo Telegram | Logic qua kiểm thử đơn vị; chưa chạy trong Docker |
| Đám mây: Docker Compose, PostgreSQL, dashboard Grafana | Đã viết, chưa chạy |
| MATLAB: phân tích nhiễu, thiết kế và so sánh bộ lọc | Đã viết, chưa chạy (máy chưa có MATLAB) |
| Đám mây, phân tích MATLAB/Python, phần cứng KiCad | Chưa làm |

## Việc hằng ngày

| Khi nào | Làm gì |
|---|---|
| Tối, trước khi ngủ | Cắm thiết bị vào máy tính, nhấp đúp `scripts\ghi_log_dem.bat` |
| Sáng | Nhấn Ctrl+C trong cửa sổ ghi log, rồi nhấp đúp `scripts\phan_tich_log_moi_nhat.bat` |

Log lưu ở `data\raw`, bảng số liệu ở `data\interim`, hình ở `analysis\python\figures`.

## Kiểm thử tự động

Nhấp đúp `scripts\chay_kiem_thu.bat`. Không cần thiết bị.

| Phần | Số kiểm thử | Kiểm tra gì |
|---|---|---|
| Firmware, chạy trên máy tính (`pio test -e native`) | 70 | Bộ lọc trung vị, FIR, IIR, Kalman; dự báo xu hướng và AR (đối chiếu với kết quả Python); chuỗi theo phút; cảnh báo sớm; bộ điều khiển hai vị trí và PI; giám sát ngưỡng; gộp số liệu; hàng đợi bền trên flash (với hệ thống file giả lập: khởi động lại, mất điện khi đang gửi, đầy bộ nhớ, ghi lỗi); định dạng bản tin JSON; mô phỏng vòng kín một đêm cho bốn chế độ điều khiển CO2 |
| Phân tích Python | 18 | Đọc log, mô hình, đánh giá cuốn chiếu, chấm điểm cảnh báo sớm, chấm điểm dự báo do thiết bị in ra |
| Dịch vụ đám mây | 21 | Đọc bản tin, chống trùng, dự báo, cảnh báo |

Phần firmware phụ thuộc phần cứng (driver cảm biến, hệ thống file LittleFS thật, WiFi, MQTT, quạt, relay) không nằm trong các kiểm thử này và phải thử trên thiết bị.

## Build firmware

```powershell
cd firmware
pio run                          # biên dịch môi trường esp32s3_sim (số liệu giả lập)
pio run -e esp32s3 -t upload     # nạp bản đọc cảm biến thật
pio run -t upload                # nạp bản giả lập
pio device monitor      # xem log, 115200 baud
```

Ổ C của máy phát triển đang đầy, nên trước khi build cần trỏ thư mục tạm sang ổ D:

```powershell
$env:TEMP = 'D:\LVT_HTT_build\tmp'; $env:TMP = $env:TEMP
```

## Bật kết nối mạng

Chép `firmware/include/secrets.example.h` thành `secrets.h` cùng thư mục rồi điền tên và mật khẩu WiFi (2,4 GHz), địa chỉ broker MQTT và mã thiết bị. Không có `secrets.h` thì firmware vẫn chạy, mạng bị tắt và mọi số liệu được gộp theo phút rồi lưu vào flash. Giao diện MQTT: `docs/interfaces/mqtt_topics.md`.

## Định dạng log serial

Dòng dữ liệu là CSV, có một dòng tiêu đề. Dòng bắt đầu bằng `#` là sự kiện hoặc chẩn đoán (thiết bị I2C lúc khởi động, thay đổi mức cảnh báo, báo cáo sức khỏe mỗi phút).
