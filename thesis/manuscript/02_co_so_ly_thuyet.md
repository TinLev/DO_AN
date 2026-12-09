# Chương 1. Cơ sở lý thuyết

## 1.1. Chất lượng không khí trong nhà và các thông số đánh giá

### 1.1.1. Khí CO2

CO2 trong nhà chủ yếu do con người thở ra. Bản thân CO2 ở nồng độ thường gặp trong nhà không độc, nhưng nó là chỉ báo tốt cho mức độ thông gió: nơi nào CO2 cao thì các chất ô nhiễm khác do con người và vật dụng phát ra cũng tích tụ theo. Không khí ngoài trời hiện có khoảng 420 ppm CO2 [KT: số liệu NOAA năm gần nhất]. Mức 1000 ppm thường được dùng làm giới hạn cho không khí trong nhà được thông gió tốt; tiêu chuẩn Việt Nam TCVN 13521:2022 về các thông số chất lượng không khí trong nhà (công bố theo Quyết định 1686/QĐ-BKHCN ngày 29/8/2022, áp dụng tự nguyện) cũng dùng mức này [KT: tra trực tiếp bảng giới hạn trong TCVN 13521:2022; con số 1000 ppm mới được xác nhận qua một bài báo trích dẫn tiêu chuẩn]. Đề tài dùng ba ngưỡng làm việc là 1000, 1500 và 2000 ppm, tương ứng ba mức lưu ý, cảnh báo và nguy hiểm ⟦xác nhận lại nguồn cho hai ngưỡng sau⟧.

### 1.1.2. Mô hình cân bằng khối của CO2 trong phòng

Coi không khí trong phòng được trộn đều, nồng độ CO2 $C$ (ppm) trong phòng thể tích $V$ (m³) thay đổi theo phương trình cân bằng khối:

$$\frac{dC}{dt} = \frac{nG}{V}\cdot 10^{6} - \lambda\,(C - C_{o})$$

trong đó $n$ là số người, $G$ là lượng CO2 mỗi người thải ra (m³/h; với người đang ngủ vào khoảng 0,013 m³/h [KT: Persily và de Jonge, 2017]), $\lambda$ là bội số trao đổi không khí (số lần thay không khí mỗi giờ) và $C_{o}$ là nồng độ ngoài trời.

Nghiệm của phương trình là một đường hàm mũ tiến về giá trị xác lập

$$C_{\infty} = C_{o} + \frac{nG}{\lambda V}\cdot 10^{6}$$

với hằng số thời gian $\tau = 1/\lambda$. Ví dụ, phòng 90 m³ (30 m², trần cao 3 m), hai người ngủ, $\lambda = 0{,}3$ lần/giờ cho $C_{\infty} \approx 1380$ ppm và $\tau \approx 3{,}3$ giờ. Mô hình này giải thích hai đặc điểm quan trọng cho các phần sau: CO2 trong phòng kín biến thiên chậm và trơn (nên lọc thông thấp không làm mất thông tin), và tốc độ tăng hiện tại chứa thông tin về giá trị tương lai (nên dự báo ngắn hạn là khả thi). Tăng $\lambda$ bằng quạt thông gió là cách trực tiếp để hạ $C_{\infty}$, đây là cơ sở của vòng điều khiển ở mục 1.7.

### 1.1.3. Bụi mịn, nhiệt độ và độ ẩm

Bụi mịn được phân loại theo đường kính khí động học: PM10, PM2.5 và PM1.0 là khối lượng các hạt nhỏ hơn 10, 2,5 và 1 µm trong một mét khối không khí. Hạt càng nhỏ càng vào sâu trong đường hô hấp. Tổ chức Y tế Thế giới khuyến nghị nồng độ PM2.5 trung bình 24 giờ không quá 15 µg/m³ và trung bình năm không quá 5 µg/m³ [WHO Global Air Quality Guidelines, 2021]; quy chuẩn Việt Nam cho không khí xung quanh là ⟦...⟧ µg/Nm³ trung bình 24 giờ [KT: QCVN 05:2023/BTNMT, Bảng 1; giá trị cần tra trực tiếp trong văn bản].

