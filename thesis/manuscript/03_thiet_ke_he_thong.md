# Chương 2. Phân tích và thiết kế hệ thống

## 2.1. Yêu cầu của hệ thống

### 2.1.1. Yêu cầu chức năng

| Mã | Yêu cầu |
|---|---|
| F1 | Đo CO2, bụi PM1.0/PM2.5/PM10, TVOC, nhiệt độ và độ ẩm |
| F2 | Lọc nhiễu tín hiệu CO2, bụi và TVOC ngay trên thiết bị |
| F3 | Cảnh báo tại chỗ theo ba mức khi CO2 hoặc TVOC vượt ngưỡng; hiển thị số đo và dự báo trên màn hình của thiết bị |
| F4 | Dự báo CO2 trong 15 và 30 phút tới, cảnh báo sớm khi dự báo chạm ngưỡng |
| F5 | Gửi số liệu lên máy chủ; lưu trữ, hiển thị trên giao diện web, gửi cảnh báo tới điện thoại |
| F6 | Điều khiển quạt thông gió theo CO2; đóng cắt máy lọc không khí theo bụi và thiết bị hút ẩm theo độ ẩm |

### 2.1.2. Yêu cầu phi chức năng

| Mã | Yêu cầu | Chỉ tiêu |
|---|---|---|
| N1 | Chu kỳ lấy mẫu ổn định | 1 giây, sai lệch thời điểm lấy mẫu dưới 50 ms |
| N2 | Số liệu lên máy chủ kịp thời | Một bản tin mỗi 5 giây khi có mạng |
| N3 | Không mất số liệu đã đo khi mất mạng | Lưu được tối thiểu 10 ngày mất mạng liên tục; gửi bù đầy đủ khi có mạng lại |
| N4 | Không mất số liệu đã lưu khi mất điện | Số liệu lưu trên bộ nhớ không bay hơi |
| N5 | Hoạt động liên tục | Chạy 72 giờ không treo, không khởi động lại ngoài ý muốn |
| N6 | Thay được cảm biến | Thêm hoặc đổi loại cảm biến không phải sửa các khối xử lý phía sau |

Thiết bị dùng nguồn lưới qua adapter; không yêu cầu tiếp tục đo khi mất điện.

## 2.2. Kiến trúc tổng thể

Hệ thống gồm ba tầng:

1. **Thiết bị:** cảm biến, vi điều khiển ESP32-S3, cơ cấu chấp hành, hiển thị. Mọi xử lý cần đáp ứng nhanh và cần hoạt động cả khi mất mạng (lọc, cảnh báo tại chỗ, dự báo, điều khiển) đều thực hiện ở đây.
2. **Truyền thông:** WiFi và MQTT giữa thiết bị và máy chủ.
3. **Đám mây:** broker MQTT, cơ sở dữ liệu, dịch vụ nhận dữ liệu, dịch vụ dự báo và cảnh báo, giao diện theo dõi.

![Hình 2.1. Sơ đồ khối hệ thống](../figures/hinh_2_1_so_do_khoi.png)

*Hình 2.1. Sơ đồ khối hệ thống.* ⟦Hình sinh từ `thesis/figures/make_diagrams.py`; sửa ở đó nếu phần cứng còn đổi trước ngày chốt 27/11.⟧

Nguyên tắc phân chia: thiết bị tự chủ. Mất mạng chỉ làm mất khả năng theo dõi từ xa trong thời gian đó, còn các chức năng đo, cảnh báo và điều khiển vẫn hoạt động, và số liệu được gửi bù sau.

## 2.3. Thiết kế phần cứng

### 2.3.1. Lựa chọn linh kiện

| Khối | Linh kiện | Giao tiếp | Lý do chọn |
|---|---|---|---|
| Vi điều khiển | ESP32-S3-DevKitC-1 | – | Hai nhân, có WiFi, đủ bộ nhớ flash cho lưu đệm, hỗ trợ FreeRTOS |
| CO2 | Sensirion STCC4 (module DFRobot SEN0678) | I2C | Đo trực tiếp CO2, nhỏ, có sẵn trên thị trường; nhược điểm là sai số lớn hơn loại quang |
| Nhiệt độ, độ ẩm | Sensirion SHT30, dạng đầu dò có dây | I2C | Đặt được xa mạch để tránh ảnh hưởng nhiệt từ linh kiện |
| Bụi | ASAIR APM2000 | I2C | Đo PM1.0/PM2.5/PM10, chu kỳ 1 giây |
| TVOC | ASAIR AGS10 (module MKE-S17) | I2C riêng, 15 kHz | Cho số đo theo ppb, giao thức đơn giản, có sẵn trên thị trường |
| Hiển thị | Màn hình TFT tròn 1,28 inch, 240×240, điều khiển GC9A01 | SPI | Hợp với cách trình bày dạng mặt đồng hồ: số CO2 lớn và vòng màu theo mức cảnh báo; dùng điện áp 3,3 V |
| Thông gió | Quạt 12 V loại 4 dây | PWM, xung tốc độ | Điều tốc trực tiếp bằng PWM, có phản hồi tốc độ |
| Đóng cắt | Module relay 2 kênh có cách ly quang | Ngõ ra số | Điều khiển máy lọc không khí và thiết bị hút ẩm |

⟦Cập nhật bảng khi chốt phần cứng (27/11). Ghi rõ linh kiện nào đã thử nghiệm, linh kiện nào thay đổi so với dự kiến và lý do: SCD41 và PMS5003 không mua được nên thay bằng STCC4 và APM2000; SGP41 được thay bằng AGS10. Tính đến 19/11 mới có STCC4 và SHT30 đã chạy thử; APM2000 đã có nhưng chưa nhận diện được trên bus (chưa đo được nguồn 5 V và mức tín hiệu); AGS10 và màn hình đã đặt mua, chưa về.⟧

Ba khối có trong phương án ban đầu được bỏ để giảm chi phí vì không bắt buộc với mục tiêu của đề tài: cảm biến áp suất, cảm biến phát hiện người và module thời gian thực có pin. Hệ quả: mô hình dự báo không có đầu vào "có người", và dấu thời gian phụ thuộc vào đồng bộ giờ qua mạng (mục 2.5.4). Phần mềm vẫn giữ sẵn các trường áp suất và có người trong bản ghi đo, nên có thể bổ sung cảm biến sau mà không đổi định dạng dữ liệu.

### 2.3.2. Nguồn

Adapter 12 V cấp trực tiếp cho quạt và cho mạch hạ áp 12 V xuống 5 V. Đường 5 V cấp cho board ESP32-S3, cảm biến bụi, cảm biến TVOC và cuộn dây relay. Đường 3,3 V lấy từ ổn áp trên board ESP32-S3, cấp cho các cảm biến I2C còn lại. ⟦Tính dòng tiêu thụ từng đường và chọn công suất mạch hạ áp.⟧

