# Chương 4. Kết quả và đánh giá

Chương này mới có số liệu sơ bộ ở các mục 4.1, 4.4, 4.5, 4.6.1 và 4.7 (từ ngày đo đầu tiên). Các mục còn lại là khung: mỗi mục nêu câu hỏi cần trả lời, hình và bảng cần có, và lệnh sinh ra chúng. Không điền số mô phỏng vào chương này.

## 4.1. Đặc tính nhiễu của phép đo CO2

Câu hỏi: nhiễu của cảm biến lớn cỡ nào, có phải nhiễu trắng và có phân bố chuẩn không?

Kết quả sơ bộ từ ngày đo đầu tiên (18–19/11, 85 695 mẫu), tính bằng `python -m aqm_forecast.noise_analysis <log>`:

| Thang thời gian | Đại lượng | Cả ngày | Lúc ngủ (03:00–07:30) |
|---|---|---|---|
| Từng giây | Độ lệch chuẩn của hiệu hai mẫu liên tiếp (ngoài các đợt vọt) | 2,0 ppm | 1,9 ppm |
| | Tự tương quan bậc 1 của hiệu đó | +0,09 | +0,06 |
| | Nhiễu trắng của phép đo, tối đa | 1,4 ppm | 1,3 ppm |
| | Tỉ lệ mẫu nằm trong hoặc sát một đợt vọt | 0,48 % | 0 % |
| Từng phút | Độ lệch chuẩn quanh xu hướng 61 phút | 34,6 ppm | 27,0 ppm |
| | Tự tương quan của phần dư ở 1, 3, 5, 8, 12 phút | 0,89; 0,61; 0,39; 0,17; −0,01 | 0,86; 0,53; 0,29; 0,08; −0,11 |
| | Độ lệch chuẩn của độ thay đổi sau 1 phút | 16,0 ppm | 14,4 ppm |

Độ thay đổi của số đo sau k phút, so với quy luật căn bậc hai của một bước ngẫu nhiên có cùng độ thay đổi 1 phút:

| k (phút) | 1 | 2 | 5 | 10 | 15 | 30 | 60 |
|---|---|---|---|---|---|---|---|
| Đo được (ppm) | 16,0 | 24,9 | 39,3 | 51,4 | 61,4 | 85,7 | 135,2 |
| Bước ngẫu nhiên (ppm) | 16,0 | 22,7 | 35,9 | 50,7 | 62,1 | 87,8 | 124,2 |

![Hình 4.x. Dao động của số đo CO2](../../analysis/python/figures/device-monitor-261118-225755_noise.png)

*Hình 4.x. Trái: số đo và xu hướng 61 phút trong bốn giờ ban ngày. Giữa: tự tương quan của phần dư. Phải: độ thay đổi theo khoảng thời gian so với quy luật căn bậc hai.*

Nhận xét:

- Nhiễu trắng của cảm biến rất nhỏ, không quá 1,4 ppm, nhỏ hơn nhiều lần so với sai số ±(100 ppm + 10 %) nhà sản xuất công bố; con số của nhà sản xuất nói về độ chính xác tuyệt đối, không phải độ lặp lại. Hiệu hai mẫu liên tiếp có tự tương quan dương nhẹ, trong khi nhiễu độc lập giữa các mẫu sẽ cho −0,5: đầu ra của cảm biến đã được làm mượt bên trong. Bộ lọc thông thấp vì vậy không còn nhiều việc để làm ở thang giây.
- Thành phần chi phối nằm ở thang phút: số đo dao động quanh mức của phòng với độ lệch chuẩn 27–35 ppm, thời gian tương quan khoảng 5 phút, và độ thay đổi cộng dồn theo đúng quy luật căn bậc hai tới 30 phút. Dao động này có biên độ gần như nhau cả lúc ngủ lẫn ban ngày.
- Hệ quả cho thiết kế: việc cần làm ở khối lọc là chặn các đợt vọt (mục 2.7.1), không phải giảm nhiễu trắng; còn dao động thang phút quyết định giới hạn của dự báo (mục 4.4) và độ rộng vùng trễ của cảnh báo (mục 4.7).

Đêm đo thứ hai (19–20/11), khi thiết bị đã được dời xa máy tính và cửa phòng mở, cho cùng kết quả trong giai đoạn ngủ 01:15–04:51: nhiễu trắng tối đa 1,3 ppm, độ thay đổi sau 1 phút 17,0 ppm, độ lệch chuẩn quanh xu hướng 30,8 ppm, và không có đợt vọt nào. Dao động thang phút vì vậy không do máy tính hay người ngồi gần cảm biến gây ra. Khác với đêm đầu, độ thay đổi sau 30 và 60 phút (73 và 96 ppm) thấp hơn quy luật căn bậc hai (93 và 131 ppm): khi cửa mở, CO2 dao động quanh một mức cân bằng thay vì trôi đi.