Nhiệt độ và độ ẩm quyết định cảm giác tiện nghi; độ ẩm cao kéo dài còn tạo điều kiện cho nấm mốc. Vùng tiện nghi thường được lấy là ⟦...⟧ °C và 40–70 % [KT].

## 1.2. Nguyên lý các cảm biến sử dụng

### 1.2.1. Cảm biến CO2 theo nguyên lý dẫn nhiệt (Sensirion STCC4)

CO2 dẫn nhiệt kém hơn không khí. Cảm biến có một phần tử vi cơ được nung nóng; lượng nhiệt truyền từ phần tử ra khí xung quanh phụ thuộc độ dẫn nhiệt của hỗn hợp khí, từ đó suy ra tỉ lệ CO2. Hơi nước cũng làm thay đổi độ dẫn nhiệt, nên cảm biến cần biết nhiệt độ và độ ẩm để bù; trên module sử dụng, việc này do một cảm biến SHT40 gắn kèm đảm nhiệm. Cảm biến có cơ chế tự hiệu chuẩn, giả định rằng nó được tiếp xúc với không khí sạch (khoảng 400 ppm) ít nhất mỗi tuần một lần.

Thông số chính theo nhà sản xuất: dải đo 400–5000 ppm, sai số ±(100 ppm + 10 % giá trị đo), thời gian đáp ứng khoảng 20 giây, chu kỳ đo 1 giây [KT: datasheet STCC4, wiki DFRobot SEN0678]. So với cảm biến quang (NDIR hoặc quang âm), cảm biến dẫn nhiệt nhỏ và rẻ hơn nhưng sai số lớn hơn và nhạy với độ ẩm. Đặc điểm này là lý do đề tài chú trọng phần phân tích nhiễu và lọc số.

### 1.2.2. Cảm biến nhiệt độ, độ ẩm (Sensirion SHT30)

Độ ẩm được đo bằng tụ điện có lớp điện môi polyme hút ẩm: điện dung thay đổi theo lượng hơi nước hấp thụ. Nhiệt độ được đo bằng cảm biến bán dẫn kiểu vùng cấm. Kết quả được số hóa và truyền qua I2C kèm mã kiểm tra CRC-8. Sai số điển hình ±⟦...⟧ °C và ±⟦...⟧ % [KT: datasheet SHT3x].

### 1.2.3. Cảm biến bụi theo nguyên lý tán xạ laser (ASAIR APM2000)

Quạt hút không khí qua một buồng đo có tia laser chiếu ngang. Mỗi hạt bụi đi qua làm tán xạ ánh sáng; một điốt quang thu ánh sáng tán xạ và mạch xử lý suy ra kích thước và số lượng hạt theo lý thuyết Mie, rồi quy đổi thành nồng độ khối lượng. Dải đo 0–1000 µg/m³, sai số ±15 µg/m³ ở vùng dưới 100 µg/m³, chu kỳ cập nhật 1 giây [datasheet APM2000].

### 1.2.4. Cảm biến hợp chất hữu cơ bay hơi (ASAIR AGS10)

TVOC là tổng nồng độ các hợp chất hữu cơ bay hơi trong không khí, phát ra từ sơn, keo dán, đồ gỗ ép, chất tẩy rửa và từ chính con người. Cảm biến thuộc loại bán dẫn oxit kim loại chế tạo bằng công nghệ vi cơ: một lớp oxit kim loại được nung nóng, các khí khử bám lên bề mặt làm thay đổi điện trở của lớp này, và mạch xử lý quy đổi điện trở thành nồng độ TVOC [KT: datasheet AGS10]. Loại cảm biến này không phân biệt được từng chất, nên số đo là một chỉ số tổng hợp và chỉ có ý nghĩa tương đối.

