# Tài liệu tham khảo (danh sách sơ bộ)

Mọi mục dưới đây phải được mở ra kiểm tra trước khi đưa vào báo cáo: đúng tên, tác giả, năm, và đúng là nó nói điều bản thảo đang trích. Mục nào không tìm lại được thì bỏ câu trích tương ứng. Định dạng cuối cùng theo mẫu của khoa.

## Chất lượng không khí và sức khỏe

| Trích trong bản thảo | Tài liệu cần tìm | Dùng để chứng minh | Đã kiểm tra |
|---|---|---|---|
| Klepeis và cộng sự, 2001 | The National Human Activity Pattern Survey (NHAPS), Journal of Exposure Analysis and Environmental Epidemiology | Tỉ lệ thời gian con người ở trong nhà | ☐ |
| Satish và cộng sự, 2012 | Is CO2 an indoor pollutant? Direct effects of low-to-moderate CO2 concentrations on human decision-making performance, Environmental Health Perspectives | CO2 ảnh hưởng tới khả năng ra quyết định | ☐ |
| Allen và cộng sự, 2016 | Associations of cognitive function scores with carbon dioxide, ventilation, and volatile organic compound exposures in office workers, Environmental Health Perspectives | CO2 và thông gió ảnh hưởng tới nhận thức | ☐ |
| Strøm-Tejsen và cộng sự, 2016 | The effects of bedroom air quality on sleep and next-day performance, Indoor Air | Chất lượng không khí phòng ngủ và giấc ngủ | ☐ |
| Persily và de Jonge, 2017 | Carbon dioxide generation rates for building occupants, Indoor Air | Lượng CO2 một người thải ra | ☐ |
| WHO, 2021 | WHO global air quality guidelines | Giới hạn PM2.5 | ☐ |
| TCVN 13521:2022 | Nhà ở và nhà công cộng – Các thông số chất lượng không khí trong nhà | Giới hạn CO2 trong nhà tại Việt Nam | ☐ |
| QCVN 05:2023/BTNMT | Quy chuẩn kỹ thuật quốc gia về chất lượng không khí | Giới hạn bụi tại Việt Nam | ☐ |
| ASHRAE 62.1 | Ventilation and Acceptable Indoor Air Quality | Cơ sở của mức 1000 ppm | ☐ |
| NOAA | Trends in Atmospheric Carbon Dioxide | Nồng độ CO2 ngoài trời hiện nay | ☐ |

## Lý thuyết

| Trích trong bản thảo | Tài liệu cần tìm | Đã kiểm tra |
|---|---|---|
| Kalman, 1960 | A new approach to linear filtering and prediction problems, Journal of Basic Engineering | ☐ |
| Box và Jenkins | Time Series Analysis: Forecasting and Control | ☐ |
| Hochreiter và Schmidhuber, 1997 | Long short-term memory, Neural Computation | ☐ |
| OASIS, 2014 | MQTT Version 3.1.1 | ☐ |
| Một giáo trình xử lý tín hiệu số (ví dụ Oppenheim và Schafer) | Thiết kế FIR bằng phương pháp cửa sổ, bộ lọc IIR | ☐ |
| Một giáo trình điều khiển tự động | Điều khiển PI, chống bão hòa tích phân | ☐ |

## Tài liệu kỹ thuật của linh kiện

| Linh kiện | Tài liệu | Có trong `docs/datasheets` |
|---|---|---|
| ESP32-S3 | Datasheet và Technical Reference Manual của Espressif | ☐ |
| Sensirion STCC4 | Datasheet; trang wiki DFRobot SEN0678 | ☐ |
| Sensirion SHT30 | Datasheet SHT3x-DIS | ☐ |
| ASAIR APM2000 | Datasheet | ☑ |
| ASAIR AGS10 | Datasheet (giao thức I2C, dải đo, sai số, thời gian làm nóng) | ☐ |
| GC9A01 | Datasheet của IC điều khiển màn hình | ☐ |

## Kết quả kiểm tra sơ bộ (19/11/2026, tìm kiếm trên web)

