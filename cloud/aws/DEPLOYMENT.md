# Triển khai lên AWS

Mục tiêu: thiết bị chỉ cần nguồn 5 V và WiFi; laptop tắt được.

**Đã triển khai thành công ngày 10/12/2026.** Tài liệu này đã được cập nhật lại sau khi chạy thực tế — các chỗ sai so với tài liệu gốc đều đã sửa.

## Kiến trúc

```
Thiết bị ──MQTT/TLS 8883──> AWS IoT Core ──MQTT/TLS──> [ máy ảo EC2: ingest ─> PostgreSQL ─> Grafana ]
 (chứng chỉ riêng)          (broker do AWS quản lý)                         └─> dự báo ─> Telegram
```

- **AWS IoT Core** thay cho Mosquitto: AWS lo việc xác thực thiết bị bằng chứng chỉ và mã hóa đường truyền.
- **Một máy ảo EC2** chạy phần còn lại bằng `docker-compose.aws.yml`, giống hệt bản trên laptop.

## Chi phí

Phải có thẻ thanh toán quốc tế để tạo tài khoản. AWS trừ **1 USD** khi đăng ký để xác minh thẻ — khoản này tự hoàn sau 3–7 ngày làm việc. Hai khoản chính khi chạy:

| Dịch vụ | Mức dùng của đồ án | Ghi chú |
|---|---|---|
| EC2, máy `t3.micro` | Chạy liên tục | Tài khoản mới thường có ưu đãi miễn phí hoặc tín dụng; hết ưu đãi thì khoảng 10 USD mỗi tháng |
| IoT Core | Khoảng 520.000 bản tin mỗi tháng (1 bản tin mỗi 5 giây) | Tính theo triệu bản tin, cỡ 1 USD mỗi triệu |

Kiểm tra ngày 10/12/2026: tài khoản mới được 100 USD tín dụng; `t3.micro` thuộc Free Tier. Gói Free kết thúc sau 6 tháng hoặc khi hết tín dụng — **tài khoản tự đóng khi đó**: phải xuất dữ liệu về trước.

**Đặt cảnh báo ngân sách ngay sau khi tạo tài khoản** (Billing → Budgets, ví dụ 5 USD).

## Bước 1. Tài khoản và vùng

1. Tạo tài khoản tại aws.amazon.com. Dùng tài khoản **Root user** (email + mật khẩu).
2. Chọn vùng **Asia Pacific (Singapore), ap-southeast-1** ở góc trên bên phải; mọi bước sau làm trong vùng này.
3. Tạo cảnh báo ngân sách: **Billing → Budgets → Create budget**.

> **Lưu ý thực tế:** Nếu đăng nhập báo "An AWS account with that sign-in information does not exist", kiểm tra lại email đăng ký — không phải sai mật khẩu mà là sai email.

## Bước 2. IoT Core: đăng ký thiết bị

1. Mở **AWS IoT Core → Manage → All devices → Things → Create things → Create single thing**.
2. Tên thing: `aqm-01` (phải trùng `kDeviceId` trong firmware).
3. Chọn **Auto-generate a new certificate**.
4. Tạo policy mới tên `aqm-device`, dán nội dung `iot_core/device_policy.json` sau khi thay `REGION` bằng `ap-southeast-1` và `ACCOUNT_ID` bằng số tài khoản 12 chữ số (thấy ở góc trên phải AWS). Gắn policy vào chứng chỉ.
5. **Tải về ngay** đúng 3 file sau (chỉ tải được một lần):
   - `...-certificate.pem.crt` — chứng chỉ
   - `...-private.pem.key` — **khóa riêng** (tên có chữ `private`)
   - `AmazonRootCA1.pem` — Root CA (chọn **Amazon Root CA 1**)

> **⚠ Bẫy quan trọng:** AWS hiện 5 file để tải. Chỉ tải 3 file trên. **Không tải** file `...-public.pem.key` — đây là khóa công khai, không dùng được thay cho khóa riêng. Hai file trông rất giống nhau, kiểm tra kỹ tên có chữ `private`.

## Bước 3. IoT Core: chứng chỉ cho dịch vụ nhận dữ liệu

1. **IoT Core → Security → Certificates → Add certificate → Create certificate**.
2. Tải về 3 file như bước 2 (chú ý chọn đúng `private`, không phải `public`).
3. Đổi tên 2 file:
   - `...-certificate.pem.crt` → `ingest-certificate.pem.crt`
   - `...-private.pem.key` → `ingest-private.pem.key`
   - `AmazonRootCA1.pem` giữ nguyên (dùng chung với bước 2, chỉ cần 1 bản)
4. Tạo policy `aqm-ingest`: **IoT Core → Security → Policies → Create policy**, tên `aqm-ingest`, chọn tab **JSON**, dán nội dung `iot_core/ingest_policy.json` sau khi thay `REGION` và `ACCOUNT_ID`.
5. Quay lại **Certificates**, click vào chứng chỉ vừa tạo → tab **Policies → Attach policies** → chọn `aqm-ingest` → **Attach**.
6. **Kích hoạt chứng chỉ:** trong trang chi tiết chứng chỉ, nhấn **Edit → Active**. Chứng chỉ ở trạng thái **Inactive** sẽ khiến ingest kết nối được nhưng không nhận được bản tin.

> **Kiểm tra chứng chỉ và khóa khớp nhau** (chạy trên Mac trước khi upload):
> ```bash
> openssl x509 -noout -modulus -in ingest-certificate.pem.crt | md5
> openssl rsa -noout -modulus -in ingest-private.pem.key | md5
> # Hai dòng kết quả phải giống hệt nhau
> ```

## Bước 4. Lấy địa chỉ broker