Thông số chính theo nhà cung cấp module: dải đo 0–99 999 ppb, sai số ±25 %, thời gian làm nóng 120 giây, chu kỳ đọc không ngắn hơn 2 giây, giao tiếp I2C với tốc độ không quá 15 kHz [KT: datasheet AGS10; số liệu hiện lấy từ trang bán hàng]. Hai hệ quả cho thiết kế: cảm biến cần một bus I2C riêng tốc độ thấp, và phần tử nung của nó phải đặt xa cảm biến nhiệt độ và cảm biến CO2. ⟦Bổ sung ngưỡng TVOC tham chiếu và nguồn trích dẫn.⟧

## 1.3. Vi điều khiển ESP32-S3 và FreeRTOS

ESP32-S3 là vi điều khiển hai nhân 32 bit, xung nhịp tới 240 MHz, tích hợp WiFi 2,4 GHz và Bluetooth LE. Module sử dụng có ⟦16⟧ MB flash và ⟦8⟧ MB RAM mở rộng [KT: datasheet ESP32-S3].

FreeRTOS là hệ điều hành thời gian thực có bộ lập lịch ưu tiên, cho phép chia chương trình thành các tác vụ độc lập. Ba cơ chế được dùng trong đề tài:

- **Tác vụ và mức ưu tiên:** tác vụ ưu tiên cao hơn luôn được chạy trước. Nhờ đó tác vụ lấy mẫu giữ đúng chu kỳ dù các tác vụ khác (ghi flash, truyền mạng) có thời gian thực hiện thay đổi.
- **Hàng đợi:** truyền dữ liệu giữa các tác vụ theo kiểu sao chép, bên gửi và bên nhận không dùng chung biến.
- **Khóa loại trừ (mutex):** bảo vệ tài nguyên dùng chung, ở đây là vùng lưu đệm trên flash.

Hàm `vTaskDelayUntil` cho phép một tác vụ thức dậy theo mốc thời gian tuyệt đối, nên sai lệch không cộng dồn qua các chu kỳ như khi dùng lệnh trễ thông thường.

## 1.4. Giao tiếp I2C và giao thức MQTT

**I2C** là bus nối tiếp hai dây (SDA dữ liệu, SCL xung nhịp) cho phép nhiều thiết bị dùng chung, mỗi thiết bị có một địa chỉ 7 bit. Các đường tín hiệu là cực hở: thiết bị chỉ kéo đường xuống mức thấp, mức cao do điện trở kéo lên tạo ra. Nhờ vậy các thiết bị có điện áp nguồn khác nhau vẫn dùng chung bus được, miễn là điện áp kéo lên phù hợp với thiết bị chịu áp thấp nhất.

**MQTT** là giao thức nhắn tin theo mô hình xuất bản – đăng ký, chạy trên TCP, được thiết kế cho thiết bị hạn chế tài nguyên và đường truyền không ổn định [KT: OASIS MQTT 3.1.1, 2014]. Thiết bị xuất bản bản tin lên một chủ đề; máy chủ trung gian (broker) chuyển bản tin tới các bên đã đăng ký chủ đề đó. Các đặc điểm được dùng:

- **Mức chất lượng dịch vụ (QoS):** QoS 0 gửi một lần không xác nhận; QoS 1 gửi lại cho tới khi broker xác nhận, bảo đảm bản tin đến ít nhất một lần và do đó có thể bị lặp.
- **Bản tin di chúc (last will):** broker tự phát một bản tin thay cho thiết bị khi kết nối bị mất đột ngột, dùng để báo trạng thái ngoại tuyến.
- **Bản tin giữ lại (retained):** broker lưu bản tin cuối của một chủ đề để gửi ngay cho bên đăng ký mới.

## 1.5. Lọc số tín hiệu đo