### 2.3.3. Phân chân và ghép nối mức điện áp

Bảng phân chân đầy đủ ở Phụ lục ⟦...⟧ (file `docs/interfaces/pin_assignment.md`). Các nguyên tắc:

- Tránh các chân định cấu hình khi khởi động, chân USB, chân nối bộ nhớ ngoài và chân UART dùng để nạp.
- Chân vi điều khiển chỉ chịu 3,3 V. Bus I2C được kéo lên 3,3 V; cảm biến bụi dùng nguồn 5 V được nối qua ⟦mạch chuyển mức⟧.
- Cảm biến TVOC chỉ làm việc với I2C tốc độ không quá 15 kHz, nên được nối vào bộ điều khiển I2C thứ hai của ESP32-S3; bus chính của các cảm biến còn lại giữ tốc độ 100 kHz.
- Chân điều tốc của quạt được quạt kéo lên 5 V bên trong, nên được lái qua một transistor NPN; chân xung tốc độ là cực hở, được kéo lên 3,3 V.

### 2.3.4. Sơ đồ nguyên lý và mạch in

Phần cứng được ghép trên một bo mạch đế hai lớp kích thước 100 × 80 mm, linh kiện xuyên lỗ. Board ESP32-S3 và các mô-đun cắm qua hàng rào chân bước 2,54 mm nên thay thế được từng phần. Sơ đồ nguyên lý ở Hình 2.3, mạch in ở Hình 2.4 đến Hình 2.7.

![Hình 2.3. Sơ đồ nguyên lý bo mạch đế](../figures/hinh_2_3_so_do_nguyen_ly.png)

*Hình 2.3. Sơ đồ nguyên lý bo mạch đế.*

![Hình 2.4. Mô hình 3D của bo mạch đế, mặt trên](../figures/hinh_2_4_mach_in_3d_mat_tren.png)

*Hình 2.4. Mô hình 3D của bo mạch đế, mặt trên.*

![Hình 2.5. Lớp đồng mặt trên](../figures/hinh_2_5_mach_in_lop_dong_tren.png)

*Hình 2.5. Lớp đồng mặt trên.*

![Hình 2.6. Lớp đồng mặt dưới](../figures/hinh_2_6_mach_in_lop_dong_duoi.png)

*Hình 2.6. Lớp đồng mặt dưới (nhìn từ mặt dưới).*

![Hình 2.7. Bố trí linh kiện và chữ in](../figures/hinh_2_7_mach_in_bo_tri.png)

*Hình 2.7. Bố trí linh kiện và chữ in trên bo.*

Các nguyên tắc bố trí:

- Phần nguồn (jack 12 V, cầu chì tự phục hồi, đi-ốt chống ngược cực, mạch hạ áp xuống 5 V) và các đầu nối quạt, relay, còi, màn hình nằm bên trái board ESP32-S3.
- Đầu nối của cảm biến CO2, cảm biến nhiệt độ – độ ẩm và cảm biến VOC nằm ở mép phải, xa mạch hạ áp và ESP32 là hai nguồn nhiệt. Cảm biến VOC có phần tử nung nóng nên đầu nối của nó cách đầu nối cảm biến nhiệt độ 38 mm.
- Đầu ăng-ten của ESP32-S3 đặt sát mép bo, vùng mạch in bên dưới ăng-ten không có đồng.
- Đường 12 V và 5 V rộng 1,0 mm, đường tín hiệu 0,3 mm, khoảng hở 0,25 mm, phủ đồng nối đất cả hai mặt.
- Mỗi mức điện áp 12 V, 5 V, 3,3 V và đất có một điểm đo; tên và thứ tự chân của từng hàng chân được in lên bo.

Bản vẽ đã qua kiểm tra luật điện (ERC) và luật thiết kế mạch in (DRC) của KiCad mà không có lỗi, và danh sách nối dây xuất ra được đối chiếu tự động với bảng nối dây thiết kế.

⟦Các hình trên là bản V1 DRAFT: kích thước và thứ tự chân của các mô-đun chưa được đo trên linh kiện thật (`hardware/kicad/aqm_carrier_v1/phieu_do_linh_kien.md`). Sau khi đo và chạy lại `rebuild.ps1`, các hình được ghi đè; kiểm lại con số 38 mm và mô tả bố trí. Thêm ảnh chụp bo thật sau khi hàn.⟧

## 2.4. Thiết kế phần mềm nhúng

### 2.4.1. Cấu trúc mã nguồn

Mã nguồn chia thành các thư viện theo chức năng. Các thư viện tính toán thuần (lọc, dự báo, cảnh báo, điều khiển) không gọi phần cứng, nên kiểm tra được độc lập và đối chiếu được với kết quả tính trên máy tính.

| Thư viện | Trách nhiệm |
|---|---|
| `core` | Kiểu dữ liệu dùng chung (bản ghi đo, lệnh chấp hành), bộ đệm vòng, nguồn thời gian |
| `drivers` | Driver từng cảm biến và cơ cấu chấp hành; lớp gom cảm biến; nguồn số liệu giả lập |
| `signal_processing` | Bộ lọc trung vị, FIR, IIR, Kalman |
| `forecasting` | Chuỗi trung bình theo phút, bộ dự báo xu hướng và AR |
| `alerting` | Giám sát ngưỡng có vùng trễ, cảnh báo sớm |
| `control` | Bộ điều khiển hai vị trí và PI |
| `storage` | Gộp số liệu, hàng đợi bền trên flash |
| `connectivity` | WiFi, đồng bộ thời gian, MQTT, định dạng bản tin, gửi bù |
| `hmi` | Phông chữ, vùng vẽ trong bộ nhớ, các trang màn hình, xử lý nút bấm |

Lớp gom cảm biến tự dò các cảm biến trên bus lúc khởi động. Đại lượng nào không có cảm biến thì được ghi nhận là "không có giá trị" và các khối phía sau bỏ qua nó, nên thiết bị vẫn chạy khi thiếu một cảm biến (yêu cầu N6). Một nguồn số liệu giả lập, mô phỏng phòng theo phương trình cân bằng khối ở mục 1.1.2 và có phản ứng với quạt, cho phép chạy thử toàn bộ chuỗi xử lý khi chưa có phần cứng.

### 2.4.2. Các tác vụ

