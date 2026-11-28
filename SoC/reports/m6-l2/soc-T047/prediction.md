# T047 sàng lọc — dự đoán đăng ký trước (Codex B)

Các cột s1/s2 dưới đây là dự đoán, chưa chạy ứng viên lúc đăng ký.
Commit dự đoán và committer time: bổ sung trong mục hậu kiểm ở commit sau.
Luật đầu mút: Phụ lục A, sha256 recalibrate_b06.py = bf4fdcddb31c7c4d463016f484fe10f97c321ab8b35f05c947b6516b62ee2c4c.

Nền đo được B0.6', luật Phụ lục A: d23 ánh xạ/L xác định=250/250,
N600=250, vòng=230, p95=3015,741 µm, HPWL=1523135,4235 µm,
clockMST=49890,923 µm; d36 N600=250, vòng=230, p95=3016,700 µm.
Hai file nguồn: `recalibration-b06-d23.json`, `recalibration-b06-d36.json`;
mỗi JSON có source_sha256 và script_sha256. Nền phụ chưa đo ghi null / CHƯA KIỂM.

| Đại lượng | Nền d | Dự đoán s1 | Lý do s1 | Dự đoán s2 | Lý do s2 |
|---|---|---|---|---|---|
| Ánh xạ /250; L xác định /250 | 250; 250 | 250; 250 | Không đổi tổng hợp; đầu mút macro theo cạnh chạm | 250; 250 | Cùng netlist, chỉ vị trí/hướng |
| N600 / vòng / straddle_exit / straddle_center (d23) | 250 / 230 / 132 / 100 | 225 / 115 / 50 / 40 | Cặp bank đối mặt giảm đoạn macro–macro, còn đường từ dải giữa phải vòng | 230 / 100 / 40 / 30 | Kênh rộng giảm vòng, nhưng cột xa hơn và nguồn vẫn ở dải giữa |
| min / median / p95 / max / tổng L (µm, d23) | 865,1775 / 1557,889 / 3015,741 / 5584,7005 / 436983,539 | 300 / 1100 / 2200 / 4800 / 325000 | Đảo 8 macro rút đoạn chân–chân; không ép vị trí cell bằng hook | 350 / 1150 / 2100 / 4700 / 330000 | Hành lang rộng đổi lấy die và bước cột lớn hơn |
| Cạnh vòng macro–macro / cell–macro / cell–cell (d23) | 126 / 56 / 50 | 0 / 70 / 50 | Hai hàng đối mặt bỏ vòng cùng cột; nguồn cell có thể phải đi ra rãnh | 0 / 60 / 45 | Khe cột rộng hơn nhưng vẫn còn hàng chắn nguồn |
| Tổng HPWL chip / d23 | 1,000 | 1,020 | Phễu làm cell dồn vào rãnh; khó bảo đảm tổng dây giảm | 1,040 | Die rộng thêm 160 µm làm nhiều net dài hơn |
| MST clock / d23; clk→sink xa nhất (µm) | 1,000; 5967,56 | 1,010; 6000 | Cùng die nhưng phân bố FF đổi do obstruction | 1,030; 6150 | Die rộng làm cây clock phủ xa hơn |
| Max / median dout0→site (µm) | null / null, CHƯA KIỂM | 12 / 10 | Chân ra rãnh đối mặt và halo 10 µm | 12 / 10 | Cũng halo 10 µm, hành lang rộng |
| Cảnh báo PDN / vi phạm lưới nguồn | 35 / 0 | 35 / 0 | Die/lưới nguồn giữ như d; hướng macro đổi cần đo | 35 / 0 | Tham số PDN giữ; số macro không đổi |
| Cell trong obstruction stage23 / stage36; row chồng hộp (s1) | không áp dụng | 0 / 0; 0 | Placement blockage từ floorplan dự kiến cắt/loại site hiệu lực | không áp dụng | s2 không có obstruction |
| Overflow GRT bước 34 | null, CHƯA KIỂM | 0 | Sàng lọc trước DRT, kênh hẹp vẫn có rủi ro | 0 | Khe cột và kênh hàng rộng hơn |
| Stage36: 250 liên kết N600 / vòng / p95 (µm) | 250 / 230 / 3016,700 | 220 / 110 / 2150 | Repair có thể dịch cell một ít; không cứu cổng stage23 | 225 / 95 / 2050 | Repair tương tự d, đường vòng hình học vẫn còn |
| Stage36 toàn chip: net >600 / net vòng / buffer | null / null / 9304, CHƯA KIỂM hai số net | 600 / 350 / 9000 | Ước lượng trước chạy; chân–chân ngắn hơn có thể giảm buffer | 650 / 320 / 9200 | Khe rộng giảm vòng, die rộng tăng dây dài |
| Thời gian tới bước36 (phút) / RAM đỉnh (GiB) | tổng runtime process khoảng 8,1 / 2 | 10 / 3 | Obstruction làm placement khó hơn; chừa biên cho GRT | 10 / 3 | Die rộng hơn, cùng số cell và 4 jobs |
| Kết luận dự đoán | không áp dụng | FAIL | N600>50, vòng>25, p95>550; G7 có thể trượt | FAIL | Cùng rủi ro G2–G4 và G7 |

Nguồn phụ nền: `baseline-auxiliary.json` (hash log/metrics/process_stats),
`baseline-d23.json`, `baseline-d36.json`; PDN d16 có 35 cảnh báo PDN-0110.
Dự đoán chỉ là giả thuyết đăng ký; không phải bằng chứng đạt hoặc số đo.

## Hậu kiểm trình tự (chỉ bổ sung sau, không sửa dự đoán)

Chưa ghi thời điểm chạy ở commit đăng ký đầu tiên.

Ghi bổ sung lúc 2026-11-20T11:50:59.190492Z (hậu kiểm; không sửa bất kỳ ô dự đoán nào):
- Commit dự đoán: `4a70bb9721fb1f2780c1f84eb00e200537ba6e1b`; committer time UTC `2026-11-20T11:08:49Z`.
- started s1: `2026-11-20T11:11:12.733801+00:00`; started s2: `2026-11-20T11:28:50.920723+00:00`.
- Hai tag đã chạy mỗi tag một lần; script ghim đã có trong commit tổ tiên `8f91846`.
- Nền phụ đo bổ sung sau đăng ký: d36 toàn chip net>600=439, net vòng=417; dout0→site max/median=10,88/10,69 µm. Bảng dự đoán giữ nguyên null lịch sử.