Tín hiệu đo được mô hình hóa là $z[k] = x[k] + v[k]$, với $x$ là giá trị thật và $v$ là nhiễu đo. Mục tiêu của bộ lọc là ước lượng $x$ từ $z$ theo thời gian thực, nghĩa là chỉ dùng các mẫu hiện tại và quá khứ. Mọi bộ lọc thông thấp đều đánh đổi giữa mức giảm nhiễu và độ trễ.

### 1.5.1. Bộ lọc trung vị

Đầu ra là trung vị của $N$ mẫu gần nhất. Đây là bộ lọc phi tuyến: nó loại bỏ hoàn toàn các xung nhiễu ngắn hơn $N/2$ mẫu mà không làm mờ sườn tín hiệu, điều các bộ lọc tuyến tính không làm được. Nó phù hợp với tín hiệu bụi, vốn hay có các xung đơn lẻ.

### 1.5.2. Bộ lọc FIR

Đầu ra là tổ hợp tuyến tính của $N$ mẫu vào gần nhất:

$$y[k] = \sum_{i=0}^{N-1} h[i]\, z[k-i]$$

Bộ lọc FIR luôn ổn định, và khi hệ số đối xứng thì có pha tuyến tính: mọi thành phần tần số bị trễ như nhau, bằng $(N-1)/2$ mẫu. Trung bình trượt là trường hợp riêng với $h[i] = 1/N$. Đề tài thiết kế FIR thông thấp bằng phương pháp cửa sổ: lấy đáp ứng xung lý tưởng dạng sinc, cắt còn $N$ mẫu và nhân với cửa sổ Hamming để giảm gợn.

Với nhiễu trắng phương sai $\sigma^2$, phương sai nhiễu ở đầu ra là $\sigma^2 \sum h[i]^2$; với trung bình trượt giá trị này là $\sigma^2/N$.

### 1.5.3. Bộ lọc IIR bậc một

$$y[k] = y[k-1] + \alpha\,(z[k] - y[k-1]), \qquad 0 < \alpha \le 1$$

Bộ lọc này (còn gọi là trung bình trượt hàm mũ) chỉ cần nhớ một giá trị. Tần số cắt xấp xỉ $f_c \approx \dfrac{\alpha f_s}{2\pi(1-\alpha)}$ khi $\alpha$ nhỏ, độ trễ ở tần số thấp là $(1-\alpha)/\alpha$ mẫu, và phương sai nhiễu đầu ra là $\sigma^2\,\alpha/(2-\alpha)$.

### 1.5.4. Bộ lọc Kalman vô hướng

Bộ lọc Kalman [Kalman, 1960] ước lượng trạng thái tối ưu theo nghĩa bình phương sai số nhỏ nhất khi biết mô hình của tín hiệu và của nhiễu. Với CO2, đề tài dùng mô hình bước ngẫu nhiên:

$$x[k] = x[k-1] + w[k], \qquad z[k] = x[k] + v[k]$$

trong đó $w$ và $v$ là nhiễu trắng có phương sai $Q$ (mức biến động thật của CO2 trong một chu kỳ) và $R$ (nhiễu đo). Mỗi chu kỳ bộ lọc thực hiện:

$$P^- = P + Q,\qquad K = \frac{P^-}{P^- + R},\qquad \hat{x} \leftarrow \hat{x} + K\,(z - \hat{x}),\qquad P = (1-K)\,P^-$$

Hệ số $K$ quyết định tin vào phép đo mới đến mức nào. Sau vài chục chu kỳ $K$ hội tụ về giá trị xác lập

$$K_\infty = \frac{P^-_\infty}{P^-_\infty + R}, \qquad P^-_\infty = \frac{Q + \sqrt{Q^2 + 4QR}}{2}$$

Ở trạng thái xác lập, bộ lọc Kalman vô hướng tương đương bộ lọc IIR bậc một với $\alpha = K_\infty$. Điểm khác là hệ số không phải chọn theo cảm tính mà suy ra từ $Q$ và $R$, hai đại lượng đo được từ số liệu; ngoài ra trong giai đoạn khởi động $K$ lớn nên bộ lọc bám nhanh rồi mới giảm dần.