| Tác vụ | Ưu tiên | Chu kỳ | Việc làm |
|---|---|---|---|
| Lấy mẫu | 3 (cao nhất) | 1 giây, theo mốc tuyệt đối | Đọc tất cả cảm biến, gửi bản ghi vào hàng đợi |
| Xử lý | 2 | Theo từng mẫu | Lọc, giám sát ngưỡng, dự báo, điều khiển, in log |
| Lưu trữ | 1 | Theo từng mẫu | Gộp theo phút, ghi flash khi mất mạng |
| Truyền thông | 1 | 200 ms | Duy trì WiFi và MQTT, gửi bản tin trực tiếp, gửi bù |
| Hiển thị | 1 | 10 ms (đọc nút) | Đọc hai nút bấm, vẽ lại màn hình khi số liệu hoặc trang thay đổi |

![Hình 2.2. Các tác vụ của phần mềm nhúng](../figures/hinh_2_2_tac_vu_firmware.png)

*Hình 2.2. Các tác vụ của phần mềm nhúng và luồng dữ liệu giữa chúng.*
### 2.4.3. Giao diện trên thiết bị

Màn hình tròn hiển thị bốn trang, chuyển bằng nút bấm:

| Trang | Nội dung |
|---|---|
| CO2 (trang chính) | Số CO2 cỡ lớn, vòng cung có màu theo mức cảnh báo, giá trị dự báo cho 15 phút tới, dòng cảnh báo sớm (nhấp nháy) hoặc, khi chưa có cảnh báo, ước lượng thời gian tới ngưỡng kế tiếp trong vòng 3 giờ (ví dụ "1000 sau 1 h 50") |
| Nhiệt độ, độ ẩm | Hai số đo |
| Bụi, TVOC | PM2.5 và TVOC |
| Hệ thống | Trạng thái WiFi, số bản ghi đang chờ gửi bù |

Nút thứ nhất chuyển sang trang kế tiếp, nút thứ hai về trang chính. Sau 30 giây không bấm nút, màn hình tự về trang chính; khi CO2 lên mức cảnh báo, màn hình cũng tự chuyển về trang chính và vòng cung nhấp nháy. Đồ thị theo thời gian không vẽ trên thiết bị mà xem trên giao diện web (mục 2.6).

Còi báo theo mức cảnh báo cao nhất của CO2 và TVOC:

| Sự kiện | Tín hiệu còi |
|---|---|
| Lên mức lưu ý | Một tiếng ngắn |
| Lên mức cảnh báo | Hai tiếng ngắn, nhắc lại mỗi 30 phút |
| Lên mức nguy hiểm | Ba tiếng ngắn, nhắc lại mỗi phút |
| Bắt đầu có cảnh báo sớm (khi mức hiện tại còn bình thường) | Một tiếng dài |

Khi mức cảnh báo giảm, còi không kêu. Bấm nút bất kỳ sẽ tắt còi cho đợt cảnh báo hiện tại; còi kêu lại nếu mức tăng cao hơn, hoặc ở đợt kế tiếp sau khi không khí đã trở về bình thường. Thiết bị đặt trong phòng ngủ nên chức năng tắt còi là cần thiết. Chu kỳ nhắc lại được chọn bằng cách cho số liệu thô của ngày đo đầu tiên chạy qua chính mã nguồn của thiết bị (mục 4.7): ngày đó phòng ở mức cảnh báo 5–6 giờ, nên nhắc lại mỗi phút sẽ cho hơn 300 đợt còi; với 30 phút còn 18 đợt. ⟦Phần còi chưa chạy trên phần cứng.⟧

Lệnh `selftest` trên cổng nối tiếp lần lượt chạy quạt ở ba tốc độ (in ra tốc độ đo được), đóng từng relay một giây, cho còi kêu một tiếng và chuyển qua mọi trang màn hình; dùng để kiểm tra lắp ráp ở mục 3.2.

Mỗi trang được vẽ vào một ảnh 240×240 điểm, 4 bit mỗi điểm (28,8 kB) trong bộ nhớ rồi mới đẩy ra màn hình, nên hình không bị nháy khi vẽ lại. Phần vẽ và phần điều khiển trang không gọi phần cứng, vì vậy kiểm tra được trên máy tính và xuất được ảnh xem trước.

![Hình 2.8. Các trang màn hình](../../docs/hmi/tong_hop.png)

*Hình 2.8. Các trang màn hình, ảnh dựng từ chính mã vẽ của thiết bị.* ⟦Giao diện chưa chạy trên màn hình thật; thay bằng ảnh chụp sau khi lắp. Đánh lại số hình khi chốt.⟧

Tác vụ lấy mẫu có ưu tiên cao nhất và chỉ làm một việc, nên thời điểm lấy mẫu không bị các thao tác chậm (ghi flash vài chục mili giây, kết nối mạng vài giây) làm lệch. Các tác vụ trao đổi qua hàng đợi; khi một tác vụ phía sau bị nghẽn, bản ghi bị bỏ được đếm và báo trong dòng chẩn đoán mỗi phút.

## 2.5. Thiết kế truyền thông và lưu đệm dữ liệu

### 2.5.1. Bản tin MQTT

Bốn chủ đề cho mỗi thiết bị: số liệu trực tiếp (QoS 0, mỗi 5 giây), số liệu gửi bù (QoS 1), sự kiện cảnh báo (QoS 1) và trạng thái trực tuyến (bản tin di chúc, giữ lại). Nội dung là JSON; đại lượng không đo được mang giá trị `null`. Đặc tả đầy đủ ở Phụ lục ⟦...⟧ (`docs/interfaces/mqtt_topics.md`).

Số liệu trực tiếp dùng QoS 0 vì bản tin kế tiếp đến sau 5 giây, gửi lại bản cũ không có ích. Số liệu gửi bù dùng QoS 1 vì mỗi bản ghi là duy nhất.

### 2.5.2. Lưu đệm khi mất mạng

Khi liên kết bị mất, thiết bị vẫn lấy mẫu mỗi giây nhưng chỉ lưu một bản ghi mỗi phút, gồm trung bình, giá trị nhỏ nhất và lớn nhất của 60 mẫu, kèm cờ "đã gộp". Lý do: bộ nhớ flash có hạn và CO2 trong phòng biến thiên chậm so với một phút (mục 1.1.2), nên mức phân giải này giữ được diễn biến của tín hiệu. Mỗi bản ghi 52 byte; vùng lưu đệm chứa được khoảng 10 ngày.

Bản ghi được nối vào các file phân đoạn trên hệ thống file LittleFS, mỗi phân đoạn một giờ. Khi mạng trở lại, thiết bị gửi lần lượt từ bản ghi cũ nhất và chỉ xóa khỏi flash sau khi broker xác nhận. Vị trí đọc không được ghi xuống flash để giảm số lần ghi; hệ quả là sau khi mất điện, tối đa một phân đoạn có thể được gửi lại. Máy chủ xử lý việc này bằng cách coi (thiết bị, thời gian, loại bản ghi) là khóa duy nhất và bỏ qua bản ghi trùng.