⟦Hai đêm số liệu, đêm thứ hai tính trên bản ghi chưa kết thúc. Chưa xác định được dao động thang phút là của không khí quanh cảm biến hay của bản thân cảm biến; cần đối chiếu với một cảm biến thứ hai. Các hình phân bố và phổ lấy từ script MATLAB s01 khi chạy được.⟧

- ⟦Hình: tín hiệu đo, xu hướng và phần dư của một đêm.⟧
- ⟦Hình: phân bố của nhiễu so với phân bố chuẩn; hệ số bất đối xứng và độ nhọn.⟧
- ⟦Hình: hàm tự tương quan; nhận xét nhiễu có tương quan theo thời gian không (cảm biến có tự làm mượt bên trong không).⟧
- ⟦Hình: mật độ phổ công suất.⟧
- ⟦Kết quả: độ lệch chuẩn nhiễu, phương sai đo R, phương sai quá trình Q. So với sai số nhà sản xuất công bố.⟧

Nguồn: `analysis/matlab/s01_noise_characterization.m`.

## 4.2. So sánh các bộ lọc số

Câu hỏi: bộ lọc nào cho ước lượng tốt nhất với độ trễ chấp nhận được?

Phép so sánh gồm hai phần. Phần A dùng một tín hiệu thử có giá trị thật đã biết (một đường CO2 lên chậm giống phòng thật, một bước nhảy 150 ppm, và các xung đơn lẻ, cộng nhiễu trắng phương sai 225 ppm²), nên sai số của mỗi bộ lọc đo được chính xác. Phần B áp cùng các bộ lọc lên CO2 đo thật của đêm đầu (18–19/11); vì không biết giá trị thật, tham chiếu là trung bình đối xứng (không nhân quả) cửa sổ 121 giây — bộ lọc thời gian thực không dùng được nó, nhưng nó cho thấy mỗi bộ lọc trễ bao nhiêu.

| Bộ lọc | Sai số so với thật (ppm) | Đỉnh còn lại sau xung (ppm) | Lên 90 % bước (s) | Lệch so với tham chiếu (ppm) | Độ trễ (s) | Độ gồ ghề (ppm) |
|---|---|---|---|---|---|---|
| Không lọc | 16,1 | 181,3 | 1 | 88,4 | 0 | 27,7 |
| Trung vị | 9,0 | 14,3 | 3 | 86,7 | 0 | 27,1 |
| Trung bình trượt | 7,1 | 24,7 | 9 | 70,6 | 2 | 12,3 |
| FIR thông thấp | 9,1 | 18,1 | 15 | 64,5 | 8 | 9,5 |
| IIR bậc 1 | 6,8 | 24,3 | 17 | 55,9 | 6 | 8,8 |
| Kalman | 6,8 | 25,2 | 17 | 56,8 | 5 | 9,1 |
| Trung vị + IIR bậc 1 | 7,9 | 3,8 | 19 | 55,1 | 8 | 8,6 |
| Giới hạn tốc độ + Kalman | 25,7 | 10,9 | 154 | 36,9 | 51 | 0,55 |

![Hình 4.2a. Tín hiệu thử và đầu ra các bộ lọc](../../analysis/python/figures/filter_comparison_synthetic.png)

*Hình 4.2a. Tín hiệu thử có giá trị thật đã biết; bên dưới phóng to quanh bước nhảy 150 ppm.*

![Hình 4.2b. Số liệu đo thật sau từng bộ lọc](../../analysis/python/figures/filter_comparison_measured.png)

*Hình 4.2b. CO2 đo thật của đêm đầu sau ba bộ lọc tiêu biểu.*

**Nhận xét.** Có một sự đánh đổi rõ giữa giảm nhiễu và độ trễ: bộ lọc càng mượt (độ gồ ghề nhỏ, lệch so với tham chiếu nhỏ) thì càng trễ. Bộ lọc trung vị gần như không trễ và loại được xung đơn (đỉnh còn lại 14 ppm so với 181 ppm khi không lọc) nhưng hầu như không giảm nhiễu trắng. Kết hợp trung vị với IIR bậc một cho khả năng chống xung tốt nhất (đỉnh còn lại 3,8 ppm) cùng mức giảm nhiễu tốt, nên được chọn cho các kênh bụi và TVOC. Với CO2, chuỗi giới hạn tốc độ + Kalman cho tín hiệu mượt nhất (độ gồ ghề 0,55 ppm) và bám số liệu thật sát nhất (lệch 36,9 ppm, nhỏ nhất); cái giá là nó cố tình làm chậm các thay đổi nhanh (bám 90 % bước nhảy nhân tạo mất 154 giây), nhưng thay đổi thật của CO2 phòng diễn ra ở thang phút nên độ trễ này không ảnh hưởng tới các khối dự báo và cảnh báo phía sau. Đây là lý do chọn cấu hình cuối cùng cho từng kênh.

