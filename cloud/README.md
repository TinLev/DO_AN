# Phần đám mây

Năm dịch vụ chạy bằng Docker Compose. Cùng một file dùng cho laptop (thử nghiệm, phương án dự phòng khi trình diễn) và cho máy ảo trên AWS.

| Dịch vụ | Vai trò |
|---|---|
| `mosquitto` | Broker MQTT, nhận bản tin từ thiết bị |
| `db` | PostgreSQL, lưu số liệu, sự kiện, dự báo |
| `ingest` | Đăng ký các chủ đề `aqm/+/+`, kiểm tra và ghi từng bản tin vào cơ sở dữ liệu |
| `forecast` | Mỗi phút dự báo CO2 cho từng thiết bị, lưu dự báo, gửi cảnh báo sớm và cảnh báo vượt ngưỡng qua Telegram |
| `grafana` | Dashboard: số đo, đường dự báo, sự kiện |

Định dạng bản tin: `docs/interfaces/mqtt_topics.md`.

## Chạy

Cần Docker Desktop.

```powershell
cd D:\LVT_HTT\cloud
copy .env.example .env      # rồi mở .env, tự đặt hai mật khẩu
docker compose up -d --build
```

- Dashboard: http://localhost:3000 (tài khoản `admin`, mật khẩu là `GRAFANA_ADMIN_PASSWORD` trong `.env`).
- Thiết bị: trong `firmware/include/secrets.h`, đặt `kMqttHost` là địa chỉ IP của laptop trong mạng WiFi.
- Xem bản tin đang về: `docker compose exec mosquitto mosquitto_sub -t "aqm/#" -v`
- Xem log một dịch vụ: `docker compose logs -f ingest`

## Bảng dữ liệu

| Bảng | Nội dung | Khóa |
|---|---|---|
| `telemetry` | Mẫu trực tiếp (`agg = 0`) và bản gộp 1 phút gửi bù (`agg = 1`) | thiết bị, thời gian, `agg` |
| `untimed` | Bản ghi gửi bù không có giờ thật (chỉ có thời gian từ lúc khởi động) | thiết bị, lần khởi động, thời gian chạy |
| `events` | Lần đổi mức cảnh báo do thiết bị báo | thiết bị, thời gian, đại lượng |
| `device_status` | Thiết bị đang trực tuyến hay không | thiết bị |
| `forecasts` | Dự báo CO2 15 và 30 phút do dịch vụ tính | thiết bị, lúc dự báo, tầm, mô hình |

Bản tin gửi lại (thiết bị gửi bù lại sau khi mất điện) trùng khóa nên bị bỏ qua, không tạo số liệu lặp.

## Cảnh báo Telegram

1. Trong Telegram, nhắn `@BotFather`, tạo bot, lấy mã token.
2. Nhắn một tin bất kỳ cho bot vừa tạo, rồi mở `https://api.telegram.org/bot<token>/getUpdates` để lấy `chat.id`.
3. Điền `TELEGRAM_BOT_TOKEN` và `TELEGRAM_CHAT_ID` vào `.env`, chạy lại `docker compose up -d`.

Chưa điền thì dịch vụ vẫn chạy, cảnh báo chỉ ghi vào log. Mỗi loại cảnh báo gửi nhiều nhất một lần mỗi giờ.

## Dùng mô hình AR đã huấn luyện

Mặc định dịch vụ dự báo dùng mô hình xu hướng tuyến tính. Để dùng mô hình AR:

```powershell
cd D:\LVT_HTT\analysis\python
.\.venv\Scripts\python.exe -m aqm_forecast.export <bảng>_1min.csv --json ..\..\cloud\forecast_service\model\ar_model.json
cd ..\..\cloud
docker compose up -d --build forecast
```

## Kiểm thử

Không cần Docker hay broker; dùng SQLite tạm:

```powershell
$env:PYTHONPATH = 'D:\LVT_HTT\cloud\common'
cd D:\LVT_HTT\cloud\ingest_service;   python -m unittest discover -s tests
cd D:\LVT_HTT\cloud\forecast_service; python -m unittest discover -s tests
```

## Trạng thái

- Logic của hai dịch vụ (đọc bản tin, chống trùng, dự báo, cảnh báo) đã qua 21 kiểm thử đơn vị.
- Chưa chạy: toàn bộ ngăn xếp trong Docker, kết nối MQTT thật, PostgreSQL thật, dashboard Grafana, gửi Telegram thật.
- Chưa làm: triển khai lên AWS, kết nối TLS và xác thực thiết bị. Broker hiện cho phép kết nối ẩn danh, chỉ dùng trong mạng nội bộ.