### 2.5.3. Khoảng hở khi phát hiện mất kết nối

Thiết bị chỉ biết kết nối đã mất sau khi hết thời gian giữ kết nối của MQTT (15 giây); các bản tin gửi trong khoảng đó không tới nơi. Để không mất số liệu của khoảng này, bản gộp của phút liền trước luôn được giữ lại trong bộ nhớ, và được ghi xuống flash cùng với phút hiện tại nếu phát hiện mất kết nối. Một phút vì thế có thể xuất hiện trên máy chủ ở cả hai dạng trực tiếp và gộp, phân biệt bằng cờ.

### 2.5.4. Dấu thời gian

Thiết bị lấy giờ từ máy chủ thời gian qua mạng. Bản ghi đo khi chưa có giờ mang thời gian tính từ lúc khởi động và số thứ tự lần khởi động; khi có giờ, các bản ghi của lần khởi động hiện tại được quy đổi chính xác trước khi gửi. Trường hợp không quy đổi được là khi thiết bị mất điện trong lúc chưa từng có giờ: các bản ghi đó được gửi kèm thời gian tính từ lúc khởi động và số thứ tự lần khởi động thay cho giờ thật. Một module thời gian thực có pin sẽ loại trừ được trường hợp này, nhưng thiết bị hiện tại không có (mục 2.3.1).

## 2.6. Thiết kế phần đám mây

Năm dịch vụ được đóng gói bằng Docker và khai báo trong một file Docker Compose, nên triển khai giống nhau trên máy tính cá nhân và trên máy ảo đám mây:

| Dịch vụ | Phần mềm | Vai trò |
|---|---|---|
| Broker | Eclipse Mosquitto | Nhận bản tin từ thiết bị |
| Cơ sở dữ liệu | PostgreSQL | Lưu số liệu, sự kiện, dự báo |
| Nhận dữ liệu | Python | Kiểm tra bản tin, ghi vào cơ sở dữ liệu, loại bản ghi trùng |
| Dự báo và cảnh báo | Python | Dự báo mỗi phút, gửi cảnh báo qua Telegram |
| Giao diện | Grafana | Đồ thị số đo, đường dự báo, bảng sự kiện |

Hệ thống có hai cấu hình triển khai dùng chung mã nguồn:

| Thành phần | Cấu hình cục bộ (máy tính trong mạng nhà) | Cấu hình đám mây (AWS) |
|---|---|---|
| Broker MQTT | Mosquitto trong Docker, cổng 1883 | AWS IoT Core, cổng 8883 |
| Bảo mật đường truyền | Không mã hóa, chỉ dùng trong mạng nội bộ | TLS; mỗi thiết bị một chứng chỉ X.509 và khóa riêng |
| Quyền của thiết bị | Không giới hạn | Chính sách IoT: chỉ kết nối đúng tên của mình, chỉ gửi vào chủ đề `aqm/<tên thiết bị>/...` |
| Các dịch vụ còn lại | Docker Compose trên máy tính | Docker Compose trên một máy ảo EC2 (`t3.micro`, vùng Singapore) |
| Truy cập giao diện | Trong mạng nội bộ | Qua Internet, tường lửa chỉ mở cho địa chỉ được phép; cơ sở dữ liệu không mở ra ngoài |

Ở cấu hình đám mây, dịch vụ nhận dữ liệu kết nối tới AWS IoT Core như một máy khách MQTT có chứng chỉ riêng và chỉ có quyền nhận. Nhờ vậy phần lưu trữ, dự báo và giao diện giữ nguyên giữa hai cấu hình; khác biệt chỉ nằm ở broker và lớp bảo mật. Cấu hình cục bộ dùng để phát triển và làm phương án dự phòng khi trình diễn ở nơi không có Internet.

Trên thiết bị, kết nối TLS chỉ được thiết lập sau khi đã đồng bộ thời gian, vì việc kiểm tra hạn hiệu lực của chứng chỉ cần đồng hồ đúng.

⟦Hình 2.w. Sơ đồ triển khai trên AWS. Cập nhật mục này sau khi triển khai thật: loại máy ảo đã dùng, chi phí thực tế, các vấn đề gặp phải.⟧

Dịch vụ nhận dữ liệu kiểm tra từng bản tin trước khi ghi: sai định dạng, thiếu thời gian hoặc thời gian vô lý thì loại. Bản ghi gửi bù không có giờ thật được giữ ở bảng riêng thay vì bỏ đi.

## 2.7. Thiết kế khối lọc số

Quy trình thiết kế:

1. Thu số liệu thô trong điều kiện thực.
2. Tách tín hiệu thành xu hướng và phần dư; coi phần dư là nhiễu đo và xác định phương sai, phân bố, tự tương quan, phổ.
3. Từ phương sai nhiễu $R$ và mức biến động của xu hướng $Q$, tính hệ số bộ lọc Kalman; thiết kế các bộ lọc FIR và IIR có độ giảm nhiễu tương đương để so sánh.
4. So sánh các bộ lọc trên tín hiệu thử có giá trị thật đã biết và trên số liệu đo.
5. Xuất hệ số sang mã nguồn thiết bị bằng công cụ, không chép tay.

Cấu hình trên thiết bị: CO2 đi qua khâu giới hạn tốc độ thay đổi rồi tới bộ lọc Kalman vô hướng; bụi PM2.5 dùng bộ lọc trung vị 5 mẫu nối tiếp bộ lọc IIR bậc một, vì tín hiệu bụi có các xung đơn lẻ mà bộ lọc tuyến tính không loại được. TVOC dùng cùng cấu trúc với bụi (trung vị 5 mẫu, rồi IIR bậc một với hệ số 0,15); cảm biến TVOC chỉ cho số đo mới mỗi 2 giây, giữa hai lần đọc thiết bị giữ lại giá trị gần nhất. Mỗi số đo vì vậy xuất hiện hai lần trong chuỗi 1 giây, và cửa sổ trung vị 5 mẫu thực chất nhìn ba số đo liên tiếp: một số đo đột biến đơn lẻ chỉ chiếm hai trong năm vị trí nên vẫn bị loại, còn hai số đo đột biến liên tiếp (4 giây) thì đi qua. ⟦Cấu hình cho bụi và TVOC là dự kiến, chưa có số liệu đo thật của hai cảm biến này để kiểm chứng.⟧ Giá trị không hợp lệ không được đưa vào bộ lọc để không làm hỏng trạng thái của nó.

### 2.7.1. Khâu giới hạn tốc độ thay đổi cho CO2