Nguồn: `python -m aqm_forecast.filter_comparison <log>` (thay cho script MATLAB `s03` khi máy không cài MATLAB; cùng tín hiệu thử và cùng công thức).

## 4.3. Truyền thông và lưu đệm

Câu hỏi: hệ thống có giữ được toàn bộ số liệu qua các lần mất mạng và mất điện không?

- ⟦Bảng: mỗi lần thử mất mạng ghi thời lượng, số bản ghi phải có, số bản ghi máy chủ nhận được, thời gian gửi bù.⟧
- ⟦Tỉ lệ bản tin trực tiếp nhận được trên tổng số gửi trong ⟦...⟧ giờ.⟧
- ⟦Kết quả thử mất điện: số bản ghi gửi lặp, số bản ghi máy chủ loại.⟧
- ⟦Ảnh giao diện theo dõi, ảnh tin nhắn cảnh báo.⟧

## 4.4. Kết quả dự báo

Câu hỏi: các mô hình dự báo CO2 chính xác đến đâu so với mô hình giữ nguyên giá trị, và tín hiệu có người có giúp gì không?

Kết quả sơ bộ từ ngày đo đầu tiên (18–19/11, 1430 phút; mô hình khớp trên 200 phút đầu, chấm trên 1169 điểm xuất phát còn lại). RMSE tính bằng ppm, trong ngoặc là điểm kỹ năng so với giữ nguyên giá trị:

| Mô hình | 5 phút | 15 phút | 30 phút | 60 phút |
|---|---|---|---|---|
| Giữ nguyên giá trị | 38,1 | 61,8 | 86,2 | 130,0 |
| Xu hướng 10 phút | 53,2 (−0,40) | 109,6 (−0,77) | 189,3 (−1,20) | 357,3 (−1,75) |
| Độ trôi 120 phút | 40,2 (−0,06) | 61,4 (+0,01) | 82,2 (+0,05) | 121,0 (+0,07) |
| AR(5) | 38,5 (−0,01) | 64,0 (−0,04) | 92,9 (−0,08) | 149,2 (−0,15) |

Nhận xét sơ bộ:

- Độ thay đổi của CO2 đo được cộng dồn như bước ngẫu nhiên (độ lệch chuẩn 16 ppm mỗi phút; 39, 61, 86, 135 ppm sau 5, 15, 30, 60 phút). Với một chuỗi như vậy, giữ nguyên giá trị đã gần tối ưu; phần có thể dự báo thêm chỉ là độ trôi chậm.
- Lợi ích của mô hình có độ trôi phụ thuộc giai đoạn. Trong giai đoạn ngủ (02:10–07:30), khi CO2 tăng đều, mô hình độ trôi 180 phút giảm sai số 12 %, 20 %, 28 % ở tầm 15, 30, 60 phút, và AR(5) khớp trên giai đoạn tăng giảm 13 %, 24 %, 36 %. Ban ngày và buổi tối, khi xu hướng đổi chiều, chính các mô hình này lại kém hơn giữ nguyên giá trị.
- Mô hình AR học được độ trôi trung bình của đoạn huấn luyện; nó tốt khi chế độ của phòng giống lúc huấn luyện và sai lệch có hệ thống khi khác. Cần nhiều đêm và một biến cho biết chế độ (giờ trong ngày, cửa đóng hay mở) để dùng được.

**Ngày đo thứ hai (19–20/11), không dùng để chọn mô hình.** Cửa phòng mở, CO2 đi ngang trong khoảng 700–1180 ppm, không có giai đoạn tăng đều. Mô hình khớp trên 147 phút đầu, chấm trên 842 điểm:

| Mô hình | 5 phút | 15 phút | 30 phút | 60 phút |
|---|---|---|---|---|
| Giữ nguyên giá trị | 37,8 | 53,9 | 72,9 | 98,2 |
| Xu hướng 10 phút | 56,1 (−0,48) | 107,8 (−1,00) | 192,8 (−1,64) | 363,9 (−2,71) |
| Độ trôi 120 phút | 40,3 (−0,07) | 56,0 (−0,04) | 80,3 (−0,10) | 120,6 (−0,23) |
| AR(5) | 37,8 (0,00) | 55,5 (−0,03) | 79,0 (−0,08) | 114,3 (−0,16) |

Trên ngày này không mô hình nào tốt hơn giữ nguyên giá trị, kể cả trong giai đoạn ngủ. Mô hình độ trôi, tốt hơn 1–7 % ở ngày đầu, ở đây kém hơn 4–23 %: khi phòng không có xu hướng, độ trôi ước lượng được chỉ là dao động của số đo. Lợi ích của dự báo vì vậy gắn với một chế độ cụ thể của phòng (đóng kín, CO2 tăng đều), và mô hình cần biết phòng đang ở chế độ nào.