## 1.6. Dự báo chuỗi thời gian

Cho chuỗi $y[1..t]$, bài toán là ước lượng $y[t+h]$ với $h$ là tầm dự báo.

### 1.6.1. Mô hình nền

- **Giữ nguyên giá trị:** $\hat{y}[t+h] = y[t]$. Đây là mốc so sánh bắt buộc: một mô hình chỉ có giá trị nếu tốt hơn mốc này.
- **Ngoại suy xu hướng:** khớp một đường thẳng bằng bình phương tối thiểu qua $W$ điểm gần nhất rồi kéo dài. Không cần huấn luyện.

### 1.6.2. Mô hình tự hồi quy

Mô hình AR bậc $p$ biểu diễn giá trị hiện tại bằng tổ hợp tuyến tính của $p$ giá trị trước đó [Box và Jenkins]. Vì CO2 có mức nền thay đổi chậm, đề tài áp dụng AR trên sai phân bậc một $d[t] = y[t] - y[t-1]$:

$$d[t] = c + \sum_{i=1}^{p} a_i\, d[t-i] + b\,u[t] + e[t]$$

trong đó $u[t]$ là biến ngoại sinh (trạng thái có người trong phòng; khi có thành phần này mô hình được gọi là ARX). Các hệ số được ước lượng bằng bình phương tối thiểu trên tập huấn luyện. Dự báo nhiều bước được tính đệ quy: mỗi sai phân dự báo được đưa trở lại làm đầu vào cho bước kế tiếp. Mô hình chỉ gồm vài phép nhân cộng nên chạy được trên vi điều khiển.

### 1.6.3. Mạng LSTM

LSTM [Hochreiter và Schmidhuber, 1997] là mạng nơ-ron hồi quy được thiết kế để học các phụ thuộc dài trong chuỗi. Mỗi ô LSTM giữ một trạng thái nhớ $c_t$ và một trạng thái ẩn $h_t$, cập nhật qua ba cổng:

$$f_t = \sigma(W_f[h_{t-1}, x_t] + b_f), \quad i_t = \sigma(W_i[h_{t-1}, x_t] + b_i), \quad o_t = \sigma(W_o[h_{t-1}, x_t] + b_o)$$

$$c_t = f_t \odot c_{t-1} + i_t \odot \tanh(W_c[h_{t-1}, x_t] + b_c), \qquad h_t = o_t \odot \tanh(c_t)$$

Cổng quên $f_t$ quyết định giữ lại bao nhiêu trạng thái cũ, cổng vào $i_t$ quyết định ghi thêm bao nhiêu thông tin mới, cổng ra $o_t$ quyết định phần nào của trạng thái nhớ được đưa ra. Nhờ đường truyền cộng của $c_t$, gradient không bị triệt tiêu nhanh như ở mạng hồi quy thông thường.

Khác với mô hình AR, LSTM học được quan hệ phi tuyến, ví dụ tốc độ tăng CO2 chậm dần khi phòng tiến về trạng thái cân bằng. Đổi lại, nó cần nhiều dữ liệu huấn luyện hơn, tốn tài nguyên tính toán hơn và khó giải thích hơn. Trong đề tài, LSTM được huấn luyện và chạy trên máy tính hoặc máy chủ; mô hình AR chạy trên vi điều khiển.

### 1.6.4. Đánh giá dự báo

Với $N$ lần dự báo, sai số $e_i = \hat{y}_i - y_i$:

$$\mathrm{MAE} = \frac{1}{N}\sum |e_i|, \qquad \mathrm{RMSE} = \sqrt{\frac{1}{N}\sum e_i^2}$$

RMSE phạt nặng các sai số lớn hơn MAE. Điểm kỹ năng so với mô hình giữ nguyên giá trị là $1 - \mathrm{RMSE}/\mathrm{RMSE}_{\text{nền}}$; giá trị dương nghĩa là tốt hơn mốc.

