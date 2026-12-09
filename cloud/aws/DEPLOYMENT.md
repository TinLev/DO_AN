# Triển khai lên AWS

Mục tiêu: thiết bị chỉ cần nguồn 5 V và WiFi; laptop tắt được.

Tài liệu này được viết theo tài liệu của AWS, **chưa chạy thử lần nào**. Tên nút và mục trong bảng điều khiển AWS có thể khác đôi chút. Lần triển khai đầu nên làm cùng Claude và ghi lại chỗ sai để sửa tài liệu.

## Kiến trúc

```
Thiết bị ──MQTT/TLS 8883──> AWS IoT Core ──MQTT/TLS──> [ máy ảo EC2: ingest ─> PostgreSQL ─> Grafana ]
 (chứng chỉ riêng)          (broker do AWS quản lý)                         └─> dự báo ─> Telegram
```

- **AWS IoT Core** thay cho Mosquitto: AWS lo việc xác thực thiết bị bằng chứng chỉ và mã hóa đường truyền.
- **Một máy ảo EC2** chạy phần còn lại bằng `docker-compose.aws.yml`, giống hệt bản trên laptop.

## Chi phí

Phải có thẻ thanh toán quốc tế để tạo tài khoản. Hai khoản chính:

| Dịch vụ | Mức dùng của đồ án | Ghi chú |
|---|---|---|
| EC2, máy `t3.micro` | Chạy liên tục | Tài khoản mới thường có ưu đãi miễn phí hoặc tín dụng; hết ưu đãi thì khoảng 10 USD mỗi tháng |
| IoT Core | Khoảng 520.000 bản tin mỗi tháng (1 bản tin mỗi 5 giây) | Tính theo triệu bản tin, cỡ 1 USD mỗi triệu |

Kiểm tra ngày 19/11/2026 theo tài liệu của AWS: tài khoản mới (gói Free) được 100 USD tín dụng khi đăng ký và tối đa 100 USD nữa qua các hoạt động làm quen; AWS IoT nằm trong danh sách dịch vụ dùng được ở gói Free; các loại máy ảo `t3.micro` và `t3.small` thuộc diện Free Tier với tài khoản tạo từ 15/7/2025. Gói Free kết thúc sau 6 tháng hoặc khi hết tín dụng, tùy cái nào đến trước, và **tài khoản tự đóng khi đó**: phải xuất dữ liệu về trước.

Các con số trên là ước lượng; xem bảng giá hiện hành của vùng đã chọn trước khi bắt đầu. **Đặt cảnh báo ngân sách ngay sau khi tạo tài khoản** (Billing → Budgets, ví dụ 5 USD) và xóa tài nguyên khi bảo vệ xong (mục cuối).

## Bước 1. Tài khoản và vùng

1. Tạo tài khoản tại aws.amazon.com. Bật xác thực hai lớp cho tài khoản gốc.
2. Chọn vùng **Asia Pacific (Singapore), ap-southeast-1** ở góc trên bên phải; mọi bước sau làm trong vùng này.
3. Tạo cảnh báo ngân sách.

## Bước 2. IoT Core: đăng ký thiết bị

1. Mở **AWS IoT Core → Manage → All devices → Things → Create things → Create single thing**.
2. Tên thing: `aqm-01` (phải trùng `kDeviceId` trong firmware).
3. Chọn **Auto-generate a new certificate**.
4. Tạo policy mới tên `aqm-device`, dán nội dung `iot_core/device_policy.json` sau khi thay `REGION` bằng `ap-southeast-1` và `ACCOUNT_ID` bằng số tài khoản 12 chữ số. Gắn policy vào chứng chỉ.
5. **Tải về ngay** ba file (chỉ tải được một lần): chứng chỉ thiết bị `...-certificate.pem.crt`, khóa riêng `...-private.pem.key`, và `AmazonRootCA1.pem`.

Policy này chỉ cho thiết bị kết nối đúng tên của nó và chỉ gửi vào các chủ đề `aqm/aqm-01/...`.

## Bước 3. IoT Core: chứng chỉ cho dịch vụ nhận dữ liệu

1. **Security → Certificates → Add certificate → Create certificate**, tải ba file như trên.
2. Tạo policy `aqm-ingest` từ `iot_core/ingest_policy.json` (thay `REGION`, `ACCOUNT_ID`), gắn vào chứng chỉ này, và kích hoạt chứng chỉ.
3. Đổi tên hai file thành `ingest-certificate.pem.crt` và `ingest-private.pem.key`.

## Bước 4. Lấy địa chỉ broker

**AWS IoT Core → Settings → Device data endpoint**. Địa chỉ có dạng `xxxxxxxxxxxxxx-ats.iot.ap-southeast-1.amazonaws.com`.

