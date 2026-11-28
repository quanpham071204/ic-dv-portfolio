# T044-H1 — đăng ký cô lập Probe 2

Tag: `soc-T044-H1-2`, lượt thứ hai và cuối H1, cha T042-d stage42.
Entry cô lập được chấp nhận theo quyết định sau Probe 1 (P2.1–P2.5),
`isolated_entry_accepted=true`; CHƯA tích hợp EXPERIMENTS.md dùng chung.
Quyền chuẩn bị đã có; **chặn rà độc lập Probe 2 còn bật**, không kế thừa
C7-FINAL PASS của Probe 1. Không chạy trong phiên chuẩn bị này.

Thay đổi duy nhất: thay cổng wire sau DRT bằng ghi nhận canonical theo tên,
clock/không-clock và đối chiếu 101 của Probe 1; thêm cổng điện cuối P2.3.
Lý do: Probe 1 hoàn tất DRT nhưng 101 wire bảo vệ đổi dù cell/guide/terms
bất biến. Bác tuyên bố giữ nguyên dây; chưa chứng minh nguyên nhân DRT.
Giữ các cổng cứng P2.2, chuỗi mục 4.3, 269 target, 40/40, length0,
displacement225, seed42/64 iteration, ≤4 vòng antenna, điểm miễn B3.

Source riêng: `source-probe2/`; config `config-T044-H1-2.json` bằng từng byte
config Probe 1. Dự báo mới `probe2/prediction.md`; manifest mới
`probe2/manifest.json`. Không sửa prediction/source/manifest Probe 1.
Runner dự kiến (chỉ sau rà và chỉ thị chạy):
`bash SoC/reports/m6-l2/soc-T044-H1/source-probe2/run_t044_h1.sh`.
Collector riêng: `python3 -B SoC/reports/m6-l2/soc-T044-H1/source-probe2/collect_t044_h1.py`.

C2/D4: commit cục bộ toàn bộ bộ chuẩn bị, committer time trước started,
không push/ghi công AI; ghi HEAD/input hash trước/sau. Một container,
flock ~/.openlane.lock suốt vòng đời, image/PDK ghim, nguồn :ro,
--network=none --pull=never --memory=8g, 4 luồng, overlay0.
Output runtime/ ghi được; mount preflight rw kế thừa đã khai của runner.
C5: dừng nếu available<1 GiB VÀ swap_used>14 GiB. Không Magic/chạy chồng.
Không restart tag/fallback/Probe3/full/H2/H3. Toàn T044 chưa kiểm sổ chung;
H1 đã tiêu 1 Probe 1, phiên chuẩn bị tiêu 0 probe/0 full.
