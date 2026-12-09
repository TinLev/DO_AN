# Giao diện MQTT

Thiết bị là bên xuất bản (publisher). Mã thiết bị `<id>` lấy từ `secrets::kDeviceId`, ví dụ `aqm-01`.

## Chủ đề

| Chủ đề | QoS | Giữ lại | Khi nào gửi | Nội dung |
|---|---|---|---|---|
| `aqm/<id>/telemetry` | 0 | Không | Mỗi 5 mẫu (5 giây) khi liên kết đang hoạt động; gửi ngay khi mức cảnh báo đổi | Mẫu tức thời |
| `aqm/<id>/backlog` | 1 | Không | Khi liên kết trở lại, cho tới khi bộ đệm trống | Bản gộp 1 phút đã lưu trong flash |
| `aqm/<id>/event` | 1 | Không | Khi mức cảnh báo đổi | Sự kiện cảnh báo |
| `aqm/<id>/status` | 1 | Có | Khi kết nối (`online`); broker tự gửi `offline` nếu phiên bị mất (last will) | Chuỗi `online` hoặc `offline` |

## Quy ước chung

- Thời gian: `ts` là giờ Unix (giây, UTC). Khi thiết bị chưa đồng bộ được giờ, bản tin không có `ts` mà có `up` (giây tính từ lúc khởi động).
- Đại lượng không đo được (cảm biến vắng mặt hoặc lỗi) có giá trị `null`.
- Bên nhận phải coi cặp (thiết bị, `ts`) là khóa duy nhất: sau khi mất điện, thiết bị có thể gửi lại tối đa 60 bản ghi `backlog` đã gửi trước đó.
- Một phút có thể vừa có bản tin `telemetry` vừa có bản ghi `backlog` (phút mà liên kết bị đứt). Bản `backlog` có `agg = 1`.

## `telemetry`

```json
{"ts":1794900000,"co2":612,"co2_f":608.4,"co2_p15":655,"co2_p30":702,"pm1":null,"pm25":null,"pm25_f":null,
 "pm10":null,"tvoc":182,"tvoc_f":176,"temp":27.35,"rh":61.2,"press":null,"occ":0,"level":"normal",
 "voc_level":"normal"}
```

| Trường | Đơn vị | Ý nghĩa |
|---|---|---|
| `co2` | ppm | CO2 đọc từ cảm biến |
| `co2_f` | ppm | CO2 sau lọc (giới hạn tốc độ thay đổi, rồi Kalman) |
| `co2_p15`, `co2_p30` | ppm | CO2 do thiết bị dự báo cho 15 và 30 phút tới; `null` khi chưa đủ lịch sử |
| `pm1`, `pm25`, `pm10` | µg/m³ | Nồng độ bụi |
| `pm25_f` | µg/m³ | PM2.5 sau lọc trung vị và thông thấp |
| `tvoc` | ppb | Tổng hợp chất hữu cơ bay hơi (TVOC) đọc từ cảm biến AGS10 |
| `tvoc_f` | ppb | TVOC sau lọc trung vị và thông thấp |
| `temp` | °C | Nhiệt độ |
| `rh` | % | Độ ẩm tương đối |
| `press` | hPa | Áp suất (bản phần cứng hiện tại không có cảm biến, luôn `null`) |
| `occ` | 0/1 | Có người trong phòng (bản phần cứng hiện tại không có cảm biến, luôn 0) |
| `level` | – | Mức cảnh báo CO2: `normal`, `notice`, `warning`, `critical` |
| `voc_level` | – | Mức cảnh báo TVOC, cùng bốn giá trị; ngưỡng tạm thời 500 / 1500 / 3000 ppb |

## `backlog`

```json
{"ts":1794900060,"agg":1,"n":60,"co2_f":640.2,"co2_min":612,"co2_max":671,
 "pm25":null,"pm25_min":null,"pm25_max":null,"tvoc_f":178,"temp":27.31,"rh":61.4,"press":null,"occ":0.0}
```

| Trường | Ý nghĩa |
|---|---|
| `ts` | Thời điểm kết thúc cửa sổ gộp |
| `up`, `boot` | Thay cho `ts` khi bản ghi được đo ở một lần khởi động trước mà chưa biết giờ thật: giây từ lúc khởi động và số thứ tự lần khởi động |
| `agg` | 1: bản ghi là giá trị gộp |
| `n` | Số mẫu trong cửa sổ (60) |
| `co2_f` | Trung bình trong cửa sổ của CO2 sau lọc (không bị các đợt vọt do hơi thở gần cảm biến làm lệch) |
| `co2_min`, `co2_max` | Nhỏ nhất và lớn nhất của CO2 đo trực tiếp trong cửa sổ; giữ lại để thấy được các đợt vọt |
| `pm25`, `temp`, `rh`, `press` | Trung bình trong cửa sổ |
| `pm25_min`, `pm25_max` | Nhỏ nhất và lớn nhất trong cửa sổ |
| `tvoc_f` | Trung bình trong cửa sổ của TVOC sau lọc |
| `occ` | Tỉ lệ số mẫu có người, từ 0 đến 1 |

## `event`

```json
{"ts":1794900123,"quantity":"co2","from":"normal","to":"notice","value":1003.2}
```

`quantity` là `co2` hoặc `voc`. `value` là giá trị sau lọc tại thời điểm đổi mức (ppm với `co2`, ppb với `voc`).