## Bước 5. Máy ảo EC2

1. **EC2 → Launch instance**: Ubuntu Server 24.04 LTS, loại `t3.micro`, ổ đĩa 16 GB.
2. Tạo cặp khóa SSH mới và tải file `.pem` về.
3. Security group, chỉ mở hai cổng và chỉ cho **địa chỉ IP của bạn** (chọn "My IP"):
   - 22 (SSH),
   - 3000 (Grafana).
   Không mở cổng nào khác. Cơ sở dữ liệu không được mở ra Internet.
4. Kết nối: `ssh -i <file .pem> ubuntu@<địa chỉ công khai của máy ảo>`.
5. Cài Docker:

```bash
sudo apt update && sudo apt install -y docker.io docker-compose-v2
sudo usermod -aG docker ubuntu     # rồi đăng xuất và đăng nhập lại
```

## Bước 6. Đưa mã lên và chạy

Từ laptop (PowerShell), chép thư mục `cloud` lên máy ảo:

```powershell
scp -i <file .pem> -r D:\LVT_HTT\cloud ubuntu@<địa chỉ>:~/cloud
```

Trên máy ảo:

```bash
cd ~/cloud
mkdir -p aws/certs        # chép vào đây: AmazonRootCA1.pem, ingest-certificate.pem.crt, ingest-private.pem.key
cp .env.example .env
nano .env                 # đặt POSTGRES_PASSWORD, GRAFANA_ADMIN_PASSWORD, thêm dòng AWS_IOT_ENDPOINT=<địa chỉ ở bước 4>
docker compose -f docker-compose.aws.yml up -d --build
docker compose -f docker-compose.aws.yml logs -f ingest
```

Log của `ingest` phải có `TLS enabled` và `connected, subscribed to aqm/+/+`.

## Bước 7. Cấu hình thiết bị

1. Chép `firmware/include/secrets.example.h` thành `secrets.h`.
2. Điền WiFi 2,4 GHz, rồi thay phần "Option A" bằng phần "Option B": địa chỉ ở bước 4, cổng 8883, và dán nội dung ba file của **thiết bị** (bước 2) vào ba chuỗi tương ứng.
3. Nạp firmware. Log nối tiếp phải lần lượt hiện `# wifi connected` rồi `# link up`.

## Bước 8. Kiểm tra

| Kiểm tra | Cách làm | Kết quả đúng |
|---|---|---|
| Bản tin tới IoT Core | IoT Core → MQTT test client, subscribe `aqm/#` | Mỗi 5 giây một bản tin |
| Bản tin vào cơ sở dữ liệu | `docker compose -f docker-compose.aws.yml logs ingest` | Số `stored` tăng dần |
| Giao diện | Mở `http://<địa chỉ máy ảo>:3000`, đăng nhập `admin` | Đồ thị CO2 cập nhật |
| Gửi bù | Tắt WiFi 10 phút rồi bật lại | Các điểm trung bình 1 phút lấp đầy khoảng trống |
| Laptop tắt | Tắt laptop, xem giao diện bằng điện thoại | Số liệu vẫn về |

## Bảo mật

- `secrets.h` và thư mục `aws/certs` chứa khóa riêng: không gửi qua chat, không đưa lên Git (đã có trong `.gitignore`).
- Mỗi thiết bị một chứng chỉ riêng; mất thiết bị thì thu hồi chứng chỉ đó trong IoT Core.
- Grafana đang chạy HTTP không mã hóa; chỉ mở cổng 3000 cho IP của bạn. Khi trình diễn ở nơi khác, cập nhật lại IP trong security group.
- Không dùng tài khoản gốc cho việc hằng ngày và không tạo khóa truy cập cho tài khoản gốc.

## Dọn dẹp sau khi bảo vệ

Xóa theo thứ tự để không còn bị tính tiền: dừng và xóa máy ảo EC2 (kèm ổ đĩa), xóa thing, chứng chỉ và policy trong IoT Core, rồi kiểm tra **Billing → Bills** sau vài ngày. Trước khi xóa, xuất dữ liệu về laptop:

```bash
docker compose -f docker-compose.aws.yml exec db pg_dump -U aqm aqm > aqm_backup.sql
```

## Các file trong thư mục này

| File | Dùng cho |
|---|---|
| `iot_core/device_policy.json` | Quyền của thiết bị (bước 2) |
| `iot_core/ingest_policy.json` | Quyền của dịch vụ nhận dữ liệu (bước 3) |
| `iot_core/topic_rule.sql`, `lambda/`, `dynamodb/` | Không dùng trong kiến trúc này; là chỗ dành cho phương án IoT Rule → Lambda → DynamoDB nếu sau này cần |