**Chấm chéo giữa hai ngày.** Hai bảng trên khớp mô hình AR trên phần đầu của chính ngày được chấm. Cách chấm chặt hơn là lấy hệ số AR từ ngày kia rồi chấm trên trọn ngày này, để không con số nào đến từ dữ liệu mô hình đã thấy. Gộp cả hai ngày (2110 điểm xuất phát):

| Mô hình | 5 phút | 15 phút | 30 phút | 60 phút |
|---|---|---|---|---|
| Giữ nguyên giá trị | 38,1 | 58,9 | 82,3 | 124,7 |
| Xu hướng 10 phút | 55,0 (−0,44) | 110,7 (−0,88) | 193,7 (−1,35) | 365,9 (−1,93) |
| Độ trôi 120 phút | 40,5 (−0,06) | 59,2 (−0,01) | 82,0 (0,00) | 124,7 (0,00) |
| AR(5), hệ số từ ngày kia | 37,8 (+0,01) | 58,9 (0,00) | 82,9 (−0,01) | 126,3 (−0,01) |

Tính trên cả hai ngày, mô hình độ trôi và AR(5) ngang với giữ nguyên giá trị ở mọi tầm (chênh không quá 1 %, riêng độ trôi kém 6 % ở tầm 5 phút vì lấy mức trung bình 5 phút làm điểm xuất phát). Phần lợi ở ngày phòng đóng kín và phần thiệt ở ngày mở cửa triệt tiêu nhau. AR(5) với hệ số của ngày khác không còn sai lệch lớn ở tầm dài như khi khớp trên vài giờ đầu của chính ngày đó (−0,15 và −0,16 ở hai bảng trên), vì độ trôi trung bình của cả một ngày gần bằng không. ⟦Cập nhật khi có thêm đêm; nguồn: `python -m aqm_forecast.cross_session`.⟧

Mạng LSTM (mục 2.8) cũng đã được thử trên ngày đầu, huấn luyện trên 715 phút đầu và chấm trên 654 điểm của nửa sau:

| Mô hình | 5 phút | 15 phút | 30 phút | 60 phút |
|---|---|---|---|---|
| Giữ nguyên giá trị | 40,3 | 64,6 | 91,0 | 137,2 |
| Độ trôi 120 phút | 42,8 | 66,0 | 91,0 | 137,5 |
| AR(5) | 41,5 | 72,1 | 110,9 | 186,3 |
| LSTM | 40,1 | 65,1 | 92,2 | 137,8 |

Mạng cho sai số gần như trùng với giữ nguyên giá trị (điểm kỹ năng từ 0,00 đến −0,01): với nửa ngày huấn luyện, nó học được rằng dự báo "không đổi" là an toàn nhất, đúng với tính chất bước ngẫu nhiên của chuỗi. Kết quả này không nói lên giới hạn của mô hình mà nói lên giới hạn của dữ liệu: 715 phút, một chế độ của phòng. ⟦Huấn luyện lại khi có nhiều đêm; thêm giờ trong ngày làm đầu vào.⟧

⟦Một ngày số liệu, thiết bị đặt cạnh laptop; làm lại khi có ít nhất 5 đêm. Các con số theo giai đoạn lấy từ phép thử riêng, chưa có trong công cụ `run_baselines`.⟧

- ⟦Mô tả tập dữ liệu: số đêm, số điểm, cách chia huấn luyện và kiểm tra.⟧
- ⟦Bảng: MAE, RMSE, độ lệch và điểm kỹ năng của từng mô hình ở tầm 5, 15, 30, 60 phút.⟧
- ⟦Hình: RMSE theo tầm dự báo.⟧
- ⟦Hình: một đêm tiêu biểu, đường đo và đường dự báo trước 15 và 30 phút.⟧
- ⟦So sánh dự báo tính trên thiết bị với dự báo tính lại bằng Python trên cùng số liệu, để xác nhận thiết bị tính đúng.⟧
- ⟦Nhận xét: mô hình nào được chọn chạy trên thiết bị và vì sao; ảnh hưởng của sai số cảm biến tới dự báo.⟧

Nguồn: `python -m aqm_forecast.run_baselines`; mô hình LSTM ⟦...⟧.

## 4.5. Kết quả cảnh báo sớm

Câu hỏi: mỗi lần CO2 vượt ngưỡng, hệ thống báo trước được bao lâu, và báo nhầm bao nhiêu lần?

Kết quả sơ bộ từ ngày đo đầu tiên, ngưỡng 1000 ppm, tầm 30 phút. Sự kiện được đếm có vùng trễ 50 ppm (giá trị của thiết bị lúc lập bảng; sau đó được nâng lên 100 ppm, xem mục 4.7); cảnh báo chỉ tính khi có 3 lần dự báo liên tiếp cùng báo:

