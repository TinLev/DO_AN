# Bo mạch đế (carrier board) – đặc tả để vẽ KiCad

Bo hai lớp, linh kiện xuyên lỗ, mọi mô-đun cắm qua hàng rào cái. Phân chân lấy theo `docs/interfaces/pin_assignment.md`.

Trạng thái: **bản nháp trước khi có linh kiện**. Các mục đánh dấu ⟦đo⟧ phải được kiểm tra trên mô-đun thật trước khi bố trí mạch in.

## 1. Danh sách linh kiện trên bo

| Ký hiệu | Linh kiện | Giá trị, loại | Ghi chú |
|---|---|---|---|
| J1 | Jack DC 5,5 × 2,1 mm | xuyên lỗ | Vào 12 V |
| F1 | Cầu chì tự phục hồi | 2 A | Nối tiếp đường 12 V |
| D1 | Đi-ốt Schottky | 1N5822 (3 A) | Chống ngược cực 12 V |
| C1 | Tụ hóa | 470 µF / 25 V | Lọc 12 V |
| U1 | Mạch hạ áp TPS54560 | mô-đun, 4 điểm hàn | IN+, IN−, OUT+, OUT− ⟦đo vị trí lỗ⟧ |
| C2 | Tụ hóa | 470 µF / 10 V | Lọc 5 V |
| D2 | Đi-ốt Schottky | 1N5819 | Từ 5 V vào chân 5VIN của ESP32, chặn dòng ngược khi cắm USB |
| A1 | ESP32-S3-DevKitC-1 | 2 hàng rào cái 1×22 | Khoảng cách hai hàng ⟦đo: 22,86 hay 25,4 mm⟧ |
| J2 | STCC4 (SEN0678) | hàng rào cái 1×4 | 3V3, GND, SCL, SDA ⟦đo thứ tự⟧ |
| J3 | SHT30 | hàng rào cái 1×4 | 3V3, GND, SCL, SDA ⟦đo thứ tự⟧ |
| J4 | APM2000 | hàng rào 1×5 | 5V, GND, SET, SDA, SCL; SET nối GND |
| J5 | AGS10 (MKE-S17) | hàng rào cái 1×4 | VCC, GND, SDA, SCL trên bus chậm ⟦đo thứ tự⟧ |
| JP1 | Cầu hàn chọn nguồn AGS10 | 3 chân | 5 V hoặc 3,3 V (xem mục 4) |
| J6 | Màn hình GC9A01 | hàng rào cái 1×7 hoặc 1×8 | ⟦đo số chân và thứ tự⟧ |
| J7 | Quạt 12 V | đầu nối quạt 4 chân, bước 2,54 mm | GND, 12 V, TACH, PWM |
| Q1 | Transistor NPN | 2N2222 hoặc S8050 | Lái chân PWM của quạt |
| R1 | Điện trở | 1 kΩ | GPIO4 tới cực B của Q1 |
| R2 | Điện trở | 10 kΩ | Kéo TACH lên 3,3 V |
| R3 | Điện trở | 10 kΩ | Kéo cực B của Q1 xuống GND (quạt chạy hết tốc khi ESP32 chưa khởi động) |
| J8 | Relay 2 kênh | hàng rào 1×4 | 5V, GND, IN1, IN2 |
| J9 | Còi MKE-M03 | hàng rào 1×3 | 5V, GND, SIG |
| SW1, SW2 | Nút nhấn | 6 × 6 mm | Xuống GND |
| R4, R5 | Điện trở | 4,7 kΩ | Kéo lên 3,3 V cho bus I2C chính (chỉ hàn nếu các mô-đun không có sẵn) |
| R6, R7 | Điện trở | 4,7 kΩ | Kéo lên 3,3 V cho bus I2C chậm |
| J10 | Dự phòng cảm biến chuyển động | hàng rào 1×3 | 3V3 hoặc 5V, GND, GPIO16 |
| J11 | Dự phòng UART | hàng rào 1×4 | 3V3, GND, GPIO17, GPIO18 |
| TP1–TP4 | Điểm đo | lỗ hoặc vòng | 12 V, 5 V, 3,3 V, GND |

## 2. Danh sách nối dây (netlist)