Thiết kế ban đầu chỉ dùng bộ lọc Kalman cho CO2. Số liệu đêm đo đầu tiên (18/11) cho thấy giả thiết đằng sau thiết kế đó không đúng với thực tế:

- Khi phòng yên, nhiễu của cảm biến rất nhỏ, độ lệch chuẩn khoảng 2,5 ppm.
- Nhiễu chi phối là các đợt vọt cục bộ: mỗi khi có người ở gần và thở về phía cảm biến, số đo tăng hàng nghìn ppm trong vài giây rồi trở về sau 20–90 giây. Trong 140 phút đầu có tám đợt như vậy, phần lớn kèm độ ẩm tăng 2–9 %.
- Bộ lọc Kalman, cũng như mọi bộ lọc thông thấp tuyến tính, bị các đợt này kéo theo: đầu ra lên tới 11100 ppm và vượt ngưỡng 1000 ppm sáu lần, trong khi mức nền của phòng chỉ 380–600 ppm.

Cách xử lý dựa trên một ràng buộc vật lý. Theo phương trình cân bằng khối ở mục 1.1.2, CO2 của cả phòng không thể tăng nhanh hơn $nG/V$; với hai người ngủ trong phòng thử nghiệm (90 m³) là khoảng 0,08 ppm mỗi giây, và ngay cả trong một phòng nhỏ 30 m³ cũng chỉ khoảng 0,25 ppm mỗi giây. Một thay đổi nhanh hơn thế nhiều lần không thể là của cả phòng. Khâu giới hạn tốc độ vì vậy chỉ cho đầu ra đi theo đầu vào tối đa 1 ppm/s khi tăng và 2 ppm/s khi giảm (giảm nhanh hơn vì phòng được mở cửa có thể thoáng nhanh hơn mức nó tích tụ); các thay đổi chậm đi qua nguyên vẹn.

Kết quả trên chính số liệu đêm đó (so với mức nền là trung vị 10 phút):

| Bộ lọc | Giá trị lớn nhất (ppm) | Lệch lớn nhất so với mức nền (ppm) | Số lần vượt 1000 ppm | Sai số hiệu dụng ngoài các đợt vọt (ppm) |
|---|---|---|---|---|
| Không lọc | 16292 | 15889 | 6 | 11,8 |
| Chỉ Kalman | 11102 | 10699 | 6 | 28,1 |
| Giới hạn tốc độ + Kalman | 605 | 88 | 0 | 12,1 |

Trên cả ngày đo (85 696 mẫu, 18/11 22:57 – 19/11 22:46):

| Bộ lọc | Giá trị lớn nhất (ppm) | Lệch lớn nhất so với mức nền (ppm) | Sai số hiệu dụng ngoài các đợt vọt (ppm) |
|---|---|---|---|
| Không lọc | 16292 | 15889 | 12,9 |
| Chỉ Kalman | 11102 | 10699 | 14,8 |
| Giới hạn tốc độ + Kalman | 1702 | 88 | 12,9 |

Giá trị lớn nhất 1702 ppm của chuỗi giới hạn tốc độ + Kalman là mức thật của phòng lúc 16:00, không phải một đợt vọt. Số lần vượt 1000 ppm không được so sánh trên cả ngày, vì từ 03:00 phòng đã thật sự vượt mức này.

Về bộ lọc Kalman: phép đo cho thấy nhiễu trắng của cảm biến không quá 1,4 ppm (mục 4.1), trong khi bộ lọc đang dùng phương sai đo 225 ppm², tức giả định 15 ppm. Bộ lọc vì thế làm mượt nhiều hơn cần thiết, với độ trễ khoảng 8 giây. Độ trễ này không đáng kể so với thang phút của các khối phía sau, nên tham số được giữ nguyên; lý do chính để giữ bộ lọc là nó làm tròn các bậc 1 ppm/giây mà khâu giới hạn tốc độ tạo ra. ⟦Xem lại khi có cảm biến bụi và TVOC thật.⟧

![Hình 2.8b. Khâu giới hạn tốc độ trước bộ lọc Kalman](../../analysis/python/figures/device-monitor-261118-225755_spike_filter.png)

*Hình 2.8b. Số đo CO2 thô, "chỉ Kalman" và "giới hạn tốc độ + Kalman" trên một đoạn có đợt vọt do thở gần cảm biến (ngày đo 18/11). Nguồn: `python -m aqm_forecast.spike_filter <log>`.*

Giới hạn của cách làm này: một thay đổi thật nhưng nhanh (ví dụ thí nghiệm thổi hơi vào hộp kín khi trình diễn) cũng bị làm chậm lại theo mức 1 ppm/s; khi cần quan sát các thay đổi như vậy phải xem giá trị đo trực tiếp hoặc nới giới hạn.

**So sánh bốn bộ lọc tuyến tính ứng viên.** Bảng dưới mô tả bốn bộ lọc bằng chỉ tiêu lý thuyết: tần số cắt −3 dB, phần độ lệch chuẩn của nhiễu trắng còn lại ở đầu ra (càng nhỏ càng lọc mạnh), độ trễ ở tần số thấp và thời gian đáp ứng bước lên 90 %. Các tham số đúng bằng tham số chạy trên thiết bị (`firmware/include/app_config.h`).

| Bộ lọc | Tần số cắt −3 dB (Hz) | Phần nhiễu còn lại (× độ lệch chuẩn) | Độ trễ (s) | Lên 90 % (s) |
|---|---|---|---|---|
| Trung bình trượt N=10 | 0,045 | 0,32 | 4,5 | 9 |
| FIR N=21, fc=0,02 Hz | 0,034 | 0,26 | 10,0 | 15 |
| IIR bậc 1, α=0,12 | 0,020 | 0,25 | 7,3 | 18 |
| Kalman xác lập, K=0,125 | 0,021 | 0,26 | 7,0 | 17 |

![Hình 2.9. Đáp ứng biên độ của các bộ lọc](../../analysis/python/figures/filter_magnitude_response.png)

*Hình 2.9. Đáp ứng biên độ (dB) của bốn bộ lọc theo tần số; đường gạch là mức −3 dB.*

![Hình 2.10. Đáp ứng bước của các bộ lọc](../../analysis/python/figures/filter_step_response.png)

*Hình 2.10. Đáp ứng bước của bốn bộ lọc.*

Bộ lọc được chọn là Kalman bậc một: với cùng mức lọc nhiễu (còn khoảng 0,26 lần độ lệch chuẩn) nó có độ trễ nhỏ (7 giây, so với 10 giây của FIR cùng dải thông), chỉ cần một hệ số và một trạng thái, và hệ số của nó suy ra trực tiếp từ phương sai nhiễu nên không phải chọn thủ công. Trung bình trượt có độ trễ nhỏ nhất nhưng lọc nhiễu kém hơn và đáp ứng tần số có các thùy phụ. Nguồn: `python -m aqm_forecast.filter_design` (thay cho script MATLAB `s02` khi máy không cài MATLAB; cùng công thức).

