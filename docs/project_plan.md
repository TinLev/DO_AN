# Kế hoạch hoàn thành đồ án

Lập ngày 18/11/2026. Hạn: 25/12/2026 (còn 37 ngày). Tài liệu này thay cho phần tiến độ trong `CAU_TRUC_DE_TAI.md` cũ.

## 0a. Cập nhật ngày 20/11 (mới nhất)

**Số liệu**

- Đêm 1 (18–19/11) đã phân tích trọn: 85 696 mẫu, 23 giờ 48 phút, không mất mẫu. CO2 390 → 1000 ppm (03:13) → 1500 ppm (08:03), ban ngày 1400–1700 ppm.
- Đêm 2 (19–20/11) đã phân tích: 62 934 mẫu, 17 giờ 29 phút. 2 người ngủ, không điều hòa, có quạt, mở cửa, thiết bị đã rời laptop. CO2 đi ngang 920–1080 ppm suốt đêm, không tăng dần.
- Đêm 3 (20–21/11) đang ghi từ 16:29 ngày 20/11.
- Phòng 30 m², trần cao 3 m (90 m³, số đo của người ở phòng). Mọi mô phỏng đã chạy lại với thể tích này.

**Phát hiện từ số liệu thật**

- Mở cửa ra hành lang: 5,9 lần trao đổi không khí mỗi giờ, nhưng CO2 chỉ về 1220 ppm. Quạt thông gió phải lấy gió ngoài trời.
- Phòng không điều hòa nóng lên khoảng 3 °C trong một tiếng rưỡi từ 08:00 khi nắng lên, cả hai buổi sáng, kể cả khi thiết bị không bị nắng chiếu trực tiếp: đây là biến thiên thật của phòng (nhận định "số đo bị lệch do nắng" của ngày 19/11 đã rút lại).
- Số đo CO2 dao động như bước ngẫu nhiên (16 ppm mỗi phút), cùng biên độ cả lúc ngủ lẫn lúc thức, cả khi đã rời laptop. Hệ quả: giữ nguyên giá trị đã gần tối ưu; bộ dự báo xu hướng 10 phút kém hơn 40–175 %; bộ "độ trôi 120 phút" mới tốt hơn 1–7 % tính cả ngày và 10–30 % trong giai đoạn ngủ.
- Với phòng tăng chậm (khoảng 2 ppm mỗi phút), cảnh báo sớm tầm 30 phút gần như chỉ tương đương hạ ngưỡng 60 ppm. Tầm 60–120 phút có triển vọng hơn.
- Điều khiển theo dự báo chỉ giúp ít trong phòng này (vọt lố 23 → 14 ppm; quạt bật sớm hơn khoảng 11 phút).

**Đã làm thêm trong firmware (build được, chưa nạp, chưa chạy trên phần cứng)**

- Bộ dự báo độ trôi (mặc định), quy tắc xác nhận cảnh báo sớm 3 phút.
- Thời gian chạy và nghỉ tối thiểu của quạt áp dụng cả cho luật PI (hết hiện tượng bật tắt 26 lần).
- Còi, lệnh `selftest`, lệnh `mute`; lệnh `frc` chờ đủ 3 phút.
- Kênh TVOC, giao diện màn hình tròn.
- Mã lệnh STCC4 đã đối chiếu với driver chính thức của Sensirion: đúng hết.

- Vùng trễ cảnh báo 100 ppm (trước 50), còi nhắc lại mỗi 30 phút ở mức cảnh báo (trước 1 phút), ước lượng thời gian tới ngưỡng trong 3 giờ trên màn hình.
- Hệ số AR tính lại từ số liệu thật.

