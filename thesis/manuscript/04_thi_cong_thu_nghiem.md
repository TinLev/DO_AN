# Chương 3. Thi công và thử nghiệm

Chương này mới có nội dung ở mục 3.2.1 và một phần mục 3.2, 3.3; phần còn lại là khung, mỗi mục ghi rõ cần đưa gì vào và lấy từ đâu.

## 3.1. Lắp ráp và mạch in

- ⟦Ảnh mô hình trên breadboard, chú thích từng module.⟧
- ⟦Ảnh mạch in trước và sau khi hàn; ảnh thiết bị hoàn chỉnh trong vỏ hộp.⟧
**Các vấn đề gặp khi lắp ráp và cách xử lý.**

- *Module áp suất kéo sập bus I2C.* Khi nối module BMP180, cả bus I2C ngừng hoạt động: không cảm biến nào được nhận diện. Firmware in thêm dòng mức nghỉ của hai đường bus (`# i2c lines idle: sda=... scl=...`); khi có BMP180, đường SDA bị kéo xuống mức thấp cố định, tức là module chập SDA (sai thứ tự chân, cầu chì thiếc khi hàn, hoặc chip hỏng). Cách khoanh vùng: rút từng cảm biến và đọc lại mức nghỉ của bus. Kết luận BMP180 hỏng và để ra ngoài; phép đo áp suất là tùy chọn, không thuộc các đại lượng chính.
- *Đường dây của cảm biến đo thủ công.* Cảm biến SHT30 và cảm biến bụi APM2000 dùng cáp mỏng phải tự hàn ra chân cắm; ban đầu SHT30 không nhận do tiếp xúc kém ở đầu dây trần, xử lý bằng cách hàn lại và kiểm tra thông mạch từng dây.
- *Cảm biến bụi cần nguồn 5 V và chưa rõ mức tín hiệu.* APM2000 dùng nguồn 5 V (quạt không quay khi chỉ cấp 3,3 V) và tài liệu không nêu mức logic của chân I2C; chưa có đồng hồ đo nên chưa xác định được có cần mạch chuyển mức giữa 3,3 V của ESP32 và cảm biến hay không. Cảm biến này tạm để riêng tới khi đo được nguồn và mức tín hiệu.

⟦Ảnh mô hình trên breadboard và ảnh các bước xử lý ở trên.⟧

## 3.2. Kiểm tra từng khối chức năng

Mỗi phép thử ghi: mục đích, cách làm, kết quả mong đợi, kết quả thực tế.

