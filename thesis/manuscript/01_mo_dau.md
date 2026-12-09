# Mở đầu

## 1. Lý do chọn đề tài

Con người dành phần lớn thời gian ở trong nhà, nên chất lượng không khí trong nhà ảnh hưởng trực tiếp đến sức khỏe và hiệu quả làm việc [KT: số liệu về tỉ lệ thời gian ở trong nhà, ví dụ khảo sát NHAPS của Klepeis và cộng sự, 2001]. Khác với ô nhiễm ngoài trời, ô nhiễm trong nhà khó nhận biết bằng giác quan: nồng độ khí CO2 có thể tăng gấp nhiều lần mức ngoài trời mà người trong phòng không cảm thấy gì rõ rệt ngoài sự uể oải.

Phòng ngủ là trường hợp điển hình. Ban đêm cửa đóng kín, điều hòa chạy ở chế độ tuần hoàn không lấy gió tươi, trong khi người ngủ thải CO2 liên tục suốt nhiều giờ. Nồng độ CO2 vì thế tăng dần qua đêm. Một số nghiên cứu cho thấy nồng độ CO2 cao làm giảm khả năng nhận thức và chất lượng giấc ngủ [KT: Satish và cộng sự, 2012; Allen và cộng sự, 2016; Strøm-Tejsen và cộng sự, 2016].

Các thiết bị đo chất lượng không khí dân dụng hiện có phần lớn chỉ hiển thị giá trị tức thời và cảnh báo khi ngưỡng đã bị vượt. Cách làm này có hai hạn chế. Thứ nhất, tín hiệu từ cảm biến giá thành thấp có nhiễu, nếu so trực tiếp với ngưỡng thì cảnh báo dễ chập chờn. Thứ hai, cảnh báo đến khi không khí đã xấu; nếu biết trước được vài chục phút thì có thể thông gió kịp thời, tránh được giai đoạn nồng độ cao.

Từ đó, đề tài đặt ra bài toán xây dựng một hệ thống giám sát chất lượng không khí trong nhà có ba khả năng vượt mức hiển thị đơn thuần: xử lý nhiễu của phép đo bằng lọc số, dự báo diễn biến CO2 trong thời gian ngắn để cảnh báo sớm, và tự điều khiển thiết bị thông gió để giữ thông số trong giới hạn. Dữ liệu được truyền lên máy chủ để lưu trữ, theo dõi từ xa và gửi cảnh báo tới điện thoại.

## 2. Mục tiêu

Mục tiêu tổng quát: thiết kế và chế tạo một thiết bị giám sát chất lượng không khí trong nhà hoạt động được liên tục trong điều kiện thực tế, kèm hệ thống phần mềm thu thập, xử lý, dự báo và cảnh báo.

Mục tiêu cụ thể:

1. Chế tạo thiết bị đo CO2, bụi mịn, hợp chất hữu cơ bay hơi (TVOC), nhiệt độ và độ ẩm trên nền vi điều khiển ESP32-S3, lấy mẫu với chu kỳ ổn định 1 giây.
2. Phân tích đặc tính nhiễu của phép đo và thiết kế, so sánh các bộ lọc số (trung vị, FIR, IIR, Kalman) chạy trực tiếp trên vi điều khiển.
3. Truyền dữ liệu lên máy chủ qua WiFi và MQTT, bảo đảm không mất số liệu đã đo khi mất kết nối mạng.
4. Xây dựng phần đám mây gồm lưu trữ, giao diện theo dõi và dịch vụ cảnh báo.
5. Xây dựng và đánh giá mô hình dự báo nồng độ CO2 ở các tầm 5 đến 60 phút, dùng kết quả dự báo để cảnh báo sớm.
6. Bổ sung cơ cấu chấp hành và các luật điều khiển để ổn định CO2, bụi và độ ẩm trong phòng.

## 3. Đối tượng và phạm vi

- Đối tượng: không khí trong một phòng ngủ dân dụng diện tích khoảng 30 m², trần cao 3 m (90 m³), ban đêm đóng cửa, có điều hòa, hai người ngủ.
- Thông số giám sát: CO2, bụi PM1.0/PM2.5/PM10, TVOC, nhiệt độ, độ ẩm tương đối.
- Thông số được dự báo: nồng độ CO2. Các thông số khác chỉ giám sát và điều khiển theo ngưỡng.
- Phạm vi: một thiết bị, một phòng. Đề tài không hiệu chuẩn cảm biến theo thiết bị chuẩn phòng thí nghiệm; độ chính xác tuyệt đối lấy theo công bố của nhà sản xuất, và các kết luận dựa trên diễn biến tương đối của tín hiệu.

## 4. Phương pháp thực hiện

- Nghiên cứu tài liệu về chất lượng không khí trong nhà, nguyên lý cảm biến, lọc số, dự báo chuỗi thời gian và điều khiển.
- Thiết kế hệ thống theo từng khối chức năng; mỗi khối có giao diện rõ ràng và được kiểm thử riêng trước khi ghép.
- Thực nghiệm: thu số liệu liên tục nhiều đêm trong phòng ngủ thật; tách riêng các đêm không điều khiển (dùng để phân tích nhiễu và huấn luyện mô hình dự báo) và các đêm có điều khiển (dùng để so sánh các luật điều khiển).
- Đánh giá định lượng bằng các chỉ tiêu nêu trước: sai số lọc, sai số dự báo MAE và RMSE, thời gian cảnh báo trước, số lần báo nhầm và bỏ sót, thời gian CO2 vượt ngưỡng, thời gian quạt hoạt động.

## 5. Đóng góp của đề tài

- Một thiết bị hoàn chỉnh từ cảm biến đến đám mây, tổ chức phần mềm nhúng theo các tác vụ thời gian thực, có cơ chế lưu đệm và gửi bù bảo toàn dữ liệu khi mất mạng.
- Quy trình thiết kế bộ lọc dựa trên đặc tính nhiễu đo được, thay cho việc chọn tham số theo kinh nghiệm; hệ số được xuất tự động từ công cụ thiết kế sang mã nguồn thiết bị.
- Mô hình dự báo CO2 đủ nhẹ để chạy ngay trên vi điều khiển, dùng cho cảnh báo sớm và điều khiển thông gió đón trước.
- So sánh thực nghiệm ba luật điều khiển thông gió: đóng cắt có vùng trễ, PI và điều khiển theo dự báo.

## 6. Bố cục báo cáo

Ngoài phần mở đầu và kết luận, báo cáo gồm bốn chương. Chương 1 trình bày cơ sở lý thuyết. Chương 2 phân tích yêu cầu và thiết kế hệ thống. Chương 3 mô tả việc thi công và các phép thử chức năng. Chương 4 trình bày kết quả thực nghiệm và đánh giá.
