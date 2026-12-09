# Đề cương chi tiết báo cáo

Tên đề tài: *Nghiên cứu thiết kế và xây dựng hệ thống giám sát chất lượng không khí trong nhà, ứng dụng công nghệ IoT và điện toán đám mây, kết hợp thuật toán lọc số và dự báo chuỗi thời gian phục vụ cảnh báo sớm.*

Quy ước trong các file bản thảo:

- `⟦...⟧` là chỗ còn thiếu số liệu, hình hoặc thông tin, phải điền trước khi nộp.
- `[KT]` sau một trích dẫn nghĩa là nguồn đó cần được mở ra kiểm tra lại (số liệu, năm, số trang) trước khi đưa vào danh mục tài liệu tham khảo.
- Bản thảo viết bằng Markdown để dễ sửa; khi hoàn chỉnh thì chuyển vào mẫu Word của khoa.

## Trạng thái các chương

| Chương | File | Trạng thái | Còn thiếu |
|---|---|---|---|
| Mở đầu | `01_mo_dau.md` | Bản nháp | Kiểm tra trích dẫn; chỉnh theo yêu cầu của thầy |
| 1. Cơ sở lý thuyết | `02_co_so_ly_thuyet.md` | Bản nháp | Kiểm tra trích dẫn; thêm hình minh họa |
| 2. Phân tích và thiết kế hệ thống | `03_thiet_ke_he_thong.md` | Bản nháp | Sơ đồ khối, sơ đồ nguyên lý, lưu đồ; cập nhật khi chốt phần cứng |
| 3. Thi công và thử nghiệm | `04_thi_cong_thu_nghiem.md` | Khung | Ảnh mạch, mạch in, kết quả các phép thử chức năng |
| 4. Kết quả và đánh giá | `05_ket_qua_danh_gia.md` | Khung | Toàn bộ số liệu thật |
| Kết luận và hướng phát triển | `06_ket_luan.md` | Chưa viết | Viết sau khi có kết quả |
| Tài liệu tham khảo | `tai_lieu_tham_khao.md` | Danh sách sơ bộ | Kiểm tra từng mục, định dạng theo mẫu khoa |

## Dàn ý

### Mở đầu
1. Lý do chọn đề tài
2. Mục tiêu
3. Đối tượng và phạm vi
4. Phương pháp thực hiện
5. Đóng góp của đề tài
6. Bố cục báo cáo

### Chương 1. Cơ sở lý thuyết
1.1. Chất lượng không khí trong nhà và các thông số đánh giá
1.2. Nguyên lý các cảm biến sử dụng
1.3. Vi điều khiển ESP32-S3 và hệ điều hành thời gian thực FreeRTOS
1.4. Giao tiếp I2C và giao thức MQTT
1.5. Lọc số tín hiệu đo: trung vị, FIR, IIR, Kalman
1.6. Dự báo chuỗi thời gian: mô hình nền, tự hồi quy, mạng LSTM
1.7. Điều khiển hai vị trí và điều khiển PI
1.8. Các công trình liên quan

### Chương 2. Phân tích và thiết kế hệ thống
2.1. Yêu cầu của hệ thống
2.2. Kiến trúc tổng thể
2.3. Thiết kế phần cứng
2.4. Thiết kế phần mềm nhúng
2.5. Thiết kế truyền thông và lưu đệm dữ liệu
2.6. Thiết kế phần đám mây
2.7. Thiết kế khối lọc số
2.8. Thiết kế khối dự báo và cảnh báo sớm
2.9. Thiết kế khối điều khiển

### Chương 3. Thi công và thử nghiệm
3.1. Lắp ráp và mạch in
3.2. Kiểm tra từng khối chức năng
3.3. Bố trí thí nghiệm trong phòng ngủ
3.4. Kế hoạch đo và các kịch bản thử

### Chương 4. Kết quả và đánh giá
4.1. Đặc tính nhiễu của phép đo CO2
4.2. So sánh các bộ lọc số
4.3. Độ tin cậy của truyền thông và lưu đệm
4.4. Kết quả dự báo
4.5. Kết quả cảnh báo sớm
4.6. Kết quả điều khiển
4.7. Chạy lại số liệu thật qua mã nguồn thiết bị
4.8. Đánh giá chung và hạn chế

### Kết luận và hướng phát triển

## Hình và bảng dự kiến, nguồn sinh ra

| Nội dung | Mục | Sinh từ |
|---|---|---|
| Sơ đồ khối hệ thống | 2.2 | `thesis/figures/make_diagrams.py` |
| Sơ đồ nguyên lý, mạch in | 2.3, 3.1 | KiCad (`hardware/kicad/aqm_carrier_v2/rebuild.ps1`) |
| Sơ đồ tác vụ và luồng dữ liệu firmware | 2.4 | `thesis/figures/make_diagrams.py` |
| Các trang màn hình của thiết bị | 2.4.3 | `scripts/make_ui_preview.py` (ảnh ở `docs/hmi`) |
| Bảng và hình khâu giới hạn tốc độ cho CO2 | 2.7.1 | `python -m aqm_forecast.spike_filter` |
| Nhiễu: tín hiệu và phần dư, phân bố, tự tương quan, phổ | 4.1 | `python -m aqm_forecast.noise_analysis <log>` (bản MATLAB `s01` giữ làm tham chiếu) |
| Đáp ứng biên độ và đáp ứng bước của các bộ lọc | 2.7 | `python -m aqm_forecast.filter_design` (thay `s02`, máy không cài MATLAB) |
| Bảng và hình so sánh bộ lọc | 4.2 | `python -m aqm_forecast.filter_comparison <log>` (thay `s03`) |
| Hình tổng quan một đêm đo | 4.1, 4.4 | `python -m aqm_forecast.plot_log` |
| Bảng MAE, RMSE theo tầm dự báo; hình RMSE | 4.4 | `python -m aqm_forecast.run_baselines` |
| Bảng cảnh báo sớm: phát hiện, bỏ sót, báo nhầm, thời gian báo trước | 4.5 | `python -m aqm_forecast.run_baselines` |
| Mô phỏng vòng kín ba chế độ điều khiển | 2.9 | `python -m aqm_forecast.control_sim` |
| Hình và bảng so sánh CO2 ba đêm theo cửa và số người | 4.6.1 | `python -m aqm_forecast.compare_nights` |
| So sánh các chế độ điều khiển trên số liệu thật | 4.6 | Các đêm đo 2–10/12 |
| Ảnh dashboard, ảnh tin nhắn cảnh báo | 3.2, 4.3 | Chụp màn hình |
