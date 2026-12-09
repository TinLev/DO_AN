# Dữ liệu

Các thư mục `raw/`, `interim/`, `processed/` không đưa lên Git (xem `.gitignore`); cần sao lưu riêng.

| Thư mục | Nội dung | Quy tắc |
|---|---|---|
| `raw/` | Log gốc của thiết bị, chép từ `firmware/logs/` | Chỉ thêm, không sửa. Đặt tên giữ nguyên `device-monitor-YYMMDD-HHMMSS.log` |
| `interim/` | Bảng sinh ra từ log bằng `python -m aqm_forecast.plot_log` | Sinh lại được, không sửa tay |
| `processed/` | Tập dữ liệu đã ghép nhiều đêm, dùng để huấn luyện và đánh giá | Sinh lại được từ `interim/` |
| `external/` | Dữ liệu công khai từ nguồn khác, kèm nguồn và giấy phép | – |

## Nhật ký đêm đo

Mỗi đêm ghi một dòng vào `docs/logbook/`: ngày, giờ đi ngủ, giờ dậy, số người, cửa đóng hay mở, chế độ điều hòa, chế độ điều khiển của thiết bị, sự kiện bất thường. Không có nhật ký thì không giải thích được các đoạn bất thường trên đồ thị.

## Bảng từng giây: `<tên>_1s.csv`

Mỗi dòng là một mẫu.

| Cột | Đơn vị | Ý nghĩa |
|---|---|---|
| `time` | giờ địa phương | Thời điểm lấy mẫu |
| `boot` | – | Số thứ tự lần khởi động trong file log (0 là lần đầu) |
| `uptime_ms` | ms | Thời gian từ lúc thiết bị khởi động |
| `co2_raw` | ppm | CO2 đọc từ cảm biến |
| `co2_filt` | ppm | CO2 sau bộ lọc Kalman trên thiết bị |
| `pm25_raw` | µg/m³ | PM2.5 đọc từ cảm biến |
| `pm25_filt` | µg/m³ | PM2.5 sau lọc trung vị và thông thấp |
| `temp_c` | °C | Nhiệt độ |
| `rh_pct` | % | Độ ẩm tương đối |
| `press_hpa` | hPa | Áp suất |
| `occupied` | 0/1 | Có người |
| `co2_level` | – | Mức cảnh báo: `normal`, `notice`, `warning`, `critical` |
| `fan_pct` | % | Tốc độ quạt (chỉ có ở log từ khi thêm phần điều khiển) |
| `purifier`, `hum_relay` | 0/1 | Trạng thái hai relay (như trên) |
| `tvoc_raw`, `tvoc_filt` | ppb | TVOC đọc từ cảm biến và sau lọc (chỉ có ở log 16 cột, từ khi thêm kênh TVOC) |
| `voc_level` | – | Mức cảnh báo TVOC (như trên) |
| `co2_clean` | ppm | CO2 thô đi qua chuỗi lọc hiện tại của thiết bị (giới hạn tốc độ, rồi Kalman), do công cụ phân tích tính lại; nhờ đó log ghi bằng firmware cũ vẫn so sánh được |

Ô trống nghĩa là đại lượng không đo được ở mẫu đó.

## Bảng từng phút: `<tên>_1min.csv`

Trung bình các cột số theo từng phút. `occupied` là tỉ lệ số mẫu có người; `n` là số mẫu trong phút. Phút có dưới một nửa số mẫu thì các giá trị để trống.

## File chạy lại: `<tên>_replay.csv`

Hai cột `second,co2`: số đo CO2 thô theo thứ tự mẫu, sinh bằng `python -m aqm_forecast.replay_export`. Dùng cho bộ kiểm thử `test_replay` của firmware, chạy số liệu đã ghi qua chính mã nguồn của thiết bị.

## Các file hiện có (20/11)

| Log | Thời gian | Ghi chú |
|---|---|---|
| `device-monitor-261118-225755.log` | 18/11 22:57 – 19/11 22:46 | Đêm 1 và ngày kế tiếp; firmware bản đầu, 10 cột; 85 696 mẫu |
| `device-monitor-261119-225314.log` | từ 19/11 22:53 | Đêm 2; firmware bản đầu; cửa mở, thiết bị đã rời laptop |

## Bảng sự kiện: `<tên>_events.csv`

Các dòng bắt đầu bằng `#` trong log: thông tin khởi động, thay đổi mức cảnh báo (`alert co2 ...`), dự báo của thiết bị (`forecast co2 ...`), chẩn đoán mỗi phút (`health ...`), trạng thái lưu đệm và kết nối.