Chỉ kiểm tra thông tin thư mục và tóm tắt; chưa đọc toàn văn bài nào.

| Tài liệu | Kết quả | Nguồn |
|---|---|---|
| WHO, 2021 | Xác nhận: PM2.5 trung bình 24 giờ 15 µg/m³, trung bình năm 5 µg/m³; công bố 22/9/2021 | https://www.iqair.com/newsroom/2021-who-air-quality-guidelines |
| TCVN 13521:2022 | Xác nhận tiêu chuẩn tồn tại, công bố theo Quyết định 1686/QĐ-BKHCN ngày 29/8/2022, tự nguyện áp dụng. Mức CO2 1000 ppm mới thấy qua bài báo trích lại, chưa thấy bảng gốc | https://hethongphapluat.com/national-standards-tcvn-13521-2022-for-residential-and-public-buildings-indoor-air-quality-parameters.html |
| QCVN 05:2023/BTNMT | Chưa xác nhận được giá trị PM2.5; đơn vị trong quy chuẩn là µg/Nm³ | https://thuvienphapluat.vn/TCVN/Tai-nguyen-Moi-truong/QCVN-05-2023-BTNMT-Chat-luong-khong-khi-919891.aspx |
| Persily và de Jonge, 2017 | Xác nhận: Indoor Air 27(5), 868–879, DOI 10.1111/ina.12383. Giá trị cho người đang ngủ chưa xác nhận, cần tra bảng trong bài | https://pmc.ncbi.nlm.nih.gov/articles/PMC5907511 |
| Strøm-Tejsen và cộng sự, 2016 | Xác nhận: Indoor Air 26(5), 679–686, DOI 10.1111/ina.12254. Tóm tắt: CO2 thấp hơn đi kèm chất lượng giấc ngủ, mức tỉnh táo và kết quả kiểm tra tư duy ngày hôm sau tốt hơn | https://www.ashrae.org/news/ashraejournal/using-indoor-air-quality-tactics-to-sleep-better-at-night-perform-well-the-next-day |

## Công trình liên quan (tìm được, chưa đọc)

| Công trình | Nội dung theo tóm tắt | Nguồn |
|---|---|---|
| Mota và cộng sự, Sensors 25(6), 1683, 2025 | Kiến trúc IoT giám sát không khí trong nhà khi ngủ; ESP32, MQTT, InfluxDB, CO2 | https://www.ncbi.nlm.nih.gov/pmc/articles/PMC11945692/ |
| Ivković, IJEEC | ESP32, cảm biến đa thông số M701, MQTT, đối chiếu tiêu chuẩn | https://ijeec.etf.ues.rs.ba/index.php/ijeec/article/view/203 |
| Applied Sciences 13(19), 10858, 2023 | So sánh ARIMA và LSTM cho CO2 trong khoang xe; ARIMA sai số thấp hơn | https://mdpi.com/2076-3417/13/19/10858 |
| Bài năm 2026, mã mmce-2026-0001 | LSTM, rừng ngẫu nhiên, ARIMA trên dữ liệu văn phòng một năm | https://reference-global.com/article/10.2478/mmce-2026-0001 |
| Kỷ yếu AIVC, 2023 | Thông gió thu hồi năng lượng điều khiển theo CO2 trong phòng ngủ thử nghiệm | https://www.aivc.org/node/39469 |
| Momeni và cộng sự, ECOS 2020 | Thông gió theo nhu cầu dựa trên dữ liệu, nhận biết có người bằng học máy | https://core.ac.uk/download/516411654.pdf |
| Lawrence Berkeley National Laboratory | Hạn chế của thông gió theo CO2 trong nhà ở do độ trễ | https://svach.lbl.gov/?p=39 |

Còn thiếu: 1–2 bài dự báo CO2 trong phòng học hoặc nhà ở có nêu tầm dự báo và sai số; 1–2 bài điều khiển thông gió theo mô hình dự báo. Tìm trên Google Scholar và IEEE Xplore, ưu tiên bài từ 2019 trở lại đây.