| Mã | Phép thử | Cách làm | Tiêu chí đạt | Kết quả |
|---|---|---|---|---|
| T1 | Nhận diện cảm biến | Khởi động, đọc log | Mỗi cảm biến có dòng `sensor ... ok` | ⟦...⟧ |
| T2 | Đáp ứng của cảm biến CO2 | Thổi hơi vào cảm biến | CO2 tăng rõ rồi giảm về mức cũ | Đạt (17/11): ⟦số liệu đỉnh và thời gian hồi phục⟧ |
| T3 | Chu kỳ lấy mẫu | Đọc `max_jitter_ms` trong dòng chẩn đoán qua 24 giờ | Dưới 50 ms | Đạt với firmware bản đầu (18–19/11): 85 696 mẫu trong 23 giờ 48 phút, mọi khoảng cách giữa hai mẫu đúng 1000 ms, không mất mẫu, thiết bị không khởi động lại. ⟦Lặp lại với firmware đầy đủ (có WiFi, lưu đệm, màn hình).⟧ |
| T4 | Cảnh báo ngưỡng và vùng trễ | Tăng CO2 qua từng ngưỡng rồi để giảm; khởi động lại thiết bị khi phòng đang có CO2 cao | Đổi mức đúng ngưỡng, không chập chờn; sau khi khởi động, không báo động giả trong lúc cảm biến ấm máy (phát hiện đêm 20–21/11: một lần khởi động lại làm cảm biến đọc 2592 ppm từ mẫu đầu tiên và báo "critical" giả; đã thêm cửa sổ ấm máy giữ mức "bình thường") | Phần ấm máy đạt (21/11, trên thiết bị thật): sau khi khởi động, CO2 thật ~1115 ppm (trên ngưỡng lưu ý) nhưng mức giữ "bình thường" suốt 120 giây, không báo động; đúng giây 120 in `# co2 warm-up over at 120555 ms; alerts live` rồi mới chuyển "notice". ⟦Phần đổi mức qua từng ngưỡng và vùng trễ: thử bằng cách thổi vào cảm biến.⟧ |
| T5 | Lưu đệm khi mất mạng | Tắt WiFi 10 phút | Mỗi phút thêm một bản ghi | ⟦...⟧ |
| T6 | Gửi bù | Bật lại WiFi | Máy chủ nhận đủ số bản ghi, bộ đệm về 0 | ⟦...⟧ |
| T7 | Mất điện khi đang có bản ghi chờ | Rút nguồn rồi cắm lại | Không mất bản ghi; bản ghi gửi lặp bị máy chủ loại | ⟦...⟧ |
| T8 | Dấu thời gian | So thời gian bản ghi gửi bù với đồng hồ | Lệch dưới ⟦...⟧ giây | ⟦...⟧ |
| T9 | Giao diện và cảnh báo từ xa | Vượt ngưỡng CO2 | Đồ thị cập nhật; điện thoại nhận tin trong ⟦...⟧ giây | ⟦...⟧ |
| T10 | Quạt và relay | Lệnh `selftest` (quạt 30, 60, 100 %, từng relay 1 giây, còi, các trang màn hình); sau đó đặt từng chế độ điều khiển | Tốc độ quay đo được tăng theo lệnh; relay và còi tác động; relay đóng cắt đúng ngưỡng | ⟦...⟧ |
| T11 | Chạy bền | Chạy liên tục 72 giờ | Không khởi động lại, bộ nhớ trống không giảm dần | ⟦...⟧ |

### 3.2.1. Kiểm thử tự động trên máy tính

Các khối tính toán của firmware không gọi phần cứng (mục 2.4.1), nên chính mã nguồn đó được biên dịch và chạy trên máy tính với các bộ kiểm thử tự động. Phần phụ thuộc phần cứng được thay bằng bản giả lập trong bộ nhớ (hệ thống file LittleFS, bộ nhớ NVS). Các công cụ phân tích và dịch vụ trên máy chủ cũng có kiểm thử riêng. Toàn bộ chạy bằng một lệnh (`scripts/chay_kiem_thu.bat`), không cần thiết bị.

| Nhóm | Số ca | Nội dung kiểm tra |
|---|---|---|
| Lọc số | 14 | Trung vị, IIR, Kalman, khâu giới hạn tốc độ; giá trị không hợp lệ không làm hỏng trạng thái bộ lọc |
| Dự báo | 22 | Ba bộ dự báo cho kết quả trùng với bản Python trên cùng dữ liệu; chuỗi trung bình phút và xử lý khoảng trống; cảnh báo sớm, quy tắc xác nhận, thời gian tới ngưỡng |
| Cảnh báo | 15 | Tín hiệu còi theo từng mức, lặp lại, tắt còi, tràn bộ đếm thời gian; giữ mức báo động ở "bình thường" trong lúc cảm biến ấm máy sau khi khởi động và theo dõi lại khi hết ấm máy |
| Điều khiển | 7 | Luật hai vị trí, PI và chống bão hòa tích phân, giám sát ngưỡng có vùng trễ |
| Vòng kín | 13 | Một đêm 9 giờ mô phỏng qua chuỗi lọc, dự báo, điều khiển thật của thiết bị, năm chế độ, nhiễu trắng và nhiễu giống số đo thật; giữ quạt tắt khi cảm biến còn ấm máy sau khi khởi động dù CO2 đang cao |
| Lưu đệm | 20 | Gộp theo phút; hàng đợi trên flash qua khởi động lại, mất điện giữa lúc gửi, tràn bộ nhớ, ghi lỗi, bản ghi cụt |
| Bản tin | 8 | Nội dung JSON của ba loại bản tin, kích thước vừa bộ đệm |
| Giao diện | 20 | Vẽ điểm, vòng cung, chữ có dấu tiếng Việt; chống rung nút; chuyển trang; nội dung từng trang |
| **Firmware, tổng** | **119** | |
| Chạy lại số đo thật | 1 | Số đo thô của một ngày đo đi qua đúng chuỗi lọc, cảnh báo, dự báo, còi của thiết bị; chỉ chạy khi có file log (mục 4.7) |
| Công cụ phân tích (Python) | 68 | Đọc log, mô hình dự báo, chấm điểm dự báo và cảnh báo sớm, ước lượng thông gió, phân tích nhiễu, thiết kế và so sánh bộ lọc, chấm thời gian tới ngưỡng, chấm chéo và so sánh giữa các đêm |
| Dịch vụ máy chủ (Python) | 26 | Nhận và lưu bản tin không trùng lặp; dự báo và cảnh báo trên máy chủ |