| Mô hình | Số sự kiện | Báo trước được | Bỏ sót | Báo nhầm | Báo trước trung bình (phút) |
|---|---|---|---|---|---|
| Xu hướng 10 phút | 5 | 5 | 0 | 1 | 17 |
| Độ trôi 120 phút | 5 | 1 | 4 | 2 | 8 |
| AR(5) | 5 | 5 | 0 | 6 | 17 |

Cần đọc bảng này thận trọng:

- Trong 5 sự kiện chỉ có một lần CO2 thật sự tăng qua ngưỡng (03:13). Bốn lần còn lại xảy ra buổi tối, khi CO2 nằm quanh 950–1030 ppm và số đo dao động qua lại ngưỡng. Tính theo trung vị 15 phút thì cả ngày chỉ có hai lần vượt ngưỡng 1000 ppm (03:13 và 18:55).
- Bộ xu hướng 10 phút dự báo kém nhất về sai số (mục 4.4) nhưng lại báo trước tốt nhất ở đây, vì các dao động của số đo kéo dài vài phút và nó bám theo chúng. Tức là nó báo trước được dao động của số đo nhiều hơn là diễn biến của phòng.
- Phòng tăng chậm (khoảng 2 ppm mỗi phút), nên "báo trước 30 phút" gần tương đương với việc hạ ngưỡng xuống 60 ppm, trong khi số đo dao động ±25 ppm. Với phòng này, dự báo tầm 30 phút cho cảnh báo sớm ít lợi ích hơn so với kỳ vọng ban đầu; tầm dài hơn có thể có ích hơn: trước lần vượt 1500 ppm lúc 08:03, thời gian còn lại ước lượng từ độ trôi (hệ số 0,7) ở các thời điểm trước đó 120, 90, 60, 30 phút lần lượt là 118, 111, 127, 48 phút.
- Không có quy tắc xác nhận, số lần báo nhầm của ba mô hình là 6, 6 và 10; xác nhận 3 phút đưa về 1, 2 và 6.

⟦Một ngày, 1–2 sự kiện thật: chưa đủ để chọn mô hình. Làm lại với nhiều đêm, định nghĩa sự kiện theo mức ổn định của phòng.⟧

### 4.5.1. Ước lượng thời gian tới ngưỡng ở tầm dài

Thiết bị hiển thị thời gian ước lượng tới ngưỡng kế tiếp theo độ trôi hiện tại, tới tối đa 180 phút (mục 2.8). Ước lượng này được tính lại từng phút trên số liệu hai ngày đo và so với thời điểm mức cảnh báo thật sự tăng (`python -m aqm_forecast.eta_eval`):

| | Ngày 1 (18–19/11) | Ngày 2 (19–20/11) |
|---|---|---|
| Số phút được xét | 1125 | 836 |
| Số phút có hiển thị ước lượng | 214 | 0 |
| – trong đó ngưỡng được chạm trong 180 phút | 177 (83 %) | – |
| – trong đó ngưỡng không được chạm | 37 | – |
| Số phút ngưỡng sắp được chạm mà không có ước lượng | 226 | 98 |
| Sai số trung vị khi ngưỡng được chạm | 28 phút | – |
| Tỉ số trung vị giữa thời gian hiển thị và thời gian thật | 1,80 | – |
| Tỉ lệ ước lượng đúng trong phạm vi gấp đôi hoặc một nửa | 56 % | – |

Nhận xét:

- Khi thiết bị đưa ra ước lượng thì phần lớn là có cơ sở: 83 % số phút có hiển thị được theo sau bởi việc chạm ngưỡng. Ở ngày 2, khi CO2 đi ngang, thiết bị không hiển thị ước lượng nào, tức không báo nhầm.
- Ước lượng thiên về phía chậm: thời gian hiển thị dài hơn thực tế khoảng 1,8 lần. Nguyên nhân là hệ số co 0,7 của độ trôi và việc độ trôi tính trên 120 phút phản ứng chậm khi phòng mới bắt đầu tăng. Thử với hệ số 1,0 cho tỉ số 1,24 và 75 % nằm trong phạm vi gấp đôi, nhưng số phút hiển thị mà ngưỡng không được chạm tăng từ 37 lên 85.
- Ước lượng bỏ lỡ nhiều: 226 phút ở ngày 1 và 98 phút ở ngày 2 ngưỡng sắp được chạm mà không có hiển thị. Phần lớn là các lần số đo dao động qua ngưỡng khi phòng đang nằm sát ngưỡng, không phải các lần tăng đều.
- Ước lượng tầm dài vì vậy dùng được như một thông tin định hướng ("khoảng một đến hai giờ nữa"), không dùng được làm cảnh báo có độ tin cậy. ⟦Tham số (cửa sổ, hệ số) chưa được chỉnh lại: hai ngày số liệu chưa đủ để chỉnh mà không khớp nhầm vào nhiễu.⟧

