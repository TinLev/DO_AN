# Trạm giám sát chất lượng không khí trong phòng — Tổng quan dự án

*Đồ án tốt nghiệp. Cập nhật: 22/11/2026. Hạn nộp: 25/12/2026 (còn 33 ngày).*

Tài liệu này viết để người ngoài đọc một mạch là nắm được dự án đang ở đâu: làm gì, đã xong tới đâu, còn gì, và những chỗ còn hạn chế (viết thật, không tô hồng).

---

## 1. Đề tài làm gì

Một thiết bị đặt trong phòng ngủ đo chất lượng không khí (chủ yếu **CO2**, kèm nhiệt độ, độ ẩm, bụi, VOC), **lọc nhiễu trên thiết bị**, **dự báo CO2** sắp tới để **cảnh báo sớm** trước khi vượt ngưỡng, đẩy dữ liệu lên **đám mây** (dashboard + lưu trữ), và **điều khiển thông gió** (quạt/relay) theo ngưỡng hoặc theo dự báo. Chạy trên vi điều khiển **ESP32-S3**.

Năm trụ cột theo tên đề tài: (1) giám sát IoT, (2) lưu trữ & hiển thị đám mây, (3) lọc số, (4) dự báo chuỗi thời gian, (5) cảnh báo sớm. Thầy yêu cầu thêm trụ cột (6): **điều khiển**.

## 2. Kiến trúc

```
Cảm biến (I2C) → ESP32-S3 ─ lọc số ─ dự báo ─ cảnh báo ─ điều khiển quạt/relay
                              │
                              ├─ màn hình tròn tại chỗ + còi
                              └─ WiFi/MQTT(TLS) → đám mây (Docker: broker, lưu trữ, Grafana, dịch vụ dự báo)
                                    (mất mạng → lưu đệm trên flash → gửi bù khi có mạng)
```

Phần mềm chia khối độc lập phần cứng (lọc, dự báo, điều khiển, lưu đệm, bản tin), nên **kiểm thử được trên máy tính** không cần board.

## 3. Phần cứng — trạng thái thật

| Thành phần | Trạng thái |
|---|---|
| ESP32-S3-DevKitC-1 (N16R8) | Chạy |
| STCC4 — CO2 (I2C) | **Chạy**, mã lệnh đã đối chiếu driver chính hãng |
| SHT30 — nhiệt độ/độ ẩm | **Chạy** |
| BMP180 — áp suất | Hỏng (chập bus I2C), để riêng; áp suất là tùy chọn |
| APM2000 — bụi | Chưa nhận (cần nguồn 5 V, chưa rõ mức tín hiệu) |
| AGS10 (VOC), GC9A01 (màn hình), quạt, relay, nguồn | Đã đặt, **chờ về / chưa lắp** |
| Mạch in (KiCad) | Bản V2, DRC **0 lỗi**; chốt phần cứng hạn 27/11 |

## 4. Đã làm được (kèm bằng chứng)

**Firmware (chạy thật trên board):** lấy mẫu 1 Hz (đo liền 24h: jitter 0 ms, không mất mẫu, không reboot), lọc số, cảnh báo ngưỡng có vùng trễ, dự báo trên thiết bị, kênh TVOC, màn hình tròn, còi, lệnh `selftest`/`mute`. Có **cửa sổ ấm máy chống báo động giả sau khi khởi động lại** — đã kiểm chứng trên phần cứng.

**Lọc số:** khâu giới hạn tốc độ + Kalman (chặn vọt do hơi thở gần cảm biến) cho CO2; trung vị + IIR cho bụi/VOC. Phần thiết kế và so sánh bộ lọc đã làm bằng Python (độc lập MATLAB).

**Dự báo:** bốn mô hình nền (độ trôi 120 phút — mặc định, AR(5), xu hướng, giữ nguyên) + LSTM so sánh ngoại tuyến; **AR chạy ngay trên thiết bị**, hệ số tính từ số liệu thật.

**Cảnh báo sớm:** quy tắc xác nhận 3 phút, vùng trễ 100 ppm, ước lượng "thời gian tới ngưỡng" hiển thị trên màn hình.

**Điều khiển:** năm chế độ quạt–CO2 (tắt / hai vị trí / PI / hai vị trí theo dự báo / PI theo dự báo) + vòng bụi và vòng độ ẩm qua relay. Mã xong, mô phỏng vòng kín ổn định. **Chưa chạy trên phần cứng** vì quạt/relay chưa lắp.