| Tên đường | Các điểm nối với nhau |
|---|---|
| +12V_IN | J1 cực giữa → F1 |
| +12V | F1 → D1 (anốt); D1 (catốt) → C1(+), U1 IN+, J7 chân 2, TP1 |
| +5V | U1 OUT+ → C2(+), D2 (anốt), J4 chân 5V, J8 chân 5V, J9 chân 5V, JP1 chân 1, TP2 |
| +5V_ESP | D2 (catốt) → A1 chân 5V |
| +3V3 | A1 chân 3V3 → J2, J3, J6 (VCC), R2, R4, R5, R6, R7, JP1 chân 3, TP3 |
| VOC_VCC | JP1 chân 2 (giữa) → J5 chân VCC |
| GND | J1 vỏ, C1(−), U1 IN−, U1 OUT−, C2(−), A1 GND, mọi chân GND của J2–J11, Q1 cực E, R3, SW1, SW2, J4 chân SET, TP4 |
| I2C_SDA | A1 GPIO8 → J2, J3, J4 chân SDA, R4 |
| I2C_SCL | A1 GPIO9 → J2, J3, J4 chân SCL, R5 |
| I2C2_SDA | A1 GPIO41 → J5 chân SDA, R6 |
| I2C2_SCL | A1 GPIO42 → J5 chân SCL, R7 |
| FAN_PWM_GPIO | A1 GPIO4 → R1 |
| FAN_PWM_B | R1 → Q1 cực B, R3 |
| FAN_PWM | Q1 cực C → J7 chân 4 |
| FAN_TACH | A1 GPIO5 → J7 chân 3, R2 |
| RELAY1 | A1 GPIO6 → J8 chân IN1 |
| RELAY2 | A1 GPIO7 → J8 chân IN2 |
| LCD_CS | A1 GPIO10 → J6 chân CS |
| LCD_MOSI | A1 GPIO11 → J6 chân SDA |
| LCD_SCK | A1 GPIO12 → J6 chân SCL |
| LCD_DC | A1 GPIO14 → J6 chân DC |
| LCD_RST | A1 GPIO21 → J6 chân RST |
| LCD_BL | A1 GPIO47 → J6 chân BL |
| BUZZER | A1 GPIO15 → J9 chân SIG |
| BTN1 | A1 GPIO1 → SW1 |
| BTN2 | A1 GPIO2 → SW2 |
| PIR | A1 GPIO16 → J10 chân tín hiệu |
| UART_TX, UART_RX | A1 GPIO17, GPIO18 → J11 |

## 3. Quy tắc bố trí

- Đường 12 V và 5 V: rộng 1,0 mm trở lên. Đường tín hiệu: 0,3 mm. Phủ đồng GND cả hai mặt.
- Cảm biến CO2, SHT30 và AGS10 đặt ở mép bo, xa mạch hạ áp và ESP32 (hai nguồn nhiệt), không nằm trên luồng gió của quạt.
- AGS10 là cảm biến nung nóng: cách SHT30 ít nhất 3 cm để không làm lệch nhiệt độ.
- Để trống đồng dưới ăng-ten của ESP32 (đầu board có đường mạch zíc-zắc) và cho đầu đó nhô ra mép bo.
- Chừa chỗ cắm cáp USB của ESP32.
- Relay nằm ngoài bo, nối bằng dây 4 sợi. Không có đường 220 V nào đi trên bo này.
- Bốn lỗ bắt vít M3 ở bốn góc.
- In chữ lên bo: tên từng hàng chân và thứ tự chân, cực của jack DC, mức điện áp ở từng điểm đo.

## 4. Các điểm phải đo trên linh kiện thật

| Việc | Vì sao |
|---|---|
| Khoảng cách hai hàng chân của board ESP32 | Bản DevKitC chính hãng là 22,86 mm, nhiều bản sao là 25,4 mm |
| Thứ tự chân của từng mô-đun | Mỗi nhà sản xuất một kiểu; lấy theo chữ in trên mô-đun |
| Vị trí bốn điểm hàn của mạch hạ áp | Không có chuẩn chung |
| MKE-S17 có điện trở kéo lên VCC trên SDA, SCL không | Nếu có và cấp 5 V thì chân ESP32 nhận 5 V. Khi đó đặt JP1 về 3,3 V |
| Mô-đun relay có kích được bằng 3,3 V không | Nếu không thì thêm hai transistor NPN (chưa có trong bản này) |
| Màn hình GC9A01 có 7 hay 8 chân | Một số bản không đưa chân CS hoặc BL ra |
| Đầu ra mạch hạ áp đúng 5,0 V | Trước khi nối vào bất cứ thứ gì |

## 5. Trình tự thử bo

Xem mục "Chặng 3" đã trao đổi: bo trần → đo chập → hàn nguồn, đo 12 V và 5 V → cắm ESP32 → cắm từng mô-đun → thử cơ cấu chấp hành → chạy 24 giờ. Kết quả ghi vào `docs/logbook/` và đưa vào chương 3 của báo cáo. Bảng kiểm từng bước: `docs/logbook/carrier_board_bringup.md`.

## 6. Bản vẽ KiCad v1 (V1 DRAFT, 19/11/2026)