- ⟦Bảng: với mỗi mô hình và mỗi tầm (15, 30 phút), số sự kiện vượt ngưỡng, số được báo trước, số bỏ sót, số báo nhầm, thời gian báo trước trung bình.⟧
- ⟦So sánh với cảnh báo theo ngưỡng thông thường, vốn có thời gian báo trước bằng 0.⟧

## 4.6. Kết quả điều khiển

Câu hỏi: ba luật điều khiển giữ CO2 tốt đến đâu, với chi phí vận hành quạt thế nào?

### 4.6.1. Đặc tính thông gió của phòng thử nghiệm

Trước khi có quạt, đêm đo đầu tiên (18–19/11, thiết bị đặt trong phòng ngủ 30 m², chưa có điều khiển) đã cho hai số liệu về phòng.

**Phòng đóng kín.** Trong đêm, CO2 tăng 110–160 ppm mỗi giờ và ban ngày giữ quanh 1450–1650 ppm. Đường tăng chưa kịp bão hòa nên tốc độ trao đổi không khí khi đóng kín chỉ xác định được bậc độ lớn, khoảng 0,1–0,3 lần/giờ. ⟦Xác định lại bằng một đêm đo dài hơn hoặc bằng phép đo suy giảm sau khi mọi người rời phòng.⟧

**Mở cửa phòng ra hành lang (16:02 ngày 19/11).** CO2 giảm theo hàm mũ; khớp mô hình một vùng trên trung bình từng phút cho:

| Đại lượng | Giá trị | Khoảng khi thay đổi cửa sổ khớp |
|---|---|---|
| Tốc độ trao đổi không khí | 5,9 lần/giờ | 4,2 – 6,2 |
| Hằng số thời gian | 10 phút | |
| Mức CO2 trước khi mở | khoảng 1710 ppm | |
| Mức CO2 ổn định sau khi mở | 1220 ppm | 1178 – 1223 |
| Sai số khớp (hiệu dụng) | 14 ppm | |

![Hình 4.x. Suy giảm CO2 sau khi mở cửa](../../analysis/python/figures/device-monitor-261118-225755_ventilation_1602.png)

*Hình 4.x. CO2 sau khi mở cửa phòng ra hành lang lúc 16:02 ngày 19/11 và đường hàm mũ khớp.*

Hai nhận xét:

- Với thể tích 90 m³ (30 m², trần cao 3 m), tốc độ 5,9 lần/giờ tương đương khoảng 530 m³/giờ không khí trao đổi qua cửa, lớn hơn nhiều lần lưu lượng của một quạt 120 mm.
- Dù trao đổi mạnh như vậy, CO2 chỉ về mức 1220 ppm chứ không về mức ngoài trời, vì không khí đổi vào là không khí trong nhà. Lưu lượng lớn không thay được nguồn không khí sạch: quạt thông gió phải lấy gió từ ngoài trời.

**Mở hết các cửa (10:35 ngày 20/11).** Lần này có cả cửa ra ngoài trời:

| Đại lượng | Giá trị | Khoảng khi thay đổi cửa sổ khớp |
|---|---|---|
| Tốc độ trao đổi không khí | 8,6 lần/giờ (khoảng 770 m³/giờ) | 6,1 – 11,9 |
| Hằng số thời gian | 7 phút | |
| Mức CO2 trước khi mở | khoảng 965 ppm | |
| Mức CO2 ổn định sau khi mở | 780 ppm | 767 – 785 |
| Sai số khớp (hiệu dụng) | 19 ppm | |

![Hình 4.x. Suy giảm CO2 sau khi mở hết các cửa](../../analysis/python/figures/device-monitor-261119-225314_ventilation_1035.png)

Mức ổn định 780 ppm thấp hơn hẳn lần mở cửa hành lang (1220 ppm) nhưng vẫn cao hơn không khí ngoài trời khoảng 350 ppm; trong hơn một giờ sau đó số đo chỉ xuống tiếp tới khoảng 725 ppm. Số liệu hiện có chưa cho biết phần chênh này là do không khí đổi vào chưa phải không khí sạch hay do cảm biến đọc cao. ⟦Kiểm tra bằng cách đặt thiết bị ngoài trời 15 phút.⟧

**Cửa ra ngoài trời mở suốt đêm (đêm 19–20/11).** Với hai người ngủ, CO2 không tăng dần như đêm đóng kín mà đi ngang quanh 1015 ppm (trung bình 01:30–07:30). Nếu lấy mức thải 0,013 m³/giờ mỗi người [KT] và không khí vào ở 420 ppm, mức ổn định này ứng với khoảng 45 m³/giờ không khí sạch, tức 0,5 lần trao đổi mỗi giờ. Đây là ước lượng từ trạng thái ổn định, phụ thuộc trực tiếp vào hai con số giả định đó. Nó cùng bậc với lưu lượng của quạt dự kiến (khoảng 63 m³/giờ ở mục 2.9), nên đêm này cho một hình dung thực tế về mức CO2 mà quạt có thể giữ được: quanh 1000 ppm chứ không thấp hơn nhiều.