Vào thẳng link: `https://ap-southeast-1.console.aws.amazon.com/iot/home?region=ap-southeast-1#/settings`

Tìm mục **Device data endpoint**. Địa chỉ có dạng `xxxxxxxxxxxxxx-ats.iot.ap-southeast-1.amazonaws.com`.

> Nếu không thấy, địa chỉ endpoint cũng hiện khi làm theo hướng dẫn **Connect one device** trong IoT Core (phần `ping <endpoint>`).

## Bước 5. Máy ảo EC2

1. **EC2 → Launch instance**:
   - **Name:** `aqm-server`
   - **OS:** Ubuntu Server (phiên bản mới nhất LTS)
   - **Instance type:** `t3.micro`
   - **Storage:** 16 GB
2. **Key pair:** nhấn **Create new key pair** → tên `aqm-key` → tải file `.pem` về, giữ kỹ.
3. **Network settings → Edit**, thêm 2 inbound rule — chỉ cho **My IP**:
   - Port **22** (SSH)
   - Port **3000** (Grafana) — Type: Custom TCP
4. Nhấn **Launch instance**, chờ trạng thái chuyển sang **Running**.
5. Kết nối SSH:
```bash
chmod 400 ~/Downloads/aqm-key.pem
ssh -i ~/Downloads/aqm-key.pem ubuntu@<địa chỉ công khai>
```
6. Cài Docker trên máy ảo:
```bash
sudo apt update && sudo apt install -y docker.io docker-compose-v2
sudo usermod -aG docker ubuntu
exit   # đăng xuất rồi SSH lại để group có hiệu lực
```

## Bước 6. Đưa mã lên và chạy

**Clone thẳng từ GitHub trên máy ảo:**

```bash
git clone https://github.com/TinLev/DO_AN.git ~/DO_AN
mkdir -p ~/DO_AN/cloud/aws/certs
```

Chép 3 file chứng chỉ ingest từ máy tính lên máy ảo (chạy trên máy tính, không phải SSH):

```bash
scp -i ~/Downloads/aqm-key.pem \
  ~/Downloads/ingest-certificate.pem.crt \
  ~/Downloads/ingest-private.pem.key \
  ~/Downloads/AmazonRootCA1.pem \
  ubuntu@<địa chỉ>:~/DO_AN/cloud/aws/certs/
```

Trên máy ảo:

```bash
cd ~/DO_AN/cloud
cp .env.example .env

# Điền tự động (thay mật khẩu nếu muốn):
sed -i 's/POSTGRES_PASSWORD=/POSTGRES_PASSWORD=aqm123456/' .env
sed -i 's/GRAFANA_ADMIN_PASSWORD=/GRAFANA_ADMIN_PASSWORD=grafana123/' .env
sed -i 's/AWS_IOT_ENDPOINT=/AWS_IOT_ENDPOINT=<địa chỉ ở bước 4>/' .env

docker compose -f docker-compose.aws.yml up -d --build
```

Kiểm tra kết nối:

```bash
docker compose -f docker-compose.aws.yml logs --tail=10 ingest
```

Log phải có `TLS enabled` và `connected, subscribed to aqm/+/+`.

> **Lưu ý:** ingest không log từng bản tin mà chỉ log mỗi 500 bản tin. Để kiểm tra data có vào database không, dùng:
> ```bash
> docker compose -f docker-compose.aws.yml exec db psql -U aqm -d aqm -c "SELECT device, ts, co2, temp FROM telemetry ORDER BY ts DESC LIMIT 5;"
> ```

## Bước 7. Cấu hình thiết bị

1. Chép `firmware/include/secrets.example.h` thành `secrets.h`.
2. Điền WiFi 2,4 GHz.
3. Xóa phần **Option A** và bỏ comment phần **Option B**: điền địa chỉ endpoint ở bước 4, cổng 8883, và dán nội dung 3 file **của thiết bị** (bước 2 — không phải file ingest) vào 3 chuỗi tương ứng.
4. Nạp firmware. Log nối tiếp phải lần lượt hiện `# wifi connected` rồi `# link up`.

## Bước 8. Kiểm tra

| Kiểm tra | Cách làm | Kết quả đúng |
|---|---|---|
| Bản tin tới IoT Core | IoT Core → MQTT test client, subscribe `aqm/#` | Mỗi 5 giây một bản tin |
| Bản tin vào cơ sở dữ liệu | Query DB như hướng dẫn bước 6 | Hàng mới xuất hiện |
| Giao diện | Mở `http://<địa chỉ máy ảo>:3000`, đăng nhập `admin` | Đồ thị CO2 cập nhật |
| Gửi bù | Tắt WiFi 10 phút rồi bật lại | Các điểm trung bình 1 phút lấp đầy khoảng trống |
| Laptop tắt | Tắt laptop, xem giao diện bằng điện thoại | Số liệu vẫn về |

> **Test không cần thiết bị thật:** vào IoT Core → MQTT test client, subscribe `aqm/#`, publish bản tin đúng format (xem `docs/interfaces/mqtt_topics.md`) lên `aqm/aqm-01/telemetry`. Kiểm tra DB xem có row mới không.

## Bảo mật

- `secrets.h` và thư mục `aws/certs` chứa khóa riêng: không gửi qua chat, không đưa lên Git (đã có trong `.gitignore`).
- Mỗi thiết bị một chứng chỉ riêng; mất thiết bị thì thu hồi chứng chỉ đó trong IoT Core.
- Grafana đang chạy HTTP không mã hóa; chỉ mở cổng 3000 cho IP của bạn. Khi trình diễn ở nơi khác, cập nhật lại IP trong security group: **EC2 → Security Groups → Inbound rules → Edit**.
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
