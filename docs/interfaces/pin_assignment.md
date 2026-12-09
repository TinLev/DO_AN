# Phân chân ESP32-S3

Board: ESP32-S3-DevKitC-1 (N16R8). Nguồn duy nhất cho số chân trong firmware là `firmware/include/board_pins.h`; bảng này phải khớp với file đó.

Cập nhật 19/11/2026 theo bộ linh kiện đã chốt: bỏ cảm biến áp suất và cảm biến có người, thêm cảm biến VOC AGS10 trên bus I2C riêng, màn hình tròn GC9A01.

## Bảng phân chân

| GPIO | Chức năng | Nối tới | Trạng thái |
|---|---|---|---|
| 8 | I2C chính, SDA (100 kHz) | STCC4, SHT30, APM2000 | Đang dùng |
| 9 | I2C chính, SCL | như trên | Đang dùng |
| 41 | I2C chậm, SDA (15 kHz) | AGS10 (MKE-S17) | Có trong firmware, chờ linh kiện |
| 42 | I2C chậm, SCL | AGS10 (MKE-S17) | Có trong firmware, chờ linh kiện |
| 4 | PWM quạt, 25 kHz | Chân PWM của quạt 12 V, qua transistor NPN | Có trong firmware, chưa lắp |
| 5 | Xung tốc độ quạt | Chân TACH của quạt, kéo lên 3,3 V | Có trong firmware, chưa lắp |
| 6 | Relay 1 | Máy lọc không khí | Có trong firmware, chưa lắp |
| 7 | Relay 2 | Máy hút ẩm | Có trong firmware, chưa lắp |
| 10 | SPI CS | Màn hình GC9A01 | Dự kiến |
| 11 | SPI MOSI | Màn hình GC9A01 (chân SDA) | Dự kiến |
| 12 | SPI SCK | Màn hình GC9A01 (chân SCL) | Dự kiến |
| 14 | DC | Màn hình GC9A01 | Dự kiến |
| 21 | RESET | Màn hình GC9A01 | Dự kiến |
| 47 | Đèn nền | Màn hình GC9A01 (chân BL/BLK) | Dự kiến |
| 15 | Còi | Mô-đun còi MKE-M03, chân SIG | Firmware đã dùng (`pins::kBuzzer`); mức tích cực giả định là cao (`kBuzzerActiveLow = false`), kiểm trên mô-đun thật |
| 1 | Nút nhấn 1 | Nút xuống GND, kéo lên nội | Dự kiến |
| 2 | Nút nhấn 2 | Nút xuống GND, kéo lên nội | Dự kiến |
| 48 | Đèn RGB trên board | – | Tắt trong firmware |

Màn hình GC9A01 chỉ nhận dữ liệu, không có chân MISO.

## Chân không dùng

| GPIO | Lý do |
|---|---|
| 0, 3, 45, 46 | Chân định cấu hình khi khởi động (strapping); kéo sai mức thì board không khởi động hoặc không nạp được |
| 19, 20 | USB của ESP32-S3 |
| 35, 36, 37 | Bị bộ nhớ PSRAM 8 MB trên module chiếm |
| 43, 44 | UART0, nối với mạch USB–UART dùng để nạp và xem log |

Còn trống để mở rộng: 13, 16, 17, 18, 38, 39, 40. Trên mạch in, 16 được đưa ra một hàng chân 3 chân (3,3 V, GND, tín hiệu) cho cảm biến chuyển động nếu bổ sung sau; 17 và 18 ra một hàng chân UART dự phòng.

## Vì sao AGS10 có bus riêng

AGS10 chỉ làm việc với xung nhịp I2C không quá 15 kHz. Hạ cả bus chính xuống 15 kHz sẽ kéo dài thời gian đọc các cảm biến khác trong mỗi chu kỳ 1 giây, nên AGS10 được đặt trên bộ I2C thứ hai của ESP32-S3 (`Wire1`).

## Nguồn

| Đường nguồn | Lấy từ | Cấp cho |
|---|---|---|
| 12 V | Adapter 12 V | Quạt, đầu vào mạch hạ áp TPS54560 |
| 5 V | Mạch hạ áp 12 V xuống 5 V | Chân 5VIN của ESP32, APM2000, AGS10, cuộn dây relay, còi |
| 3,3 V | Ổn áp trên board ESP32 | STCC4, SHT30, màn hình GC9A01, điện trở kéo lên của cả hai bus I2C |

Khi đã cấp 5 V từ mạch hạ áp vào chân 5VIN, không cắm đồng thời cáp USB có nguồn mạnh khác mà không có đi-ốt chặn; trên mạch in có đi-ốt Schottky cho đường này.

## Lưu ý mức tín hiệu

- Chân ESP32 chỉ chịu 3,3 V. Mọi tín hiệu từ thiết bị chạy 5 V hoặc 12 V phải đi qua transistor, chuyển mức, hoặc chỉ là ngõ ra cực hở được kéo lên 3,3 V.
- APM2000 và AGS10 chạy nguồn 5 V nhưng I2C là cực hở: hai dây SDA, SCL của chúng chỉ được kéo lên 3,3 V. Phải đo trên mô-đun MKE-S17 xem nó có điện trở kéo lên VCC (5 V) sẵn hay không; nếu có thì cấp mô-đun bằng 3,3 V (AGS10 chạy được từ 3,0 V) hoặc gỡ điện trở đó.
- Chân PWM của quạt được quạt kéo lên 5 V bên trong, nên không nối thẳng vào GPIO: dùng transistor NPN (cực C vào chân PWM của quạt, cực E xuống GND, cực B qua điện trở 1 kΩ tới GPIO 4). Mạch này đảo tín hiệu, firmware đã tính (`kFanInvertedDrive`).
- Chân TACH của quạt là cực hở: kéo lên 3,3 V bằng điện trở 10 kΩ, không kéo lên 5 V hay 12 V.
- Mô-đun relay dùng bản 5VDC, cách ly quang, đặt cầu nối ở mức kích H. Nếu 3,3 V không đủ kích thì thêm transistor NPN cho mỗi kênh; mức kích đặt bằng `kRelaysActiveLow` trong firmware.