Dữ liệu chuỗi thời gian không được xáo trộn khi chia tập. Đề tài dùng đánh giá cuốn chiếu: mô hình được khớp trên phần đầu của chuỗi, sau đó tại mỗi thời điểm của phần còn lại chỉ được dùng dữ liệu tới thời điểm đó để dự báo, giống hệt điều kiện khi chạy thật.

Riêng với cảnh báo sớm, sai số trung bình chưa nói hết: điều cần biết là mỗi lần CO2 sắp vượt ngưỡng, hệ thống có báo trước không và trước bao lâu. Các chỉ tiêu dùng là số sự kiện được báo trước, số sự kiện bị bỏ sót, số lần báo nhầm và thời gian báo trước trung bình.

## 1.7. Điều khiển

### 1.7.1. Điều khiển hai vị trí có vùng trễ

Cơ cấu chấp hành chỉ có hai trạng thái bật và tắt. Để tránh đóng cắt liên tục khi tín hiệu dao động quanh ngưỡng, dùng hai ngưỡng: bật khi giá trị vượt ngưỡng trên, tắt khi xuống dưới ngưỡng dưới, và giữ nguyên trạng thái ở khoảng giữa. Luật này đơn giản và bền vững, nhược điểm là đại lượng điều khiển luôn dao động trong vùng trễ và cơ cấu chấp hành chạy ở công suất tối đa mỗi lần bật.

### 1.7.2. Điều khiển PI

Tín hiệu điều khiển là tổng của thành phần tỉ lệ với sai lệch $e = y - y_{đặt}$ và thành phần tích phân của sai lệch:

$$u[k] = K_p\,e[k] + I[k], \qquad I[k] = I[k-1] + K_i\,e[k]\,T$$

Thành phần tích phân triệt tiêu sai lệch tĩnh. Vì tốc độ quạt bị giới hạn trong khoảng 0–100 %, cần chống bão hòa tích phân: khi đầu ra đã chạm giới hạn thì ngừng cộng dồn $I$, nếu không $I$ sẽ lớn quá mức và làm hệ thống phản ứng chậm khi sai lệch đổi dấu.

### 1.7.3. Điều khiển theo dự báo

Thay vì phản ứng với giá trị hiện tại, bộ điều khiển dùng giá trị dự báo ở một khoảng thời gian tới: cơ cấu chấp hành được bật khi dự báo cho thấy ngưỡng sắp bị vượt. Cách này bù được quán tính của đối tượng, với điều kiện dự báo đủ tin cậy; dự báo sai sẽ dẫn tới bật thừa hoặc bật muộn.

## 1.8. Các công trình liên quan

Mục này là bản nháp dựng từ thông tin thư mục và tóm tắt của các bài báo; chưa bài nào được đọc toàn văn. Mỗi bài phải được đọc lại trước khi giữ câu mô tả tương ứng [KT].

### 1.8.1. Hệ thống giám sát chất lượng không khí trên nền IoT

Mota và cộng sự (2025) xây dựng một kiến trúc IoT giám sát chất lượng không khí trong nhà và thử nghiệm trong thời gian ngủ; hệ thống dùng ESP32, truyền dữ liệu bằng MQTT và lưu trong cơ sở dữ liệu chuỗi thời gian InfluxDB [KT: Sensors 25(6), 1683, DOI 10.3390/s25061683]. Đây là công trình gần với đề tài nhất về bối cảnh (phòng ngủ) và công nghệ. Ivković mô tả một hệ thống dùng ESP32 với cảm biến đa thông số và MQTT, đối chiếu kết quả với các tiêu chuẩn châu Âu và quốc tế [KT: IJEEC, Đại học Đông Sarajevo]. Nhiều hệ thống tương tự dùng các nền tảng đám mây có sẵn như ThingSpeak, Firebase hoặc Arduino IoT Cloud ⟦chọn 1–2 bài tiêu biểu sau khi đọc⟧.