**Chạy lại ngày đo đầu qua mã firmware trên máy tính** (không cần board): firmware bản đầu cho 61 lần đổi mức cảnh báo, 63 cảnh báo sớm (42 đúng), 337 đợt còi; firmware hiện tại cho 14 lần đổi mức, 1 cảnh báo sớm (đúng) cho 7 lần mức cảnh báo tăng, 18 đợt còi. Tham số được chọn trên chính ngày này nên con số lạc quan. Ngày đo thứ hai (không dùng để chọn tham số): 6 lần đổi mức, 0 cảnh báo sớm cho 3 lần mức tăng, 3 đợt còi. Con số "9 cảnh báo sớm, 9 đúng" ghi trước đây là sai, do lỗi cảnh báo sớm nhắm vào ngưỡng đang còn chốt; lỗi đã sửa.

**Chấm chéo hai ngày** (hệ số AR lấy từ ngày kia, 2110 điểm): độ trôi 120 phút và AR(5) ngang với giữ nguyên giá trị ở mọi tầm (chênh không quá 1 %, độ trôi kém 6 % ở tầm 5 phút); xu hướng 10 phút kém 44–193 %. Lệnh: `python -m aqm_forecast.cross_session`.

**Nhiễu của cảm biến CO2:** nhiễu trắng không quá 1,4 ppm; dao động thang phút 27–35 ppm, giống nhau ở cả hai đêm dù đêm 2 thiết bị đã rời laptop.

**Tài liệu mới:** phiếu kiểm chứng firmware cho buổi nạp đầu tiên, `docs/logbook/firmware_bringup.md`.

**Kiểm thử tự động:** firmware 119 (một ca chạy lại số liệu thật, cần biến môi trường), phân tích 68, đám mây 26. Mạch in V2: 0 lỗi.

**Rủi ro cần nêu với thầy**

- Phần "dự báo phục vụ cảnh báo sớm" trong tên đề tài cho lợi ích nhỏ trên số liệu hiện có. Hướng xử lý: thu nhiều đêm, tách chế độ (ngủ đóng kín, ban ngày), thử tầm dự báo dài hơn, và trình bày trung thực giới hạn do dao động của số đo.
- Chưa có thiết bị chuẩn để biết dao động 16 ppm mỗi phút là của không khí hay của cảm biến.

**Quyết định ngày 21/11:** hoãn trang web xem trực tiếp trên thiết bị (WebSocket). Lý do: không nằm trong tên đề tài, đã có màn hình tại chỗ và Grafana, việc nạp và kiểm chứng firmware trên board gấp hơn. Chỉ làm lại nếu bản Docker trên laptop không chạy được để dự phòng lúc bảo vệ không có mạng. Chưa có mã nào cho phần này.

**Việc cần bạn làm (bổ sung cho bảng bên dưới)**

| Việc | Ghi chú |
|---|---|
| Cho biết đêm 2 mở cửa nào; 10:35 ngày 20/11 mở gì (CO2 tụt 965 → 775 ppm) | Điền vào `docs/logbook/2026-11.md` |
| Một lần mở cửa sổ ra ngoài trời 30–45 phút, ghi giờ | Để có mức CO2 khi đổi với không khí sạch |
| Một đêm đóng kín cửa, thiết bị ở chỗ mới | Đêm huấn luyện dự báo đúng kịch bản |

## 0. Cập nhật ngày 19/11

Những thay đổi so với bản lập ngày 18/11; các mục phía dưới giữ nguyên trừ khi được nhắc ở đây.

**Đã xong sớm hơn kế hoạch**

- Đêm đo đầu tiên bắt đầu 22:57 ngày 18/11 (ghi qua USB, firmware bản đầu).
- Mã cho mọi khối phần mềm đã có: lưu đệm, WiFi/MQTT/TLS, dự báo trên thiết bị, năm luật điều khiển CO2, dịch vụ đám mây, LSTM, công cụ phân tích, script MATLAB, bản thảo ba phần đầu của báo cáo.
- 109 kiểm thử tự động chạy trên máy tính (firmware 70, phân tích 18, đám mây 21).

**Thay đổi thiết kế rút ra từ số liệu thật**

