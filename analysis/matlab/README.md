# Phân tích nhiễu và thiết kế bộ lọc (MATLAB)

Bốn script chạy theo thứ tự. Chỉ dùng MATLAB cơ bản, không cần Signal Processing Toolbox. Cần MATLAB R2020a trở lên để lưu hình và hiển thị tiếng Việt đúng.

> **Không có MATLAB?** Hai script thiết kế và so sánh bộ lọc đã được chuyển sang Python (cùng công thức, cùng tham số), chạy được ngay trong môi trường ảo của gói `aqm_forecast`:
> `s02_filter_design.m` → `python -m aqm_forecast.filter_design`;
> `s03_filter_comparison.m` → `python -m aqm_forecast.filter_comparison <log>`.
> Phần đặc tính nhiễu (`s01`) dùng `python -m aqm_forecast.noise_analysis <log>`. Các script MATLAB được giữ lại làm tham chiếu.

## Chuẩn bị

Các script đọc bảng số liệu từng giây do công cụ Python tạo ra:

```powershell
cd D:\LVT_HTT\analysis\python
.\.venv\Scripts\python.exe -m aqm_forecast.plot_log D:\LVT_HTT\firmware\logs\<file log>.log
```

Lệnh này tạo `data/interim/<tên>_1s.csv`. Mặc định các script lấy file `_1s.csv` mới nhất trong thư mục đó.

## Thứ tự chạy

| Script | Việc làm | Kết quả |
|---|---|---|
| `s01_noise_characterization.m` | Tách CO2 đo được thành xu hướng và nhiễu; độ lệch chuẩn, phân bố, tự tương quan, phổ của nhiễu; ước lượng Q và R cho bộ lọc Kalman | 4 hình `figures/s01_*.png`, file `noise_params.mat` |
| `s02_filter_design.m` | Thiết kế trung bình trượt, FIR thông thấp, IIR bậc 1, Kalman xác lập; đáp ứng biên độ và đáp ứng bước | 2 hình `figures/s02_*.png`, bảng tần số cắt, độ giảm nhiễu, độ trễ |
| `s03_filter_comparison.m` | So sánh các bộ lọc trên tín hiệu thử có giá trị thật đã biết và trên số liệu đo | 2 hình `figures/s03_*.png`, `results/filter_comparison.csv` |
| `s04_export_coefficients.m` | Xuất hệ số FIR sang firmware, in các tham số cần đưa vào `app_config.h` | `firmware/lib/signal_processing/filter_coefficients.h` |

Mở MATLAB, chuyển tới thư mục `D:\LVT_HTT\analysis\matlab` rồi chạy từng script (gõ tên script hoặc nhấn Run).

## Chỉnh tham số

Mọi tham số thiết kế (độ dài bộ lọc, tần số cắt, hệ số IIR) nằm trong `lib/aqm_design.m`. Sửa ở đó rồi chạy lại s02, s03, s04; ba script luôn dùng chung một bộ tham số. Sau khi chạy s01, Q và R của Kalman được lấy tự động từ `noise_params.mat`.

## Cách đọc kết quả

- **s01, tự tương quan:** nếu các cột nằm trong hai đường đứt nét thì nhiễu gần với nhiễu trắng, giả thiết của bộ lọc Kalman hợp lý. Nếu độ trễ 1–5 giây vượt xa đường đứt nét thì cảm biến đã tự làm mượt bên trong, cần nêu trong báo cáo.
- **s02, bảng:** "noise std (x)" là phần độ lệch chuẩn nhiễu còn lại sau lọc; "delay" là độ trễ khi tín hiệu tăng đều. Hai cột này luôn đánh đổi nhau.
- **s03, bảng:** `rmse_true_ppm` là sai số so với giá trị thật trên tín hiệu thử; `peak_error_after_impulse_ppm` cho thấy bộ lọc nào chặn được xung nhiễu (trung vị); `step_90_s` là thời gian bám theo thay đổi đột ngột; `lag_s` là độ trễ trên số liệu thật.

## Trạng thái

Các script được viết khi chưa có MATLAB để chạy thử và chưa có số liệu thật. Lần chạy đầu có thể cần sửa lỗi nhỏ; gửi nguyên văn thông báo lỗi để sửa.