Điểm chung của nhóm công trình này là dừng ở thu thập và hiển thị. ⟦Kiểm tra lại nhận định này sau khi đọc: có bài nào xử lý mất kết nối, lọc nhiễu trên thiết bị, hoặc dự báo không.⟧

### 1.8.2. Dự báo nồng độ CO2

Các nghiên cứu so sánh mô hình thống kê và mạng nơ-ron cho kết quả không thống nhất. Một nghiên cứu về CO2 trong khoang xe báo cáo mô hình ARIMA có sai số (MAPE, RMSE) thấp hơn LSTM, và kết luận việc chọn mô hình phải dựa vào đặc điểm dữ liệu [KT: Applied Sciences 13(19), 10858, 2023]. Ngược lại, một nghiên cứu trên dữ liệu văn phòng một năm báo cáo LSTM và rừng ngẫu nhiên đạt độ chính xác cao (R² > 0,97) [KT: bài năm 2026, mã mmce-2026-0001]. ⟦Bổ sung 1–2 bài dự báo CO2 trong phòng học hoặc nhà ở, nêu tầm dự báo và sai số.⟧

Nhận xét rút ra cho đề tài: không thể mặc định mô hình phức tạp hơn sẽ tốt hơn; cần so sánh trên chính dữ liệu của mình và luôn kèm mô hình nền. Đây là lý do đề tài đánh giá cả mô hình giữ nguyên giá trị, ngoại suy xu hướng, AR và LSTM bằng cùng một quy trình.

### 1.8.3. Điều khiển thông gió theo nhu cầu

Thông gió theo nhu cầu dựa trên CO2 (demand-controlled ventilation) điều chỉnh lưu lượng gió theo nồng độ CO2 đo được. Một thử nghiệm năm 2023 trong phòng ngủ thử nghiệm, với tối đa bốn người ngủ mô phỏng, cho thấy chiến lược chuyển lưu lượng gió giữa bốn mức giữ được CO2 dưới giới hạn của ASHRAE 62.2 (cao hơn ngoài trời 700 ppm) [KT: kỷ yếu AIVC 2023]. Một tổng hợp của Phòng thí nghiệm Lawrence Berkeley lưu ý rằng trong nhà ở, cách điều khiển này gặp hạn chế vì có độ trễ đáng kể giữa lúc người vào phòng và lúc CO2 đạt ngưỡng điều khiển [KT: svach.lbl.gov]. Momeni và cộng sự (2020) đề xuất thông gió theo nhu cầu dựa trên dữ liệu, dùng học máy để nhận biết có người [KT: kỷ yếu ECOS 2020].

Độ trễ nêu trên chính là động cơ cho hướng điều khiển theo dự báo của đề tài: nếu dự báo được CO2 trước 15–30 phút thì có thể thông gió trước khi ngưỡng bị vượt. Trong phạm vi tìm kiếm sơ bộ, chưa thấy công trình nào dự báo CO2 phòng ngủ ngay trên vi điều khiển và dùng dự báo đó để điều khiển thông gió ⟦khẳng định này cần một lượt tìm kiếm kỹ hơn trước khi viết vào báo cáo⟧.

### 1.8.4. Bảng so sánh

| Công trình | Đối tượng | Truyền thông, lưu trữ | Lọc trên thiết bị | Dự báo | Điều khiển |
|---|---|---|---|---|---|
| Mota và cộng sự, 2025 | Phòng ngủ | MQTT, InfluxDB | ⟦...⟧ | ⟦...⟧ | ⟦...⟧ |
| ⟦...⟧ | | | | | |
| Đề tài này | Phòng ngủ | MQTT, lưu đệm và gửi bù, PostgreSQL | Kalman, trung vị, IIR | AR trên thiết bị, LSTM trên máy chủ | Hai vị trí, PI, theo dự báo |