- Nhiễu ngẫu nhiên của cảm biến CO2 rất nhỏ (dưới khoảng 2 ppm); nhiễu chi phối là các đợt vọt do hơi thở gần cảm biến. Đã thêm khâu giới hạn tốc độ thay đổi trước bộ lọc Kalman. Tham số Kalman sẽ chỉnh lại sau khi phân tích trọn đêm.
- Bản ghi gộp mỗi phút lấy trung bình từ tín hiệu đã lọc.
- Thiết bị phải đặt cách laptop ít nhất 1 m và cách người nằm 1,5–2 m.

**Quyết định mới**

- Triển khai đám mây: AWS IoT Core và một máy ảo EC2 chạy Docker, dùng tín dụng miễn phí của tài khoản mới. Hướng dẫn: `cloud/aws/DEPLOYMENT.md`.
- Vòng điều khiển CO2 có năm chế độ: tắt, hai vị trí, PI, hai vị trí theo dự báo, PI theo dự báo. Lịch đo điều khiển (mục 4) cần thêm hai đêm cho chế độ PI theo dự báo, lùi giai đoạn chạy bền tương ứng.

**Việc đang chờ, theo thứ tự**

| Việc | Ai | Ghi chú |
|---|---|---|
| Điền nhật ký đêm 18/11 (`docs/logbook/2026-11.md`): giờ ngủ, số người, cửa, điều hòa | Bạn | Không có thì không giải thích được đồ thị |
| Phân tích trọn đêm đầu tiên | Claude | Sau khi dừng ghi log |
| Mua cáp USB dài 2–3 m, cùng đơn linh kiện ở mục 5 | Bạn | Thêm cục sạc USB 5 V |
| Tạo tài khoản AWS (gói Free), tìm WiFi 2,4 GHz | Bạn | Thẻ Visa đã có |
| Một buổi ban ngày: nạp firmware mới, kiểm chứng trên board, đưa lên AWS | Cả hai | Khoảng 2–3 giờ |
| Cài Git, chép bản sao lưu ra ngoài máy | Bạn | Hiện chưa có quản lý phiên bản |
| Chạy bốn script MATLAB trên máy có MATLAB | Bạn | Cần cho chương lọc số |
| Hỏi thầy về mạch in | Bạn | Trước 27/11 |

**Câu hỏi còn mở từ số liệu**

- Trong lúc ngủ, CO2 dao động ±50 ppm theo chu kỳ khoảng 10–20 phút và đi cùng chiều với nhiệt độ (hệ số tương quan khoảng 0,6). Chưa rõ đó là không khí thay đổi thật (điều hòa đóng ngắt) hay do cảm biến dẫn nhiệt nhạy với nhiệt độ. Cần một đêm đặt thiết bị xa laptop để phân biệt.
- Tốc độ tăng CO2 lúc ngủ chỉ khoảng 95 ppm mỗi giờ, thấp hơn nhiều so với mô hình phòng kín 30 m³ hai người. Cần biết thể tích phòng, số người và mức độ kín thực tế.

## 1. Phạm vi đã chốt

| Thành phần trong đề tài | Nội dung |
|---|---|
| Giám sát | CO2 (STCC4), nhiệt độ và độ ẩm (SHT30), bụi (APM2000), áp suất (BMP280), có người (LD2410) |
| IoT | WiFi, MQTT, lưu đệm trên flash khi mất mạng, gửi bù |
| Điện toán đám mây | Docker Compose (broker, lưu trữ, Grafana, dịch vụ dự báo), chạy trên laptop và trên AWS |
| Lọc số | Kalman, trung vị, FIR, IIR; phân tích nhiễu và thiết kế bằng MATLAB |
| Dự báo chuỗi thời gian | Mô hình nền, AR/ARX, LSTM; AR chạy trên thiết bị |
| Cảnh báo sớm | Ngưỡng có vùng trễ, cảnh báo theo dự báo; còi, màn hình, Telegram |
| Điều khiển (thầy yêu cầu thêm) | Vòng 1: CO2 – quạt PWM. Vòng 2: bụi – relay máy lọc. Vòng 3: độ ẩm – relay |
| Sản phẩm | Thiết bị trình diễn trên mạch in, hộp thử nghiệm, báo cáo, slide |