## 2.8. Thiết kế khối dự báo và cảnh báo sớm

Dự báo làm việc trên chuỗi trung bình từng phút của CO2 đã lọc. Chọn bước một phút vì tầm dự báo quan tâm là hàng chục phút, và trung bình một phút loại gần hết nhiễu còn lại. Nếu trong một phút số mẫu hợp lệ không đủ một nửa, lịch sử bị xóa và dự báo tạm ngừng cho tới khi có đủ số liệu liên tục, để mô hình không làm việc trên chuỗi bị thủng.

Ba bộ dự báo được cài trên thiết bị, chọn bằng cấu hình; mỗi phút thiết bị tính đường dự báo 30 phút tới:

| Bộ dự báo | Cách tính | Cần huấn luyện |
|---|---|---|
| Xu hướng ngắn | Đường thẳng bình phương tối thiểu qua 10 phút gần nhất, kéo dài ra | Không |
| Độ trôi dài (mặc định) | Mức hiện tại (trung bình 5 phút) cộng độ trôi tính trên 120 phút, nhân hệ số 0,7 | Không |
| AR trên sai phân | Mô hình tự hồi quy bậc 5 trên độ thay đổi từng phút | Có, hệ số tính ngoại tuyến rồi biên dịch vào thiết bị |

Bộ "độ trôi dài" được thêm sau khi có số liệu thật. Ngày đo đầu tiên (18–19/11) cho thấy độ thay đổi từng phút của CO2 đo được có độ lệch chuẩn khoảng 16 ppm và cộng dồn giống một bước ngẫu nhiên: độ thay đổi sau 5, 15, 30, 60 phút có độ lệch chuẩn 39, 61, 86, 135 ppm, sát với quy luật căn bậc hai của thời gian. Dao động này có mặt suốt ngày đêm với biên độ gần như không đổi, kể cả khi mọi người đang ngủ. Trong điều kiện đó, độ dốc tính trên vài phút chủ yếu là nhiễu: so với cách giữ nguyên giá trị hiện tại, bộ xu hướng 10 phút có sai số lớn hơn 40–175 % ở các tầm 5–60 phút. Lấy độ trôi trên 120 phút và co nó lại bằng hệ số 0,7 cho sai số nhỏ hơn cách giữ nguyên 1–7 % ở tầm 15–60 phút tính trên cả ngày, và 10–30 % trong giai đoạn ngủ khi CO2 tăng đều. Ở ngày đo thứ hai, khi cửa mở và CO2 đi ngang, bộ độ trôi lại kém hơn cách giữ nguyên 4–23 %, còn bộ xu hướng 10 phút kém hơn 48–271 %; bộ độ trôi vì vậy được chọn làm mặc định vì nó không bao giờ sai nhiều, không phải vì nó luôn tốt hơn. ⟦Số liệu hai ngày; mục 4.4 trình bày đầy đủ. Chưa xác định được dao động 16 ppm/phút là của không khí quanh cảm biến hay của chính cảm biến.⟧

Trong hai giờ đầu sau khi khởi động, khi chưa đủ 120 phút lịch sử, độ trôi được tính trên đoạn dài nhất đang có, tối thiểu 30 phút.

Cảnh báo sớm được phát khi giá trị hiện tại còn dưới ngưỡng kế tiếp nhưng đường dự báo chạm ngưỡng đó; thiết bị báo kèm số phút ước tính. Khi ngưỡng đã bị vượt, cảnh báo ngưỡng thông thường tiếp quản. Giám sát ngưỡng dùng vùng trễ 100 ppm: mức cảnh báo chỉ hạ khi giá trị xuống dưới ngưỡng một khoảng bằng vùng trễ. Giá trị ban đầu là 50 ppm; chạy lại ngày đo đầu tiên qua mã nguồn thiết bị cho thấy với 50 ppm mức cảnh báo đổi 30 lần trong ngày vì số đo dao động quanh ngưỡng, với 100 ppm còn 14 lần (mục 4.7).

Hai điều chỉnh được thêm sau khi có số liệu thật:

- **Xác nhận cảnh báo sớm.** Cảnh báo chỉ được phát khi ba lần dự báo liên tiếp (ba phút) cùng cho thấy sẽ chạm cùng một ngưỡng. Số đo dao động ±25 ppm quanh mức của phòng, nên khi phòng nằm sát dưới một ngưỡng, cảnh báo không có xác nhận sẽ bật tắt liên tục.
- **Ước lượng thời gian tới ngưỡng ở tầm dài.** Phòng thử nghiệm tăng khoảng 2 ppm mỗi phút, nên đường dự báo 30 phút chỉ nhìn trước được khoảng 60 ppm. Thiết bị vì vậy còn tính thời gian tới ngưỡng kế tiếp theo độ trôi hiện tại, tới tối đa 180 phút, và hiển thị trên màn hình như một thông tin tham khảo, không kèm còi.

Dịch vụ dự báo trên máy chủ dùng cùng thuật toán với thiết bị, gồm cả quy tắc xác nhận.

Mô hình LSTM dùng để so sánh có cấu trúc như sau:

| Thành phần | Thiết kế |
|---|---|
| Đầu vào | Cửa sổ ⟦30⟧ phút gần nhất; mỗi bước gồm độ thay đổi CO2 trong một phút, mức CO2, và (tùy chọn) tín hiệu có người |
| Chuẩn hóa | Theo trung bình và độ lệch chuẩn của riêng tập huấn luyện |
| Mạng | Một lớp LSTM ⟦32⟧ nơ-ron, một lớp tuyến tính đầu ra |
| Đầu ra | Độ thay đổi CO2 so với hiện tại ở bốn tầm 5, 15, 30, 60 phút, dự báo trực tiếp trong một lần tính |
| Huấn luyện | Hàm mất mát sai số bình phương trung bình, thuật toán Adam; dừng sớm theo phần dữ liệu kiểm định là một phần năm cuối, tính theo thời gian, của tập huấn luyện |

Mạng dự báo độ thay đổi thay vì giá trị tuyệt đối, nên khi chưa học được gì thì đầu ra gần 0, tức trùng với mô hình giữ nguyên giá trị. Dự báo trực tiếp từng tầm tránh được việc sai số cộng dồn qua các bước như ở dự báo đệ quy. ⟦Chốt độ dài cửa sổ và số nơ-ron sau khi thử trên số liệu thật; nêu số tham số của mạng.⟧