Mỗi kiểu mở cửa mới có một lần đo. ⟦Lặp lại để có độ lặp lại.⟧

**So sánh ba đêm đo.** Ba đêm liên tiếp rơi vào ba điều kiện thông gió và số người khác nhau, nên quỹ đạo CO2 ban đêm minh họa trực tiếp ảnh hưởng của cửa và số người:

| Đêm | Cửa | Số người | CO2 ban đêm | Độ dốc (ppm/giờ) |
|---|---|---|---|---|
| 1 (18–19/11) | đóng kín | 2 | tăng dần, vượt 1500 ppm | +144 |
| 2 (19–20/11) | mở ra ngoài trời | 2 | đi ngang quanh 1000 ppm | +9 |
| 3 (20–21/11) | mở | 1 | giảm dần về khoảng 780 ppm | −34 |

![Hình 4.x. So sánh CO2 ban đêm của ba đêm đo](../../analysis/python/figures/nights_comparison.png)

*Hình 4.x. CO2 ban đêm (trung bình 1 phút, đã lọc) của ba đêm, vẽ theo giờ kể từ 23:00. Độ dốc trong chú thích là hệ số góc khớp tuyến tính của từng đường.*

Khi đóng kín phòng với hai người, CO2 tăng đều và trong đêm đầu đã vượt ngưỡng cảnh báo 1500 ppm; đây là kịch bản mà hệ thống cần cảnh báo và quạt cần can thiệp. Khi mở cửa ra ngoài trời, thông gió cân bằng với lượng CO2 hai người thải ra nên nồng độ giữ quanh ngưỡng lưu ý 1000 ppm. Khi chỉ còn một người và vẫn mở cửa, thông gió vượt nguồn thải nên nồng độ giảm về mức thấp. Độ dốc đêm đầu (+144 ppm/giờ) nằm trong khoảng 110–160 ppm/giờ ước lượng ở phần phòng đóng kín; lưu ý đêm này là đêm đầu cảm biến vừa cấp nguồn nên đoạn đầu số đo xuất phát từ mức sàn khoảng 380 ppm trong lúc ổn định hóa, làm độ dốc hơi cao hơn trạng thái ổn định thật. Ở đêm thứ ba, thiết bị bị khởi động lại lúc 22:55 (laptop cấp nguồn cho nó bị gập lại); sau đó cảm biến đọc quá cao trong lúc ổn định lại, nên đoạn 22:55–23:25 được loại khỏi đường đêm 3 như nhiễu khởi động, không phải chất lượng không khí thật — độ dốc −34 ppm/giờ tính trên phần số đo đã ổn định. Ba đêm cho thấy nồng độ CO2 trong phòng do cân bằng giữa số người và thông gió quyết định, đúng như mô hình một vùng dùng ở mục 2.9.

Nguồn: `python -m aqm_forecast.ventilation <log> --start "2026-11-19 16:02" --end "2026-11-19 16:45" --volume 90`; với lần thứ hai, `--start "2026-11-20 10:35" --end "2026-11-20 11:20"` trên log của ngày đo thứ hai. Hình so sánh ba đêm: `python -m aqm_forecast.compare_nights`.

### 4.6.2. So sánh các luật điều khiển

- ⟦Bảng: với mỗi chế độ (không điều khiển, hai vị trí, PI, theo dự báo), đỉnh CO2, thời gian CO2 trên ngưỡng, thời gian quạt chạy quy đổi, số lần khởi động quạt.⟧
- ⟦Hình: CO2 và tốc độ quạt qua đêm, mỗi chế độ một đêm tiêu biểu.⟧
- ⟦Lưu ý khi so sánh: các đêm khác nhau có điều kiện khác nhau; nêu rõ số người và điều kiện từng đêm.⟧
- ⟦Kết quả vòng bụi và vòng độ ẩm: đồ thị đóng cắt quanh ngưỡng.⟧
- ⟦So sánh với kết quả mô phỏng ở mục 2.9 và giải thích chỗ khác nhau.⟧

## 4.7. Chạy lại số liệu thật qua mã nguồn thiết bị

Số liệu ngày đo đầu tiên được ghi bằng firmware bản đầu (chỉ có lọc Kalman và cảnh báo ngưỡng). Để biết firmware hiện tại sẽ xử sự thế nào trên cùng ngày đó mà chưa cần nạp lại và đo lại, 85 696 số đo CO2 thô đã ghi được đưa lần lượt qua chính mã nguồn của thiết bị, biên dịch chạy trên máy tính: lọc, giám sát ngưỡng, dự báo, cảnh báo sớm, còi (giả định không ai bấm nút tắt còi).

