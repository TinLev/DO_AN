# Phiếu đo linh kiện – bo mạch đế aqm_carrier (V2 DRAFT)

**V2 DRAFT.** File này sinh ra từ `tools/params.py`; đừng sửa tay, hãy sửa `params.py` rồi chạy `rebuild.ps1`.

Trạng thái: 29/29 mục còn là **ĐOÁN**. Bản vẽ đang dùng nguyên các giá trị dưới đây như thể đã đo. Không đặt làm bo khi còn mục ĐOÁN mà chưa đối chiếu với linh kiện thật.

## 1. Kích thước

| Tham số | Mô tả | Bản vẽ dùng (mm) | Trạng thái | Đo được |
|---|---|---|---|---|
| `ESP_ROW_SPACING` | Khoảng cách hai hàng chân ESP32 (bản chính hãng) | 22.86 | ĐOÁN | |
| `ESP_ROW_SPACING_ALT` | Hàng chân phải thứ hai cho bản sao rộng; None = bỏ | 25.4 | ĐOÁN | |
| `ESP_BOARD_ABOVE_PIN1` | Phần board ESP32 vượt quá chân 1 (đầu ăng-ten) | 1.1 | ĐOÁN | |
| `ESP_BOARD_BELOW_PIN22` | Phần board ESP32 vượt quá chân 22 (đầu USB) | 9.46 | ĐOÁN | |
| `ESP_ANTENNA_OVERHANG` | Phần ăng-ten nhô ra khỏi board ESP32 | 5.9 | ĐOÁN | |
| `BUCK_PAD_DX` | Mạch hạ áp: khoảng cách điểm hàn + và - | 17.0 | ĐOÁN | |
| `BUCK_PAD_DY` | Mạch hạ áp: khoảng cách cặp IN và cặp OUT | 40.0 | ĐOÁN | |
| `BUCK_PAD_DRILL` | Mạch hạ áp: đường kính lỗ điểm hàn | 1.5 | ĐOÁN | |
| `LCD_BOARD_DIAMETER` | Màn hình GC9A01: đường kính bo màn hình | 38.0 | ĐOÁN | |
| `LCD_CENTER_FROM_HEADER` | Màn hình: khoảng cách từ hàng chân tới tâm màn hình | 20.0 | ĐOÁN | |
| `LCD_SEAT_HEIGHT` | Màn hình: độ cao mặt dưới bo màn hình so với bo đế khi cắm | 11.0 | ĐOÁN | |
| `LCD_SIDE_OF_HEADER` | Màn hình nằm bên trái (left) hay phải (right) khi nhìn từ trên, đi từ chân 1 tới chân 8 | left | ĐOÁN | |
| `USB_PLUG_LENGTH` | Đầu cáp USB: chiều dài đầu cắm cộng đoạn cáp cứng, tính từ mép board ESP32 | 35.0 | ĐOÁN | |
| `USB_PLUG_UNDERSIDE` | Đầu cáp USB: độ cao mặt dưới đầu cắm so với bo đế | 9.0 | ĐOÁN | |
| `TALL_PART_HEIGHT` | Linh kiện coi là cao (mọi thứ trừ điện trở, đi-ốt, điểm đo) cao ít nhất chừng này | 9.0 | ĐOÁN | |

## 2. Thứ tự chân

Đọc theo chữ in trên mô-đun, từ chân 1 của hàng chân trên bo (ô vuông).

| Ký hiệu | Linh kiện | Bản vẽ dùng (chân 1 → n) | Trạng thái | Thứ tự thật |
|---|---|---|---|---|
| J2 | STCC4 | 3V3 · GND · SCL · SDA | ĐOÁN | |
| J3 | SHT30 | 3V3 · GND · SCL · SDA | ĐOÁN | |
| J4 | APM2000 | 5V · GND · SET · SDA · SCL | ĐOÁN | |
| J5 | AGS10 | VCC · GND · SDA · SCL | ĐOÁN | |
| J6 | LCD | VCC · GND · SCL · SDA · DC · CS · RST · BL | ĐOÁN | |
| J7 | FAN | GND · 12V · TAC · PWM | ĐOÁN | |
| J8 | RELAY | 5V · GND · IN1 · IN2 | ĐOÁN | |
| J9 | BUZZER | 5V · GND · SIG | ĐOÁN | |
| J10 | PIR | 3V3 · GND · OUT | ĐOÁN | |
| J11 | UART | 3V3 · GND · TX · RX | ĐOÁN | |
| JP1 | VOC | 5V · VCC · 3V3 | ĐOÁN | |
| U1 | TPS54560 | IN+ · IN- · OUT+ · OUT- | ĐOÁN | |
| Q1 | 2N2222/S8050 TO-92 | E · B · C | ĐOÁN | |
| A1 hàng trái | ESP32-S3-DevKitC-1, chân 1 ở đầu ăng-ten | 3V3 · 3V3 · RST · 4 · 5 · 6 · 7 · 15 · 16 · 17 · 18 · 8 · 3 · 46 · 9 · 10 · 11 · 12 · 13 · 14 · 5V · GND | ĐOÁN | |
| A1 hàng phải | từ đầu ăng-ten xuống | GND · TX · RX · 1 · 2 · 42 · 41 · 40 · 39 · 38 · 37 · 36 · 35 · 0 · 45 · 48 · 47 · 21 · 20 · 19 · GND · GND | ĐOÁN | |

## 3. Kiểm tra điện trên linh kiện (không nằm trong params.py)

| Việc | Vì sao | Kết quả |
|---|---|---|
| Đầu ra mạch hạ áp khi chưa nối tải | Phải là 4,9–5,1 V trước khi nối vào bất cứ thứ gì | |
| MKE-S17 có điện trở kéo SDA, SCL lên VCC không | Nếu có và cấp 5 V thì chân ESP32 nhận 5 V; khi đó đặt JP1 về 3,3 V | |
| Mô-đun relay có kích được bằng 3,3 V không | Nếu không thì cần thêm transistor, bản v1 chưa có | |
| Mức tín hiệu SDA, SCL của APM2000 | Datasheet không ghi; không được vượt 3,3 V | |