Vòng 3 tạm lấy là độ ẩm qua relay. Nếu đổi sang nhiệt độ qua hồng ngoại điều hòa thì cộng thêm 2–3 ngày ở tuần 2.

## 2. Hiện trạng (18/11)

| Hạng mục | Trạng thái |
|---|---|
| Lấy mẫu, lọc, cảnh báo ngưỡng; CO2 và SHT30 | Chạy trên thiết bị |
| Lưu đệm, WiFi, MQTT, gửi bù | Biên dịch được, chưa nạp |
| Công cụ đọc log, mô hình nền, khung đánh giá | Chạy trên số liệu mô phỏng |
| APM2000 | Chưa giao tiếp được |
| Áp suất, LD2410, đồng hồ thực, màn hình, quạt, relay | Chưa có linh kiện |
| Điều khiển, đám mây, MATLAB, LSTM, dự báo trên thiết bị, mạch in, báo cáo | Chưa làm |
| Số liệu thật | Chưa có đêm nào |

## 3. Lịch theo tuần

### Tuần 1 (18–24/11): số liệu và nền tảng

| Việc | Ai | Xong khi |
|---|---|---|
| Đặt toàn bộ linh kiện còn thiếu (mục 5) trong ngày 18–19/11 | Bạn | Có mã đơn hàng |
| Ghi log CO2 mỗi đêm, kèm nhật ký (giờ ngủ, số người, cửa, điều hòa) | Bạn | Mỗi sáng có một file log |
| Nạp và kiểm chứng firmware lưu đệm | Cả hai | Log có `# stored aggregate`, nhấn RST không mất bản ghi |
| Cung cấp WiFi 2,4 GHz, cài Docker Desktop | Bạn | Thiết bị gửi được bản tin tới broker trên laptop |
| Thử gửi bù: tắt WiFi 10 phút rồi bật lại | Cả hai | Bản ghi về đủ, `pending` về 0 |
| Viết module điều khiển (vùng trễ, PI, quạt PWM, relay), chạy với số liệu giả lập | Claude | Biên dịch được, log giả lập cho thấy vòng kín ổn định |
| Bảng phân chân ESP32-S3 và danh mục linh kiện | Claude | `docs/interfaces/pin_assignment.md`, `hardware/bom` |
| Dịch vụ nhận dữ liệu và lưu trữ trong Docker, Grafana | Claude | Dashboard hiện số liệu trực tiếp |
| Chẩn đoán APM2000 khi có đồng hồ đo | Cả hai | Có số bụi, hoặc kết luận đổi trả |
| Phân tích đêm số liệu đầu tiên | Claude | Hình tổng quan, nhận xét về nhiễu |

### Tuần 2 (25/11–1/12): chốt phần cứng và vẽ mạch

| Việc | Ai | Xong khi |
|---|---|---|
| Lắp linh kiện mới lên breadboard, viết driver (BMP280, LD2410, đồng hồ thực, màn hình, quạt, relay) | Cả hai | Tất cả module chạy cùng lúc |
| **27/11: chốt phần cứng**, không đổi linh kiện sau mốc này | Bạn | Bảng phân chân được duyệt |
| Vẽ sơ đồ nguyên lý và mạch in (KiCad), Claude kiểm tra | Bạn | File Gerber |
| Giao diện trên màn hình: số đo, đồ thị CO2 kèm đường dự báo, trạng thái cơ cấu | Claude | Hiển thị đúng trên thiết bị |
| MATLAB: đặc tính nhiễu, thiết kế và so sánh bộ lọc, xuất hệ số | Claude viết, bạn chạy | Hình và bảng cho chương lọc số |
| Huấn luyện AR/ARX trên khoảng 10 đêm số liệu thật | Claude | Bảng MAE/RMSE thật |
| Dự báo AR trên thiết bị, cảnh báo sớm | Claude | Thiết bị in dự báo 15 và 30 phút |