Dự án: `hardware/kicad/aqm_carrier_v1/`. Bảng nối dây ở mục 2 không đổi và vẫn là nguồn đúng; bản vẽ được đối chiếu tự động với bảng đó (30 đường, 114 chân). Kết quả kiểm tra: ERC 0 lỗi; DRC 0 lỗi, 0 đường chưa nối, sơ đồ khớp mạch in.

**Chưa đo linh kiện.** Mọi mục ⟦đo⟧ ở trên đang được bản vẽ dùng theo giá trị giả định, ghi trong `tools/params.py` với trạng thái "ĐOÁN". Phiếu đo: `hardware/kicad/aqm_carrier_v1/phieu_do_linh_kien.md`. Không đặt làm bo trước khi điền phiếu này.

Những điểm bản vẽ đã chọn ở chỗ mục 1 và 2 còn để ngỏ:

| Mục | Bản vẽ v1 dùng |
|---|---|
| Hai hàng chân ESP32 | Có sẵn cả hai hàng 22,86 mm và 25,4 mm, nối với nhau trên bo |
| Bốn điểm hàn mạch hạ áp | 17 × 40 mm, lỗ 1,5 mm; 1 IN+, 2 IN−, 3 OUT+, 4 OUT− |
| J6 màn hình | 8 chân: VCC GND SCL SDA DC CS RST BL |
| J10, J11 | Chân nguồn cấp 3,3 V |
| J1 | Jack 3 chân, chân công tắc bỏ trống |
| Q1 | Vỏ TO-92, thứ tự E-B-C |
| "+12V" trong bảng mục 2 | Vẽ thành hai đường: `+12V_F` (F1 tới anốt D1) và `+12V` (từ catốt D1) |
| Lỗ vít | 4 lỗ M3, tâm cách mép 3,6 mm (khoảng cách tâm 92,8 × 72,8 mm) |

Bo 100 × 80 mm, hai lớp, phủ đồng GND hai mặt. Nguồn và các đầu nối quạt, relay, còi, màn hình ở bên trái ESP32; J2, J3, J5 ở mép phải (J3 cách J5 38 mm); J4 ở mép dưới bên phải; đầu ăng-ten của ESP32 sát mép trên, có vùng cấm đồng; phía cổng USB để trống.

## 7. Bản vẽ V2 (V2 DRAFT, 19/11/2026)

Dự án: `hardware/kicad/aqm_carrier_v2/`. Sơ đồ và bảng nối dây giống V1; chỉ đổi bố trí mạch in để sửa ba điểm cơ khí của V1. Kết quả kiểm tra: ERC 0 lỗi; nối dây khớp (30 đường, 114 chân); DRC 0 lỗi, 0 đường chưa nối, sơ đồ khớp mạch in. Vẫn chưa đo linh kiện: 29/29 tham số trong `tools/params.py` là "ĐOÁN".

| Vấn đề ở V1 | V2 |
|---|---|
| Màn hình cắm vào J6 nằm song song mặt bo, đè lên C2 và U1 | J6 quay ngược (chân 1 ở bên phải) và dời sang trái ở mép dưới, để màn hình chìa ra ngoài mép bo |
| J8, J9, J10, J11 nằm giữa bo | Xếp thành một cột ở mép trái; U1 lùi vào trong 6,35 mm; C1, C2 chuyển vào giữa U1 và ESP32 |
| Cáp USB phải đi qua khe giữa J6 và J4 | Màn hình không còn ở phía cổng USB; J4 dời sang phải 3,8 mm. ESP32 không dời xuống vì đầu ăng-ten phải ở mép trên |

`rebuild.ps1` của V2 có thêm bước kiểm tra cơ khí: hình chiếu của màn hình (đĩa tròn 38 mm, tâm cách hàng chân 20 mm) và của đầu cáp USB (dài 35 mm tính từ mép board ESP32) không được phủ lên linh kiện cao. Các kích thước này và phía màn hình nằm so với hàng chân đều là giả định; nếu màn hình thật nằm về phía ngược lại thì nó sẽ đè lên U1, C2 và J9–J11, khi đó phải quay J6 lại.

## 8. Làm lại bản vẽ

Sau khi sửa `params.py` hoặc sơ đồ: chạy `rebuild.ps1` trong thư mục dự án (`aqm_carrier_v1` hoặc `aqm_carrier_v2`). Script đi dây lại, kiểm tra ERC, nối dây, DRC và chỉ xuất file khi tất cả đều đạt. Chi tiết: `README.md` trong thư mục dự án. Hình trong `thesis/figures/` (hinh_2_3 … hinh_2_7) do lần chạy gần nhất ghi đè; hiện là của V2.
