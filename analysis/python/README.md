# Phân tích và dự báo (Python)

Gói `aqm_forecast` đọc log của thiết bị, chuẩn bị dữ liệu, huấn luyện và đánh giá mô hình dự báo CO2.

## Cài đặt

```powershell
cd D:\LVT_HTT\analysis\python
D:\.platformio\python3\python.exe -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e .
```

## Dùng

Đổi một file log thành bảng số liệu và hình tổng quan:

```powershell
.\.venv\Scripts\python.exe -m aqm_forecast.plot_log D:\LVT_HTT\firmware\logs\device-monitor-YYMMDD-HHMMSS.log
```

Kết quả: `data/interim/<tên>_1s.csv`, `<tên>_1min.csv`, `<tên>_events.csv` và `analysis/python/figures/<tên>_overview.png`.

So sánh các mô hình nền trên bảng 1 phút:

```powershell
.\.venv\Scripts\python.exe -m aqm_forecast.run_baselines D:\LVT_HTT\data\interim\<tên>_1min.csv
```

In bảng MAE, RMSE, độ lệch và điểm kỹ năng so với mô hình giữ nguyên giá trị, ở các tầm 5, 15, 30, 60 phút; chấm điểm cảnh báo sớm (số lần phát hiện, bỏ sót, báo nhầm, thời gian báo trước); lưu hình `<tên>_baseline_rmse.png`.

Thêm `--lstm` để huấn luyện và chấm điểm cả mô hình LSTM (có và không có tín hiệu có người):

```powershell
.\.venv\Scripts\python.exe -m aqm_forecast.run_baselines D:\LVT_HTT\data\interim\<tên>_1min.csv --lstm
```

Các tùy chọn thêm của `run_baselines`:

| Tùy chọn | Ý nghĩa |
|---|---|
| `--train-fraction 0.14` | Phần đầu của chuỗi dùng để khớp mô hình (mặc định 0,6) |
| `--periods "02:10-07:30,08:00-15:30,16:00-21:40"` | In thêm sai số theo từng giai đoạn trong ngày |
| `--hysteresis 100` | Vùng trễ khi đếm lần vượt ngưỡng, giống thiết bị (mặc định 100 ppm) |
| `--confirm 3` | Số lần dự báo liên tiếp cần có trước khi tính là cảnh báo sớm (mặc định 3) |

### Các lệnh khác

| Lệnh | Việc làm | Kết quả |
|---|---|---|
| `python -m aqm_forecast.nightly` | Lấy log mới nhất trong `data/raw`, chạy `plot_log` rồi `run_baselines` | Như hai lệnh trên |
| `python -m aqm_forecast.spike_filter <log>` | So sánh "chỉ Kalman" với "giới hạn tốc độ + Kalman" trên số đo thô | Bảng và hình `<tên>_spike_filter.png` |
| `python -m aqm_forecast.noise_analysis <log> [--start ... --end ...]` | Nhiễu thang giây và dao động thang phút của CO2 | Bảng và hình `<tên>_noise.png` |
| `python -m aqm_forecast.ventilation <log> --start ... --end ... --volume 90` | Khớp hàm mũ cho một đoạn CO2 thay đổi sau khi mở cửa hoặc bật quạt | Tốc độ trao đổi không khí, hình `<tên>_ventilation_HHMM.png` |
| `python -m aqm_forecast.device_eval <log>` | Chấm dự báo do chính thiết bị tính (các dòng `# forecast`) | Bảng sai số và cảnh báo sớm |
| `python -m aqm_forecast.eta_eval <bảng 1 phút> [...]` | Chấm ước lượng "thời gian tới ngưỡng" mà thiết bị hiển thị, so với lúc mức cảnh báo thật sự tăng | Bảng số |
| `python -m aqm_forecast.cross_session <bảng 1 phút> <bảng 1 phút> [...]` | Chấm chéo: mô hình AR khớp trên các đêm khác rồi chấm trên trọn từng đêm; ghép các đêm thành `data/processed/sessions_1min.csv` | Bảng RMSE từng đêm và gộp |
| `python -m aqm_forecast.export <bảng 1 phút>` | Khớp AR(5) và ghi hệ số vào `firmware/lib/forecasting/forecast_coefficients.h` | File `.h` (thêm `--json` cho dịch vụ máy chủ) |
| `python -m aqm_forecast.replay_export <log> <csv>` | Xuất số đo thô để chạy lại qua mã firmware (`pio test -e native -f test_replay -v` với `AQM_REPLAY_LOG`) | File CSV |
| `python -m aqm_forecast.control_sim [--from-firmware <thư mục>]` | Mô phỏng vòng kín các luật điều khiển CO2 | Bảng và hình `control_simulation*.png` |
| `python -m aqm_forecast.compare_nights` | Chồng CO2 ban đêm của các đêm đã đo lên trục giờ kể từ 23:00 để so điều kiện cửa và số người | Độ dốc từng đêm, hình `nights_comparison.png` |
| `python -m aqm_forecast.filter_design` | Đáp ứng biên độ và bước của bốn bộ lọc tuyến tính ứng viên (thay script MATLAB `s02`) | Bảng chỉ tiêu, hình `filter_magnitude_response.png`, `filter_step_response.png` |
| `python -m aqm_forecast.filter_comparison <log>` | So sánh tám bộ lọc trên tín hiệu thử có giá trị thật và trên số đo thật (thay `s03`) | Bảng sai số/độ trễ, hình `filter_comparison_synthetic.png`, `filter_comparison_measured.png` |