## 2.9. Thiết kế khối điều khiển

| Vòng | Đại lượng | Cơ cấu chấp hành | Luật điều khiển |
|---|---|---|---|
| 1 | CO2 | Quạt thông gió, điều tốc PWM 25 kHz | Chọn được: hai vị trí có vùng trễ, PI, hai vị trí theo dự báo, PI theo dự báo |
| 2 | Bụi PM2.5 | Relay máy lọc không khí | Hai vị trí có vùng trễ |
| 3 | Độ ẩm | Relay thiết bị hút ẩm | Hai vị trí có vùng trễ |

Vòng 1 là vòng chính và là đối tượng so sánh ba luật điều khiển:

- **Hai vị trí:** bật quạt ở 1000 ppm, tắt ở 900 ppm.
- **PI:** giá trị đặt 1000 ppm, đầu ra là tốc độ quạt 0–100 %, có chống bão hòa tích phân. Quạt không chạy ổn định ở tốc độ rất thấp nên mọi yêu cầu khác không đều được nâng lên tối thiểu 20 %.
- **Hai vị trí theo dự báo:** luật hai vị trí áp dụng trên giá trị lớn hơn giữa CO2 hiện tại và CO2 dự báo trước 15 phút, nên quạt bật trước khi ngưỡng bị vượt và chỉ tắt khi cả hai đều thấp.
- **PI theo dự báo:** luật PI với sai lệch tính từ giá trị lớn hơn giữa CO2 hiện tại và CO2 dự báo trước 15 phút. Khi CO2 đang tăng, dự báo cao hơn hiện tại nên quạt tăng tốc sớm; khi phòng đã ổn định, dự báo trùng với hiện tại nên giá trị đặt vẫn được giữ đúng, không sinh sai lệch tĩnh.

Hệ số PI ban đầu được chọn bằng mô phỏng vòng kín với mô hình phòng ở mục 1.1.2 : $K_p = 0{,}005$ và $K_i = 4\times10^{-6}$ (đầu ra tính theo phần của tốc độ tối đa, sai lệch tính theo ppm, thời gian tính theo giây).

Thông số phòng dùng trong mô phỏng:

| Thông số | Giá trị | Nguồn |
|---|---|---|
| Thể tích | 90 m³ | Phòng thử nghiệm 30 m², trần cao 3 m |
| Số người | 2, đang ngủ | Thực tế sử dụng |
| CO2 thải ra | 0,013 m³/giờ mỗi người | [KT] |
| Trao đổi không khí khi đóng kín | 0,3 lần/giờ | Bậc độ lớn suy ra từ đêm đo đầu tiên (CO2 tăng 110–160 ppm/giờ); chưa xác định chắc |
| Quạt thêm khi chạy hết cỡ | 0,7 lần/giờ (khoảng 63 m³/giờ) | Giả định, chưa đo ⟦đo trên quạt thật⟧ |
| CO2 ngoài trời | 420 ppm | Giả định |

Với các thông số này, nguồn CO2 vào khoảng 290 ppm/giờ; phòng đóng kín tiến tới khoảng 1380 ppm, và quạt chạy hết cỡ đưa phòng về khoảng 710 ppm. Để giữ 1000 ppm cần quạt chạy khoảng 28 %. ⟦Bản mô phỏng đầu tiên dùng phòng 30 m³; các số dưới đây là của bản chạy lại ngày 20/11 với phòng 90 m³.⟧

Sau đó các chế độ được mô phỏng lại bằng chính mã nguồn của thiết bị (bộ lọc Kalman, khối dự báo, bộ điều khiển, đặc tính quạt), biên dịch chạy trên máy tính và nối với mô hình phòng, cho một đêm 9 giờ có nhiễu đo:

| Chế độ | Đỉnh CO2 (ppm) | Thời gian vượt giá trị đặt (giờ) | Quạt chạy quy đổi (giờ) | Số lần khởi động quạt | Quạt bật lần đầu (phút) |
|---|---|---|---|---|---|
| Không điều khiển | 1330 | 6,2 | 0 | 0 | – |
| Hai vị trí | 997 | 0 | 2,5 | 7 | 141 |
| PI | 1023 | 0 | 1,9 | 2 | 141 |
| Hai vị trí theo dự báo | 973 | 0 | 2,6 | 9 | 126 |
| PI theo dự báo | 1014 | 0 | 1,9 | 2 | 130 |

"Thời gian vượt giá trị đặt" tính khi CO2 cao hơn giá trị đặt quá 50 ppm. Hai luật PI chạy với thời gian chạy tối thiểu 10 phút và nghỉ tối thiểu 5 phút như cấu hình của thiết bị.

![Hình 2.3. Mô phỏng vòng kín năm chế độ điều khiển](../../analysis/python/figures/control_simulation_firmware.png)

*Hình 2.3. Mô phỏng vòng kín năm chế độ điều khiển CO2, chạy bằng mã nguồn của thiết bị. Hai đường PI trong hình là bản chạy không có thời gian chạy tối thiểu; đường CO2 của chúng trùng với bản có thời gian tối thiểu trong bảng.*

Nhận xét từ mô phỏng:

- Phòng lớn nên CO2 tăng chậm: không điều khiển thì sau khoảng 2 giờ 20 phút mới vượt 1000 ppm, và đỉnh cuối đêm là 1330 ppm chứ không tới mức nguy hiểm.
- Luật hai vị trí giữ CO2 không vượt ngưỡng, quạt bật tắt ở công suất tối đa 7 lần trong đêm.
- Luật PI có độ vọt lố khoảng 23 ppm, sau đó giữ đúng giá trị đặt với quạt chạy đều khoảng 28 % và tổng thời gian chạy quy đổi thấp nhất.
- Luật hai vị trí theo dự báo bật quạt sớm hơn luật hai vị trí khoảng 15 phút, nên CO2 không chạm ngưỡng (đỉnh 973 ppm). Cái giá là quạt đóng cắt nhiều hơn (9 lần so với 7) và chạy lâu hơn một chút (2,6 so với 2,5 giờ).
- Luật PI theo dự báo cho quạt tăng tốc sớm khoảng 11 phút, giảm độ vọt lố từ 23 xuống 14 ppm với thời gian chạy quạt gần như không đổi. Lợi ích này nhỏ hơn nhiều so với kết quả của bản mô phỏng phòng 30 m³ (vọt lố 71 xuống 23 ppm): trong phòng lớn CO2 tăng chậm nên luật PI thường vốn đã vọt lố ít. Giá trị của dự báo trong phòng này nằm ở cảnh báo sớm nhiều hơn là ở điều khiển.

