# Bảng kiểm hàn và thử bo mạch đế (aqm_carrier_v1, V1 DRAFT)

Làm lần lượt từ trên xuống, không nhảy bước. Ghi số đo thật vào cột "Kết quả"; bước nào không đạt thì dừng. Chưa có số đo nào trong file này.

## A. Trước khi đặt bo: đo linh kiện thật

Bản vẽ đang ở mức **V1 DRAFT**: chưa có linh kiện nào được đo. Điền phiếu `hardware/kicad/aqm_carrier_v1/phieu_do_linh_kien.md` (sinh ra từ `tools/params.py`, gồm kích thước, thứ tự chân từng mô-đun và các phép kiểm tra điện). Mục nào đo ra khác thì sửa `params.py` và sơ đồ, rồi chạy `rebuild.ps1`. Chỉ đặt bo khi phiếu đã điền đủ.

## B. Bo trần

| # | Việc | Đạt khi | Kết quả |
|---|---|---|---|
| B1 | Đo thông mạch TP1 (12 V) với TP4 (GND) | Không thông | |
| B2 | Đo thông mạch TP2 (5 V) với TP4 | Không thông | |
| B3 | Đo thông mạch TP3 (3,3 V) với TP4 | Không thông | |
| B4 | Ướm ESP32, mạch hạ áp, jack DC vào lỗ | Vừa lỗ | |

## C. Phần nguồn (chưa cắm ESP32 và mô-đun)

| # | Việc | Đạt khi | Kết quả |
|---|---|---|---|
| C1 | Chỉnh mạch hạ áp ra 5 V khi còn ở ngoài bo, đo đầu ra | 4,9–5,1 V | |
| C2 | Hàn J1, F1, D1, C1 (đúng cực), TP1, TP4 | – | |
| C3 | Cấp 12 V, đo TP1 | 11,3–12 V (sụt qua D1) | |
| C4 | Cấp ngược cực thử (nếu có đầu chuyển) | TP1 gần 0 V, không nóng | |
| C5 | Hàn mạch hạ áp, C2, D2, TP2; cấp 12 V, đo TP2 | 4,9–5,1 V | |
| C6 | Đo chân 5V của hàng chân ESP32 (sau D2) | 4,5–4,9 V | |

## D. ESP32

| # | Việc | Đạt khi | Kết quả |
|---|---|---|---|
| D1 | Hàn hàng rào cái, cắm ESP32, cấp 12 V, đo TP3 | 3,2–3,4 V | |
| D2 | Rút 12 V, chỉ cắm USB, đo TP2 | Gần 0 V (D2 chặn dòng ngược) | |
| D3 | Nạp firmware, xem log khởi động | Có log, không khởi động lại liên tục | |

## E. Từng mô-đun, mỗi lần một cái

| # | Mô-đun | Đạt khi | Kết quả |
|---|---|---|---|
| E1 | STCC4 (J2) | Log `# sensor ... ok`, có số CO2 | |
| E2 | SHT30 (J3) | Có nhiệt độ, độ ẩm | |
| E3 | APM2000 (J4) | Quạt cảm biến quay, thấy địa chỉ 0x08 | |
| E4 | AGS10 (J5), JP1 theo kết quả A9 | Có số TVOC sau 120 s; SDA, SCL không quá 3,3 V | |
| E5 | Màn hình (J6) | Hiển thị được | |
| E6 | Nút SW1, SW2 | Firmware nhận nhấn | |

## F. Cơ cấu chấp hành

| # | Việc | Đạt khi | Kết quả |
|---|---|---|---|
| F1 | Quạt (J7), chưa cắm ESP32 | Quạt chạy hết tốc | |
| F2 | Quạt, điều khiển PWM từ firmware | Tốc độ đổi theo lệnh, có xung TACH | |
| F3 | Relay (J8), từng kênh | Relay đóng cắt đúng kênh; nếu 3,3 V không kích được thì ghi lại | |
| F4 | Còi (J9) | Kêu theo lệnh | |

## G. Chạy dài

| # | Việc | Đạt khi | Kết quả |
|---|---|---|---|
| G1 | Chạy 24 giờ đủ mô-đun | Không mất mẫu, không khởi động lại | |
| G2 | Sờ mạch hạ áp, D1, D2 sau 1 giờ | Ấm, không bỏng tay | |