Kiểm thử: `.\.venv\Scripts\python.exe -m unittest discover -s tests` (68 ca).

### Cài PyTorch cho LSTM

```powershell
.\.venv\Scripts\python.exe -m pip install torch --index-url https://download.pytorch.org/whl/cpu
```

Trên máy này bộ thư viện Visual C++ của Windows quá cũ nên PyTorch báo lỗi `WinError 126 ... shm.dll` khi nạp. Cách sửa không đụng tới hệ thống: cài gói `msvc-runtime` vào môi trường ảo rồi chép các file `msvcp140*.dll`, `vcruntime140*.dll`, `concrt140.dll` từ `.venv\Scripts` sang `.venv\Lib\site-packages\torch\lib`. Nếu tạo lại môi trường ảo thì phải làm lại bước này, hoặc cài bản Visual C++ Redistributable mới nhất của Microsoft.

## Cấu trúc

| File | Nội dung |
|---|---|
| `dataset.py` | Đọc log serial, dựng trục thời gian, quy về lưới đều, nội suy khoảng trống ngắn |
| `models.py` | `Persistence`, `LinearTrend`, `DriftPersistence` (mức hiện tại cộng độ trôi 120 phút, giống bộ dự báo mặc định của thiết bị), `AutoRegressive` (AR/ARX trên sai phân bậc một) |
| `lstm.py` | `LstmForecaster`: LSTM dự báo trực tiếp nhiều tầm, dừng sớm theo tập kiểm định |
| `export.py` | Xuất hệ số AR sang firmware (file `.h`) và sang dịch vụ dự báo (file `.json`) |
| `control_sim.py` | Mô phỏng vòng kín các chế độ điều khiển CO2 (phòng 90 m³) |
| `evaluation.py` | Đánh giá cuốn chiếu (walk-forward), bảng sai số theo cả chuỗi và theo giai đoạn, đếm lần vượt ngưỡng có vùng trễ, chấm điểm cảnh báo sớm có xác nhận |
| `spike_filter.py`, `noise_analysis.py`, `ventilation.py`, `device_eval.py`, `replay_export.py`, `eta_eval.py`, `cross_session.py`, `compare_nights.py`, `filter_design.py`, `filter_comparison.py`, `nightly.py` | Các lệnh ở bảng trên |
| `plotting.py` | Kiểu hình dùng chung |
| `plot_log.py`, `run_baselines.py` | Hai lệnh chạy ở trên |
| `synthetic.py` | Sinh log mô phỏng phòng ngủ để thử chuỗi công cụ khi chưa đủ số liệu thật |

Kết quả chạy trên log mô phỏng chỉ chứng minh chương trình hoạt động, không nói gì về căn phòng thật.

## Hiện trạng (20/11)

- Đã có kết quả trên số liệu thật của ngày đo đầu tiên (18–19/11); tóm tắt ở mục "0a" của `docs/project_plan.md` và chương 4 của bản thảo báo cáo.
- Hệ số AR trong firmware đã được tính lại từ ngày đo đó.

## Chưa làm

- Chấm chéo (`cross_session`) mới có hai đêm; chạy lại mỗi khi thêm đêm. LSTM chưa được chấm chéo.
- Chọn siêu tham số cho LSTM (độ dài cửa sổ, số nơ-ron); thêm giờ trong ngày làm đầu vào.
- `features.py` còn trống.
