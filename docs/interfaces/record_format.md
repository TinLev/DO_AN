# Định dạng bản ghi lưu trong flash

Khi liên kết mạng bị mất, thiết bị gộp 60 mẫu (1 phút) thành một bản ghi và lưu vào hệ thống file LittleFS trên flash trong của ESP32. Mã nguồn: `firmware/lib/storage/`.

## Tổ chức file

- Thư mục `/q2` (thư mục `/q` thuộc định dạng 48 byte cũ, không còn được đọc), mỗi file là một phân đoạn tên `NNNNNNNN.bin` (số thứ tự tăng dần).
- Mỗi phân đoạn chứa tối đa 60 bản ghi nối tiếp nhau, tức 1 giờ mất mạng.
- Tối đa 240 phân đoạn (khoảng 10 ngày). Khi đầy, phân đoạn cũ nhất bị xóa; số bản ghi mất theo cách này được đếm trong `overwritten`.
- Phân đoạn bị xóa khi mọi bản ghi của nó đã được gửi và broker đã xác nhận.
- Vị trí đọc trong phân đoạn cũ nhất chỉ giữ trong RAM. Sau khi mất điện, tối đa một phân đoạn được gửi lại.

## Bản ghi (52 byte, little-endian)

| Byte | Kiểu | Trường | Ý nghĩa |
|---|---|---|---|
| 0–3 | uint32 | `timestampS` | Giờ Unix nếu cờ `EpochTime` bật; ngược lại là giây từ lúc khởi động |
| 4–5 | uint16 | `bootId` | Số thứ tự lần khởi động, tăng 1 mỗi lần bật máy (lưu trong NVS) |
| 6 | uint8 | `flags` | bit 0: `Aggregated`; bit 1: `EpochTime` |
| 7 | uint8 | `sampleCount` | Số mẫu trong cửa sổ |
| 8–19 | 3 × float32 | CO2: trung bình của tín hiệu sau lọc; nhỏ nhất và lớn nhất của số đo trực tiếp | ppm |
| 20–31 | 3 × float32 | PM2.5 trung bình, nhỏ nhất, lớn nhất | µg/m³ |
| 32–35 | float32 | Nhiệt độ trung bình | °C |
| 36–39 | float32 | Độ ẩm trung bình | % |
| 40–43 | float32 | Áp suất trung bình | hPa |
| 44–47 | float32 | Tỉ lệ mẫu có người | 0–1 |
| 48–51 | float32 | TVOC: trung bình của tín hiệu sau lọc | ppb |

Đại lượng không có mẫu hợp lệ nào trong cửa sổ được ghi là NaN.

## Dấu thời gian khi chưa biết giờ thật

Nếu lúc đo thiết bị chưa đồng bộ được giờ, bản ghi mang thời gian tính từ lúc khởi động và `bootId`. Khi gửi bù:

- bản ghi cùng lần khởi động hiện tại được quy đổi sang giờ Unix ngay khi thiết bị có giờ;
- bản ghi của lần khởi động trước không còn mốc để quy đổi, nên được gửi kèm `up` và `boot` thay cho `ts`.

Trường hợp thứ hai chỉ xảy ra khi mất điện trong lúc mạng vẫn chưa có. Một đồng hồ thời gian thực có pin (DS3231 hoặc PCF8563) loại bỏ được trường hợp này.