Tính đến 22/11/2026, tất cả các ca đều đạt (firmware 119, công cụ phân tích 68, dịch vụ máy chủ 26). ⟦Cập nhật lại số ca khi nộp.⟧

Kiểm thử trên máy tính xác nhận phần logic; nó không thay được các phép thử T1–T11 trên thiết bị thật, vì driver cảm biến, WiFi, MQTT và việc ghi flash thật không nằm trong phạm vi của nó.

## 3.3. Bố trí thí nghiệm

- Phòng ngủ 30 m², trần cao 3 m (90 m³), hai người ngủ. Cửa phòng mở ra hành lang trong nhà. ⟦Cửa sổ, điều hòa, vị trí giường.⟧
- Hai bài học về vị trí đặt thiết bị từ đêm đo đầu tiên: không đặt sát máy tính (nhiệt độ đo được cao hơn phòng và số CO2 bị ảnh hưởng bởi người ngồi máy), và không đặt ở chỗ nắng chiếu tới. Từ đêm thứ hai thiết bị được dời sang vị trí khác.
- Phòng không bật điều hòa và nóng lên rõ khi nắng lên: cả hai buổi sáng nhiệt độ đo tăng khoảng 3 °C trong một tiếng rưỡi từ 08:00 (29,8 lên 33,0 °C ngày 20/11), độ ẩm tương đối giảm từ 68 % xuống 61 %. Ngày 20/11 thiết bị không bị nắng chiếu trực tiếp mà mức tăng vẫn như ngày 19/11, nên đây là biến thiên thật của phòng.
- ⟦Mô tả phòng: kích thước, thể tích, cửa, điều hòa, vị trí giường.⟧
- ⟦Vị trí thiết bị: độ cao, khoảng cách tới giường, cách xa luồng gió điều hòa và hơi thở trực tiếp. Sơ đồ mặt bằng.⟧
- ⟦Vị trí quạt thông gió và đường gió.⟧

## 3.4. Kế hoạch đo

| Giai đoạn | Chế độ | Mục đích |
|---|---|---|
| 18/11 – 1/12 | Không điều khiển | Phân tích nhiễu; huấn luyện và kiểm tra mô hình dự báo |
| 2 – 3/12 | Không điều khiển, quạt đã lắp nhưng tắt | Đối chứng cho điều khiển |
| 4 – 5/12 | Hai vị trí | So sánh luật điều khiển |
| 6 – 7/12 | PI | So sánh luật điều khiển |
| 9 – 10/12 | Theo dự báo | So sánh luật điều khiển |
| 11 – 14/12 | Chế độ tốt nhất, trên mạch in | Chạy bền |

Mỗi đêm ghi nhật ký: giờ đi ngủ, giờ dậy, số người, trạng thái cửa và điều hòa, sự kiện bất thường. ⟦Bảng nhật ký các đêm đo đưa vào phụ lục.⟧