**IoT + đám mây:** lưu đệm flash khi mất mạng + gửi bù, WiFi/MQTT/TLS (biên dịch được, chưa kiểm chứng trên board); Docker stack chạy cục bộ (broker, lưu trữ, Grafana, dịch vụ dự báo).

**Kiểm thử tự động — 213 ca, tất cả đạt:** firmware **119**, công cụ phân tích Python **68**, dịch vụ đám mây **26**. Chạy bằng một lệnh, không cần thiết bị.

## 5. Kết quả từ số liệu thật

Đã đo và phân tích trọn **3 đêm**:

| Đêm | Số mẫu / thời lượng | Diễn biến CO2 |
|---|---|---|
| 18–19/11 | 85 696 / 23h48 | 390 → 1000 (03:13) → 1500 ppm (08:03) |
| 19–20/11 | 62 934 / 17h29 | Đi ngang 920–1080 ppm (mở cửa, 2 người) |
| 20–21/11 | 37 514 | Bị reboot giữa đêm (đã chẩn đoán + loại đoạn nhiễu) |

**Phát hiện quan trọng (và trung thực về giới hạn):**
- Nhiễu trắng của cảm biến CO2 rất nhỏ (<1,4 ppm), nhưng số đo **dao động thang phút ~16–35 ppm như bước ngẫu nhiên** → mô hình "giữ nguyên giá trị" đã gần tối ưu; bộ **độ trôi 120 phút** tốt hơn xu hướng 10 phút 40–175%.
- Phòng này CO2 tăng **chậm (~2 ppm/phút)** nên cảnh báo sớm tầm 30 phút lợi ích còn nhỏ; tầm 60–120 phút triển vọng hơn. **Cần thêm nhiều đêm (≥7–10) và kịch bản phòng kín** để kết luận thuyết phục.
- Chưa có thiết bị chuẩn để biết dao động đó là của không khí hay của cảm biến — đã nêu là hạn chế.

## 6. Đang làm / chưa làm / bị chặn

- **Nút thắt lớn nhất:** số đêm đo sạch (mỗi đêm 1 file, không ép nhanh) và việc lắp quạt/relay để có kết quả điều khiển thật.
- **Chờ linh kiện:** AGS10, màn hình, quạt, relay, nguồn → lắp lên breadboard, chạy `selftest`.
- **Chờ kiểm chứng trên board:** truyền/nhận mất mạng, gửi bù, mất điện (T5–T9); cảnh báo từ xa.
- **Báo cáo:** chương 1–3 có bản nháp; nhiều chỗ còn chờ số datasheet + trích dẫn và **ảnh + số đo thật**.
- **Đã hoãn có chủ đích:** trang web xem trực tiếp trên thiết bị, triển khai AWS (giữ bản Docker cục bộ) — không nằm trong trọng tâm đề tài.

## 7. Rủi ro & hướng xử lý

| Rủi ro | Hướng xử lý |
|---|---|
| Lợi ích "dự báo cho cảnh báo sớm" nhỏ trên số liệu hiện có | Thu nhiều đêm, tách chế độ (ngủ kín / ban ngày), thử tầm dự báo dài, trình bày trung thực giới hạn |
| Số liệu thật ít | Cần ≥7–10 đêm sạch trước 1/12; nếu thiếu, bỏ LSTM trên thiết bị, giữ AR |
| Linh kiện / mạch in về trễ | Bảo vệ bằng breadboard; mạch in đưa vào báo cáo như bản thiết kế |
| APM2000 không cứu được | Đổi trả hoặc PMS7003; vòng bụi trình diễn bằng số liệu giả lập |

## 8. Tiến độ tổng thể

**Phần mềm gần như xong** (firmware, lọc, dự báo, điều khiển, cloud cục bộ, 213 test). Bốn tuần tới trọng tâm là **phần cứng + số đo thật + viết báo cáo**. Lịch chi tiết theo tuần ở `docs/project_plan.md`.

## 9. Cách tự kiểm chứng (cho người review)

```powershell
# Chạy toàn bộ kiểm thử tự động (không cần board):
cd D:\LVT_HTT ; scripts\chay_kiem_thu.bat

# Xem lại một đêm đo đã phân tích:
cd D:\LVT_HTT\analysis\python
.\.venv\Scripts\python.exe -m aqm_forecast.plot_log D:\LVT_HTT\data\raw\<file>.log
```

Các tài liệu gốc để đào sâu: `README.md` (tổng quan), `docs/project_plan.md` (kế hoạch + tiến độ), `thesis/manuscript/` (báo cáo), `docs/logbook/2026-11.md` (nhật ký).