### Tuần 3 (2–8/12): điều khiển, đám mây thật, LSTM

| Việc | Ai | Xong khi |
|---|---|---|
| **2/12: đặt mạch in** | Bạn | Có mã đơn hàng |
| Thực nghiệm điều khiển CO2 trên breadboard (lịch đêm ở mục 4) | Bạn | Mỗi luật có ít nhất một đêm |
| Vòng bụi và vòng độ ẩm: thử đóng cắt | Cả hai | Relay đóng cắt đúng ngưỡng, có vùng trễ |
| Triển khai lên AWS, kết nối TLS; cảnh báo Telegram | Bạn tạo tài khoản, Claude cấu hình | Thiết bị gửi dữ liệu lên AWS, điện thoại nhận cảnh báo |
| LSTM (có và không có tín hiệu có người), so sánh với AR | Claude | Bảng so sánh cuối cùng |
| Điều khiển theo dự báo trên thiết bị | Claude | Quạt bật trước khi CO2 vượt ngưỡng |
| Viết báo cáo: tổng quan, cơ sở lý thuyết, thiết kế | Bạn, Claude hỗ trợ | Bản nháp 3 chương đầu |

### Tuần 4 (9–15/12): mạch in và đo đạc

| Việc | Ai | Xong khi |
|---|---|---|
| Nhận mạch, hàn, kiểm tra từng khối | Bạn | Mạch in chạy như breadboard |
| Đêm điều khiển theo dự báo; chạy bền 72 giờ | Bạn | Log đủ, không treo |
| Thử mất mạng và mất điện có chủ đích | Cả hai | Số liệu về đủ sau khi khôi phục |
| Đánh giá cảnh báo sớm và so sánh ba luật điều khiển | Claude | Bảng và hình kết quả |
| Vỏ hộp, hộp thử nghiệm cho buổi trình diễn | Bạn | Lắp hoàn chỉnh |
| Viết báo cáo: thi công, kết quả | Bạn, Claude hỗ trợ | Bản nháp đầy đủ |

### Tuần 5 (16–22/12): hoàn thiện

| Việc | Ai | Xong khi |
|---|---|---|
| Sửa báo cáo theo góp ý của thầy, dàn trang theo mẫu khoa | Bạn | Bản nộp |
| Slide, kịch bản trình diễn, video dự phòng | Bạn, Claude hỗ trợ | Tập trình diễn được 2 lần không lỗi |
| Đóng băng mã nguồn, ghi nhãn phiên bản | Claude | Thiết bị chạy bản cuối |

23–24/12 để dự phòng. 25/12 là hạn.

## 4. Lịch dùng các đêm đo

Điều khiển làm thay đổi diễn biến CO2, nên số liệu huấn luyện dự báo và số liệu đánh giá điều khiển phải tách riêng.

| Đêm | Chế độ | Dùng cho |
|---|---|---|
| 18/11 – 1/12 (14 đêm) | Không điều khiển | Phân tích nhiễu, huấn luyện và kiểm tra mô hình dự báo |
| 2–3/12 | Không điều khiển, có quạt lắp sẵn nhưng tắt | Đối chứng cho điều khiển |
| 4–5/12 | Đóng cắt có vùng trễ | So sánh luật |
| 6–7/12 | PI điều tốc | So sánh luật |
| 9–10/12 | Điều khiển theo dự báo | So sánh luật |
| 11–14/12 | Chế độ tốt nhất, trên mạch in | Chạy bền, số liệu trình diễn |

## 5. Linh kiện cần đặt ngay