Mô phỏng với phòng thật còn làm lộ một hiện tượng mà phòng nhỏ không có. CO2 tiến tới giá trị đặt rất chậm (khoảng 0,03 ppm mỗi giây), nên đầu ra của luật PI nằm lâu quanh mức bắt đầu cho quạt chạy, và nhiễu đo làm quạt bật tắt 28 lần trong giai đoạn này. Cách xử lý: thời gian chạy tối thiểu và nghỉ tối thiểu của quạt (10 phút và 5 phút), trước đây chỉ áp dụng cho các luật hai vị trí, nay áp dụng cả cho trạng thái chạy hay dừng của quạt trong các luật PI. Kết quả là quạt chỉ khởi động hai lần, còn đỉnh CO2 và giá trị cuối không đổi.

Với luật hai vị trí theo dự báo, hai thời gian tối thiểu này không đổi kết quả (9 lần khởi động trong cả hai trường hợp), vì mỗi chu kỳ của quạt vốn đã dài hàng chục phút. Yếu tố chi phối số lần đóng cắt ở đây là độ rộng vùng trễ:

| Ngưỡng tắt (ppm) | Đỉnh CO2 (ppm) | Số lần khởi động quạt | Quạt chạy quy đổi (giờ) |
|---|---|---|---|
| 900 | 973 | 9 | 2,6 |
| 850 | 971 | 5 | 2,9 |
| 800 | 974 | 4 | 3,6 |

Hạ ngưỡng tắt làm giảm số lần đóng cắt nhưng tăng thời gian quạt chạy. Ngưỡng tắt không được đặt thấp hơn mức mà quạt chạy hết cỡ đưa phòng về được (khoảng 710 ppm với thông số giả định), nếu không quạt sẽ không bao giờ tắt. Ngưỡng hợp lý vì vậy phụ thuộc vào năng lực thông gió thực tế của quạt và phải được chọn lại sau khi đo trên phòng thật.

**Kiểm tra với nhiễu giống số đo thật.** Các kết quả trên dùng nhiễu trắng 12 ppm. Số đo thật không như vậy: nó trôi chậm quanh mức của phòng (mục 2.8). Mô phỏng được chạy lại với nhiễu gồm hai thành phần trôi chậm (20 ppm với thời gian tương quan 3 phút, 30 ppm với 30 phút) cộng 2 ppm nhiễu trắng, đi qua đúng chuỗi lọc của thiết bị (giới hạn tốc độ, rồi Kalman), có thời gian chạy và nghỉ tối thiểu của quạt. Cột CO2 là mức thật của phòng, không phải số đo:

| Chế độ | Dự báo dùng | Đỉnh CO2 (ppm) | Vượt giá trị đặt quá 50 ppm (giờ) | Quạt chạy quy đổi (giờ) | Số lần khởi động quạt | Quạt bật lần đầu (phút) |
|---|---|---|---|---|---|---|
| Không điều khiển | – | 1330 | 6,2 | 0 | 0 | – |
| Hai vị trí | – | 1021 | 0 | 2,4 | 9 | 126 |
| PI | – | 1056 | 0,3 | 1,7 | 12 | 126 |
| Hai vị trí theo dự báo | Độ trôi 120 phút | 1034 | 0 | 2,7 | 7 | 114 |
| PI theo dự báo | Độ trôi 120 phút | 1052 | 0,1 | 1,9 | 11 | 115 |
| Hai vị trí theo dự báo | Xu hướng 10 phút | 992 | 0 | 3,1 | 18 | 76 |
| PI theo dự báo | Xu hướng 10 phút | 1023 | 0 | 2,1 | 19 | 100 |

Nhận xét:

- Mọi luật vẫn giữ mức thật của phòng không quá khoảng 1060 ppm, tức sai lệch do nhiễu đo cỡ vài chục ppm, cùng bậc với chính biên độ nhiễu.
- Nhiễu trôi chậm làm quạt khởi động nhiều lần hơn so với trường hợp nhiễu trắng (PI: 12 lần so với 2 lần), vì số đo lên xuống quanh ngưỡng trong hàng phút, dài hơn tác dụng của bộ lọc.
- Dự báo theo xu hướng 10 phút khuếch đại nhiễu: với luật hai vị trí quạt bật lần đầu ở phút 76, khi phòng thật mới khoảng 830 ppm, và khởi động 18–19 lần. Dự báo theo độ trôi 120 phút ít hơn rõ (7–11 lần), dù với luật PI số lần khởi động vẫn ngang luật PI thường. Đây là lý do thứ hai, bên cạnh sai số dự báo ở mục 2.8, để chọn bộ độ trôi làm mặc định.
- Với nhiễu giống thật, luật theo dự báo (độ trôi) bật quạt sớm hơn khoảng 11–12 phút, cùng cỡ với trường hợp nhiễu trắng. Con số này phụ thuộc vào chuỗi nhiễu cụ thể của một lần chạy: ở bản chạy trước với thể tích phòng 84 m³ và cùng mô hình nhiễu, mức sớm hơn chỉ là 4 phút. ⟦Chạy nhiều chuỗi nhiễu để có khoảng biến thiên.⟧

⟦Mô hình nhiễu khớp theo số liệu một ngày (độ thay đổi của số đo sau 5, 15, 30 phút khi mức phòng ổn định: đo được 31, 44, 48 ppm; mô hình cho 30, 39, 44 ppm). Thay bằng phát lại nhiễu ghi được khi có nhiều đêm.⟧

Một điều kiện mà mô hình ngầm giả định: không khí quạt đưa vào là không khí ngoài trời. Trong đêm đo đầu tiên, mở cửa phòng ra hành lang chỉ đưa CO2 từ khoảng 1680 về khoảng 1200 ppm rồi chững lại, vì không khí trong nhà cũng đã có nồng độ cao. Quạt vì vậy phải lấy gió từ cửa sổ hoặc ban công. ⟦Nhận xét từ một lần mở cửa; kiểm lại ở các đêm sau.⟧

Kết quả của luật hai vị trí và PI trùng với mô phỏng độc lập viết bằng Python (sai khác dưới 3 ppm ở đỉnh), xác nhận hai cách cài đặt nhất quán. Đây là kết quả mô phỏng với thông số phòng giả định, chỉ dùng để chọn hệ số khởi đầu và so sánh định tính các luật; hệ số được hiệu chỉnh lại trên phòng thật và kết quả thực nghiệm trình bày ở mục 4.6.

Khi phép đo của một vòng không hợp lệ, vòng đó giữ nguyên đầu ra trước đó. ⟦Bổ sung xử lý an toàn: thời gian tối đa giữ đầu ra khi mất cảm biến, phát hiện quạt kẹt qua xung tốc độ.⟧