| Cấu hình | Số lần đổi mức cảnh báo, ngày 1 / ngày 2 | Số cảnh báo sớm (số lần đúng), ngày 1 / ngày 2 | Số đợt còi, ngày 1 / ngày 2 |
|---|---|---|---|
| Firmware bản đầu: chỉ Kalman, dự báo xu hướng, vùng trễ 50 ppm, nhắc còi mỗi phút | 61 / 20 | 37 (17) / 35 (10) | 338 / 42 |
| Thêm giới hạn tốc độ; vùng trễ 100 ppm, nhắc còi 30 phút | 14 / 6 | 31 (15) / 27 (7) | 28 / 27 |
| Như trên, thêm xác nhận cảnh báo sớm 3 phút | 14 / 6 | 21 (11) / 22 (6) | 26 / 22 |
| Như trên, dự báo độ trôi thay cho xu hướng, không xác nhận | 14 / 6 | 2 (2) / 0 | 18 / 3 |
| **Cấu hình hiện tại:** giới hạn tốc độ, độ trôi, xác nhận 3 phút, vùng trễ 100 ppm, nhắc còi 30 phút | 14 / 6 | 1 (1) / 0 | 18 / 3 |
| Cấu hình hiện tại nhưng vùng trễ 50 ppm và nhắc còi mỗi phút | 30 / 18 | 1 (1) / 1 (1) | 314 / 10 |

Ngày 1 là 18–19/11 (85 696 mẫu; phòng đóng kín ban đêm, CO2 lên tới 1700 ppm; 5,2 giờ ở mức bình thường, 12,5 giờ mức lưu ý, 6,1 giờ mức cảnh báo). Ngày 2 là 19–20/11 (62 934 mẫu; cửa mở, CO2 trong khoảng 700–1180 ppm; 8,3 giờ bình thường, 9,2 giờ lưu ý). Các tham số được chọn trên ngày 1; ngày 2 không tham gia vào việc chọn tham số. Một cảnh báo sớm được tính là đúng nếu ngưỡng tương ứng bị chạm trong 40 phút sau đó. CO2 sau lọc lớn nhất của ngày 1 là 11 102 ppm với firmware bản đầu và 1702 ppm với khâu giới hạn tốc độ.

Cảnh báo sớm chỉ xét ngưỡng kế tiếp phía trên mức cảnh báo đang bật. Bản đầu của phép thử này xét cả ngưỡng mà mức cảnh báo của nó còn đang được giữ bởi vùng trễ, và cho con số cao hơn nhiều (9 cảnh báo sớm ở ngày 1); đó là lỗi của firmware, đã được sửa.

Nhận xét:

- Khâu giới hạn tốc độ loại hết các đợt vọt do hơi thở: giá trị lớn nhất sau lọc của ngày 1 từ 11 102 xuống 1702 ppm.
- Vùng trễ 100 ppm và việc nhắc còi 30 phút có tác dụng trên cả ngày không dùng để chọn tham số: số lần đổi mức từ 20 xuống 6, số đợt còi từ 42 xuống 3.
- Cảnh báo sớm là phần yếu nhất. Với dự báo độ trôi, thiết bị gần như không phát cảnh báo sớm: một lần cho 7 lần mức cảnh báo tăng ở ngày 1, không lần nào cho 3 lần ở ngày 2. Với dự báo xu hướng 10 phút thì ngược lại: 21–22 cảnh báo mỗi ngày, trong đó một nửa đến ba phần tư không thành sự thật. Trên số liệu hiện có, chưa có cấu hình nào vừa báo trước được phần lớn các lần vượt ngưỡng vừa ít báo nhầm. ⟦Đây là kết quả cần trao đổi với giáo viên hướng dẫn; xem các hướng xử lý ở mục 4.5.⟧

Nguồn: `python -m aqm_forecast.replay_export <log> <csv>`, rồi `pio test -e native -f test_replay -v` với biến môi trường `AQM_REPLAY_LOG` trỏ tới file đó.

## 4.8. Đánh giá chung và hạn chế

- ⟦Đối chiếu từng yêu cầu F1–F6, N1–N6 ở mục 2.1 với kết quả: đạt, đạt một phần, chưa đạt.⟧
- Hạn chế đã biết, cần nêu thẳng:
  - Cảm biến CO2 theo nguyên lý dẫn nhiệt có sai số tuyệt đối lớn và không được đối chiếu với thiết bị chuẩn; các kết luận dựa trên diễn biến tương đối.
  - Số liệu chỉ từ một phòng, một mùa, khoảng ⟦...⟧ đêm.
  - ⟦Các hạn chế khác phát sinh khi làm.⟧