| Món | Dùng cho |
|---|---|
| Đồng hồ đo điện | Chẩn đoán APM2000, kiểm tra mạch in |
| Module chuyển mức I2C 3,3 V – 5 V | APM2000 |
| BMP280 (hàn sẵn chân) | Áp suất |
| LD2410B hoặc LD2410C | Có người |
| DS3231 hoặc PCF8563 | Giờ thật khi mất mạng và mất điện |
| Màn hình TFT 2,4 inch SPI (ILI9341 hoặc ST7789) | Hiển thị |
| Còi chủ động, 2 nút nhấn | Cảnh báo, thao tác |
| Quạt máy tính 12 V 4 dây, 120 mm | Vòng CO2 |
| Adapter 12 V 2 A, mạch hạ áp 12 V xuống 5 V | Nguồn |
| Module relay 2 kênh, cách ly quang, kích 3,3 V | Vòng bụi và vòng độ ẩm |
| Điện trở 4,7 kΩ và 10 kΩ, hàng chân cái, đầu nối | Breadboard và mạch in |
| Hộp nhựa trong 5–10 lít có nắp | Trình diễn |

## 6. Quyết định còn mở

| Quyết định | Hạn | Mặc định nếu không chọn |
|---|---|---|
| Vòng 3: độ ẩm qua relay hay nhiệt độ qua hồng ngoại | 20/11 | Độ ẩm qua relay |
| Chỗ đặt quạt thông gió trong phòng ngủ | 24/11 | Chỉ chứng minh trên hộp thử nghiệm |
| Nơi lưu dữ liệu trên đám mây: cơ sở dữ liệu chuỗi thời gian trong Docker, hay DynamoDB | 22/11 | Cơ sở dữ liệu chuỗi thời gian trong Docker, chạy trên máy ảo AWS |
| Có đưa mô hình vật lý cân bằng khối của phòng vào so sánh không | 30/11 | Không |
| 25/12 là hạn nộp hay ngày bảo vệ | Sớm nhất có thể | Coi là hạn nộp báo cáo và sản phẩm |
| Xưởng đặt mạch in | 28/11 | Xưởng trong nước, giao trong 7 ngày |

## 7. Rủi ro và phương án lùi

| Rủi ro | Dấu hiệu | Phương án |
|---|---|---|
| Linh kiện về trễ | Sau 26/11 chưa đủ hàng | Chốt mạch in với module đã có, phần còn lại nối dây ngoài |
| Mạch in lỗi hoặc về trễ | Sau 13/12 chưa chạy | Bảo vệ bằng breadboard, mạch in đưa vào báo cáo như bản thiết kế |
| APM2000 không cứu được | Đo ra cảm biến lỗi | Đổi trả hoặc mua PMS7003; vòng bụi trình diễn bằng số liệu giả lập |
| Số liệu thật quá ít hoặc nhiều lỗ | Dưới 7 đêm sạch vào 1/12 | Bỏ LSTM trên thiết bị, giữ AR; LSTM chỉ so sánh ngoại tuyến |
| Không có WiFi 2,4 GHz ổn định | Thiết bị rớt mạng liên tục | Phát WiFi từ điện thoại; lưu đệm vẫn bảo toàn số liệu |
| Thiếu thời gian | Trễ quá 3 ngày so với lịch | Cắt theo thứ tự: hồng ngoại điều hòa, vòng LED, trang web trên thiết bị, LSTM, triển khai AWS (giữ bản Docker trên laptop) |

Không cắt: thu số liệu hằng đêm, lọc số, dự báo AR, cảnh báo sớm, vòng điều khiển CO2, báo cáo.

## 8. Việc mỗi ngày

- Sáng: dừng ghi log, ghi nhật ký đêm, báo Claude để phân tích.
- Tối: kiểm tra thiết bị đang chạy, bắt đầu ghi log trước khi ngủ.
- Mỗi chủ nhật: đối chiếu với lịch ở mục 3, cập nhật trạng thái trong `README.md`.
