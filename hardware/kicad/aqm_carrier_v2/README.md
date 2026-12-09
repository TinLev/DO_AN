# aqm_carrier_v2 – bo mạch đế, bản vẽ KiCad 10 (V2 DRAFT)

Nguồn đúng cho nối dây: `docs/hardware/carrier_board.md`, mục 2. Bản vẽ này được đối chiếu tự động với bảng đó. Sơ đồ nguyên lý giống hệt V1; V2 chỉ đổi bố trí mạch in. V1 còn nguyên ở `../aqm_carrier_v1/`.

**V2 DRAFT – chưa đo linh kiện.** Mọi kích thước và thứ tự chân của mô-đun nằm trong `tools/params.py` với trạng thái "ĐOÁN"; bản vẽ dùng nguyên các giá trị đó. Phiếu đo: `phieu_do_linh_kien.md`. Không đặt làm bo khi phiếu chưa điền.

## V2 khác V1 ở đâu

| Vấn đề ở V1 | V2 |
|---|---|
| Màn hình cắm vào J6 nằm đè lên C2 và mạch hạ áp U1 | J6 vẫn ở mép dưới bên trái nhưng quay ngược (chân 1 ở bên phải) và dời sang trái, để màn hình chìa ra ngoài mép bo |
| J8 relay, J9 còi, J10 PIR, J11 UART nằm giữa bo | Dời ra mép trái thành một cột; U1 lùi vào trong 5 mm, C1 và C2 chuyển vào chỗ trống giữa U1 và ESP32 |
| Cáp USB phải chui qua khe giữa J6 và J4 | Màn hình không còn ở phía cổng USB; J4 dời sang phải 3,8 mm. ESP32 không dời xuống được vì đầu ăng-ten phải ở mép trên |

Bước mới trong `rebuild.ps1`: `tools/check_mechanical.py` dựng hình chiếu của màn hình (đĩa tròn) và của đầu cáp USB (hình chữ nhật) từ `params.py`, báo lỗi nếu chúng phủ lên linh kiện cao hoặc chạm nhau, và vẽ hai hình đó lên lớp Dwgs.User để hiện trong bản lắp ráp. Các kích thước của màn hình và đầu cáp đều là "ĐOÁN". Giả định quan trọng nhất là `LCD_SIDE_OF_HEADER`: màn hình nằm về phía nào của hàng chân. Nếu thực tế ngược lại, màn hình sẽ quay vào trong và đè lên U1; khi đó đổi giá trị này, script sẽ báo va chạm và phải quay J6 lại.

## Làm lại toàn bộ

Đóng KiCad, rồi:

    powershell -ExecutionPolicy Bypass -File rebuild.ps1

Script chạy lần lượt và dừng ở bước đầu tiên không đạt:

1. Sinh chân đế riêng từ `params.py`.
2. Cập nhật chân đế trên bo theo thư viện vừa sinh (`tools/update_footprints.py`, thay cho thao tác "Update Footprints from Library"), rồi kiểm lại. Nếu chân đế trên bo vẫn khác thư viện thì dừng, không xuất gì.
3. ERC (phải 0 vi phạm).
4. Đối chiếu danh sách nối dây của sơ đồ với bảng nối dây và `params.py`.
5. Đi dây lại toàn bộ (`tools/route_board.py`, vài phút), sau đó thêm via GND ở những vùng đồng phủ bị đường mạch cắt rời. Thêm `-SkipRoute` để giữ đường mạch đang có (không dùng được khi chân đế vừa đổi).
6. Ghi chữ in (`tools/silk_labels.py`, lấy thứ tự chân từ `params.py`).
7. DRC mọi mức, có đối chiếu sơ đồ – mạch in (phải 0 vi phạm, 0 đường chưa nối). Luật không bị đổi ở đâu trong script.
8. Đối chiếu danh sách nối dây của mạch in.
9. Xuất `output\`: Gerber + khoan (zip), PDF sơ đồ, PDF từng lớp, BOM, STEP, ảnh 3D, bản lắp ráp (`_assembly.pdf`) và bảng vị trí linh kiện (`_placement.csv`).
10. Xuất hình cho báo cáo vào `thesis\figures\` (hinh_2_3 … hinh_2_7).
11. Xuất ảnh độ phân giải cao để soát bằng mắt vào `output\review\`.
12. Sinh `phieu_do_linh_kien.md`.

Kết quả lần chạy gần nhất: `output\build_report.txt`.

## Khi đo ra khác giả định

| Sửa gì | Làm gì |
|---|---|
| Kích thước (hàng chân ESP32, điểm hàn mạch hạ áp) | Sửa `DIMENSIONS` trong `params.py`, đổi trạng thái thành `DA_DO`; chạy `rebuild.ps1`. Chân đế trên bo được cập nhật tự động. Nếu kích thước mới làm linh kiện chạm nhau, DRC sẽ báo và phải dời linh kiện trong KiCad |
| Thứ tự chân một mô-đun | Sửa `MODULES` trong `params.py` **và** sửa nhãn ở chân tương ứng trong sơ đồ; trong trình sửa mạch in dùng "Update PCB from Schematic"; chạy `rebuild.ps1`. Nếu chỉ sửa một trong hai nơi, bước 3 sẽ báo lệch |
| Dời linh kiện trên bo | Dời trong trình sửa mạch in, lưu, chạy `rebuild.ps1` |

## Những điểm bản vẽ đã chọn

- ESP32 có hai hàng chân phải (22,86 và 25,4 mm) nối với nhau, cắm được cả board chính hãng lẫn bản sao rộng.
- J1 là jack 3 chân, chân công tắc bỏ trống. Dòng "+12V" của bảng nối dây được vẽ thành `+12V_F` (F1 tới anốt D1) và `+12V` (từ catốt D1).
- Thêm vào sơ đồ mà không đổi đường mạch: 3 cờ `PWR_FLAG`, 4 lỗ vít H1–H4 (M3, tâm cách mép 3,6 mm).
- Bo 100 × 80 mm, hai lớp, phủ đồng GND hai mặt. Đường 12 V và 5 V rộng 1,0 mm; 3,3 V và GND 0,5 mm; tín hiệu 0,3 mm; khoảng hở 0,25 mm.

## Ghi chú kỹ thuật

- `route_board.py` là bộ đi dây lưới tự viết (không cần Java). Nó xóa đường cũ ở mức văn bản của file `.kicad_pcb` vì xóa qua thư viện pcbnew làm hỏng phiên Python.
- `silk_labels.py` cập nhật chữ in tại chỗ theo thứ tự trong danh sách `LABELS`; muốn bỏ một dòng chữ thì xóa trong trình sửa mạch in.
- Hình PNG của báo cáo được chụp từ SVG bằng Edge có sẵn trong Windows.
