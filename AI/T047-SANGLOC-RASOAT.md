# T047 — rà soát độc lập Phần R

Ngày rà: 2026-11-20. Người rà: Codex A. HEAD được đọc: `7dae42e1c210cce4a1ac308d85c468b2f7b3b778`.
Phạm vi: [đề, mục 10](/home/quanpham071204/soc-teleport/AI/T047-DE.md:230), [báo cáo Phần B](/home/quanpham071204/soc-teleport/AI/T047-SANGLOC-BAOCAO.md:1), dữ liệu T043/T042-d và hồ sơ T047 tại đường dẫn tuyệt đối trong các liên kết dưới đây.

**Kết luận rà: PASS về tính đúng của báo cáo dừng tại B0. s1 và s2 vẫn là CANNOT-VERIFY.**
Không có kết quả ứng viên để chứng minh G1–G9 hay đạt (e). Không phát hiện sai số liệu làm thay đổi kết luận.

Tôi chỉ đọc dữ liệu, chạy Python riêng bằng heredoc với `PYTHONDONTWRITEBYTECODE=1`, không import/thực thi script của người làm, không chạy Docker/OpenLane/Magic, không commit/push. Chỉ ghi file rà này; không cập nhật NOTES vì giới hạn ghi của yêu cầu trực tiếp.
Mã Python đo và audit đã chạy được giữ trong hai phụ lục bên dưới; cả hai hoàn tất exit 0. Mã chỉ dùng thư viện chuẩn và chỉ đọc file.

## 1. Kết quả tính lại từ dữ liệu gốc

Python tự phân tích LEF, các mục COMPONENTS/PINS/NETS của DEF, chuẩn hóa escape tên, biến đổi N/FS/FN/S; dựng kết nối và duyệt buf/clkbuf/inv/clkinv/dly theo parity.
Sau đó dựng lưới Hanan từ terminal và góc 16 macro, Dijkstra cho trọng số, MST cho liên kết; HPWL tính bằng tâm bbox chân trên mọi net tín hiệu trừ clock gốc.
Clock d23 dùng đúng đồ thị L1 k=10 không hướng và Kruskal, chỉ trên sink. Không lấy kết quả số của script người làm làm đầu vào tính; JSON của họ chỉ dùng đối chiếu sau tính.

- Tập mục 5: hợp **324** net → bỏ clock/from_macro và ngoại lệ còn **269** → lọc chiều dài dây d42 >600 µm còn **250**. Min/median/max/tổng dây d42 = **814,76 / 1118,87 / 1378,62 / 278423,405 µm**. Có **750** lượt chân neo, gồm **421** lượt cell và **329** lượt macro. Khớp [đề:138](/home/quanpham071204/soc-teleport/AI/T047-DE.md:138).
- Tự kiểm hình học d42: **1926/1926** bbox khớp, tách **N 637/637, FS 537/537, FN 330/330, S 422/422**; **51/51** mục macro khớp cả bbox chân và thân. Sai khác ≤0,000001 µm. Khớp [báo cáo:17](/home/quanpham071204/soc-teleport/AI/T047-SANGLOC-BAOCAO.md:17).
- Bốn kiểm thử hình học độc lập: không vật cản **4**, phải vòng **6**, đi trên biên **4**, terminal trong vật cản **không có đường hợp lệ**; đều đúng.

| Đại lượng | d23 tính lại | d36 tính lại | Sai lệch với báo cáo/JSON |
|---|---:|---:|---|
| Ánh xạ đủ tồn tại/function/direction/parity | 250/250 | 250/250 | 0 liên kết |
| Liên kết có terminal trong macro | 196 | 196 | 0 |
| Lượt terminal trong macro / chân phân biệt | 329 / 327 | 329 / 327 | 0 |
| Liên kết có L xác định | 54 | 54 | 0 |
| N600 / vòng / p95 toàn bộ 250 | null / null / null | null / null / null | Khớp; không được thay bằng 0 |
| Straddle | 100 | 100 | 0 |
| Tổng HPWL chip (µm) | 1523135,4235 | 2144871,5825 | <0,000001 µm |
| Số buf/clkbuf | 32 | 9304 | 0 |
| Clock: sink / k / MST (µm) | 3001 / 10 / 49890,923 | Không áp dụng trước CTS | <0,000001 µm |
| Clock: clk→sink xa nhất (µm) | 5967,56 | Không áp dụng trước CTS | <0,000001 µm |

Đối chiếu: [báo cáo:43](/home/quanpham071204/soc-teleport/AI/T047-SANGLOC-BAOCAO.md:43), [d23:2](/home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-T047/baseline-d23.json:2), [d23:27](/home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-T047/baseline-d23.json:27), [d36:2](/home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-T047/baseline-d36.json:2), [d36:27](/home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-T047/baseline-d36.json:27).

Riêng tập con 54 liên kết có L, từng chiều dài/vòng đều khớp JSON ở cả hai stage, sai số <0,000001 µm:

| Đại lượng tập con, không đại diện cho 250 | d23 | d36 |
|---|---:|---:|
| N600 / vòng | 54 / 50 | 54 / 50 |
| Min / median (µm) | 893,7955 / 1431,03425 | 895,9425 / 1430,7725 |
| p95 / max / tổng (µm) | 2250,7305 / 2942,702 / 77830,6185 | 2262,48 / 2948,5075 / 77916,05 |

Nguồn đối chiếu: [d23:18](/home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-T047/baseline-d23.json:18), [d36:18](/home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-T047/baseline-d36.json:18).
Con số 50 vòng ở bảng này chỉ thuộc 54 liên kết đo được; không dùng nó để hiệu chuẩn ngưỡng ≥225/250.

## 2. Lỗi chặn được xác nhận độc lập

[Đề:146](/home/quanpham071204/soc-teleport/AI/T047-DE.md:146) yêu cầu tâm bbox chân; [đề:147](/home/quanpham071204/soc-teleport/AI/T047-DE.md:147) cấm xuyên phần trong macro, không có ngoại lệ cho macro chứa terminal.
Theo đúng hai điều đó, terminal nằm trong macro không thuộc miền đi được; L hữu hạn không tồn tại cho **196/250** liên kết.

Ví dụ `g_cpu_sram.u_cpu_ram.g_bank[2].u_macro/din0[11]`:
[DEF d23:107539](/home/quanpham071204/soc-teleport/SoC/openlane/soc/runs/soc-25mhz-T042-d/23-openroad-globalplacement/soc_top.def:107539) đặt macro tại (1679,92;119,68), hướng FS.
[LEF:93](/home/quanpham071204/m6-pdk/volare/sky130/versions/0fe599b2afb6708d281543108caf8310912f54af/sky130A/libs.ref/sky130_sram_macros/lef/sky130_sram_2kbyte_1rw1r_32x512_8.lef:93) có RECT [179,52;0;179,90;1,06].
Sau biến đổi, tâm là **(1859,63;535,69)**, trong thân **[1679,92;119,68;2363,02;536,22]**, cách biên gần nhất **0,53 µm**.
Khớp [báo cáo:32](/home/quanpham071204/soc-teleport/AI/T047-SANGLOC-BAOCAO.md:32) và [proxy-calibration:12](/home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-T047/proxy-calibration.json:12).

Vì vậy B0.5c chưa hoàn tất và B0.6 không thể xác nhận N600≥200/vòng≥225. Dừng trước B1/B2 là đúng [đề:115](/home/quanpham071204/soc-teleport/AI/T047-DE.md:115), [đề:188](/home/quanpham071204/soc-teleport/AI/T047-DE.md:188).
Không tự chiếu terminal ra biên, bỏ macro chứa chân hay lấy vô cực để tuyên bố FAIL vật lý.

## 3. Cấu hình và tính hợp lệ hồ sơ chạy

- JSON diff độc lập: s1 chỉ đổi **MACROS.instances + FP_OBSTRUCTIONS**; s2 chỉ đổi **MACROS.instances + DIE_AREA**. Mọi trường khác, kể cả model/view của MACROS, giữ nguyên. Cả hai đúng **16** tên/master và toàn bộ tọa độ/hướng ở mục 3. s1 đúng **10** hộp và die **3300×3100**; s2 không obstruction, die **3460×3100**. Cấu hình đã resolved khớp dữ liệu đầu vào. Nguồn: [s1:47](/home/quanpham071204/soc-teleport/SoC/openlane/soc/config-T047-s1.json:47), [s1:197](/home/quanpham071204/soc-teleport/SoC/openlane/soc/config-T047-s1.json:197), [s2:23](/home/quanpham071204/soc-teleport/SoC/openlane/soc/config-T047-s2.json:23).
- Hai log gzip giải nén bằng byte với log gốc hiện có. Hai thư mục nháp chỉ có bước **01-yosys-jsonheader**, exit **0**, mỗi log chỉ một cảnh báo `PL_MACRO_HALO` unused; khóa này không đổi so với d.
- Đọc mã công cụ đã lưu trong [dryrun-final-audit](/home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-T047/dryrun-final-audit.json:1): `floorplan.tcl:95` tạo dbBlockage trước initialize_floorplan; không có lệnh tạo metal obstruction trong đoạn FP_OBSTRUCTIONS. `cut_rows.tcl:17` chỉ truyền endcap/halo. Đây là xác nhận qua mã lưu, chưa chứng minh hiệu lực row/cell thực tế s1.
- Tính lại raw [docker-events.jsonl](/home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-T047/docker-events.jsonl:1): **30 event / 6 container start / 6 die exit 0**, từ **08:15:02–08:21:05 UTC**. **5** container thuộc harness đã lưu, **1** introspection phiên khác, đúng [báo cáo:83](/home/quanpham071204/soc-teleport/AI/T047-SANGLOC-BAOCAO.md:83), [báo cáo:107](/home/quanpham071204/soc-teleport/AI/T047-SANGLOC-BAOCAO.md:107). Không có khoảng chạy chồng nhau hoặc event oom trong hồ sơ đó.
- Cả **6** event start ghi đúng image `ghcr.io/efabless/openlane2:2.3.10@sha256:37c3bd4ea0534a276cb2deb88d601044857bad2807b9bc5b36efe9d02c62624e`; image inspect đã lưu cũng có digest này. Nhãn dry-T047-s1/s2 mỗi nhãn **1** start, lần lượt **08:16:10–12**, **08:16:13–16 UTC**.
- [dry-config-load.sh:10](/home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-T047/dry-config-load.sh:10) ghi đủ image, network none, pull never, memory 8g, user, PYTHONDONTWRITEBYTECODE, nhãn và mount ro/rw theo đề; script giữ flock. **Đây là mã lệnh lưu, không phải bản docker inspect HostConfig của lần chạy thực tế.**
- Hiện không có thư mục run **soc-T047-s1/s2**, không có started/invocation/exit/OOM/dmesg của lượt sàng lọc, không prediction.md/commit dự đoán; điều này phù hợp B1/B2 chưa vào. Không áp điều kiện “prediction commit trước started” cho lượt chưa chạy. Hai `sX/measure.json` đều có stage23/stage36/G1–G8 là null, s1 G9 null, s2 G9 NOT-APPLICABLE.
- Băm lại: **8/8** file nền preflight khớp; **41/41** file manifest khớp; mọi hash nguồn được kiểm trong selfcheck/baseline/proxy và baseline-auxiliary đều khớp. Diff commit Phần B không chứa sửa RTL/SPEC/SDC/flow_t040 hay file dưới runs.
- Đọc độc lập **23** process_stats trong d02–d36: RSS đỉnh báo **2 GiB**, ở bước 36, khớp [báo cáo:12](/home/quanpham071204/soc-teleport/AI/T047-SANGLOC-BAOCAO.md:12). GPL cuối [log:527](/home/quanpham071204/soc-teleport/SoC/openlane/soc/runs/soc-25mhz-T042-d/23-openroad-globalplacement/openroad-globalplacement.log:527) đúng **Iter 1610, HPWL 1497962219 DBU**. Overflow **0,101** cùng dòng là của placement, không phải GRT.

## 4. G5/G8: bằng chứng nền và phần chưa có

- **Nền G5:** d16 không ERROR; có **35** cảnh báo PDN-0110 tại [log:48](/home/quanpham071204/soc-teleport/SoC/openlane/soc/runs/soc-25mhz-T042-d/16-openroad-generatepdn/openroad-generatepdn.log:48). Ba metric `design__power_grid_violation__count{,__net:VGND,__net:VPWR}` đều **0** tại [d25 state_out:122](/home/quanpham071204/soc-teleport/SoC/openlane/soc/runs/soc-25mhz-T042-d/25-checker-powergridviolations/state_out.json:122).
  SPECIALNETS dùng wildcard `(* vssd1)`/[VGND:107838](/home/quanpham071204/soc-teleport/SoC/openlane/soc/runs/soc-25mhz-T042-d/16-openroad-generatepdn/soc_top.def:107838) và `(* vccd1)`/[VPWR:145311](/home/quanpham071204/soc-teleport/SoC/openlane/soc/runs/soc-25mhz-T042-d/16-openroad-generatepdn/soc_top.def:145311). Mở rộng wildcard trên instance và chân LEF cho **16/16** macro ở mỗi nguồn. Không hiểu nhầm thiếu tên instance tường minh là mất nguồn.
- **Nền G8, bổ sung của người rà:** d34 không ERROR, không có khóa overflow trong or_metrics_out như báo cáo nói; tuy nhiên [log d34:54](/home/quanpham071204/soc-teleport/SoC/openlane/soc/runs/soc-25mhz-T042-d/34-openroad-globalrouting/openroad-globalrouting.log:54) có bảng Final congestion, [dòng 64](/home/quanpham071204/soc-teleport/SoC/openlane/soc/runs/soc-25mhz-T042-d/34-openroad-globalrouting/openroad-globalrouting.log:64) ghi **Max H / Max V / Total Overflow = 0 / 0 / 0**. Như vậy người rà xác nhận được overflow nền từ log; [báo cáo:101](/home/quanpham071204/soc-teleport/AI/T047-SANGLOC-BAOCAO.md:101) chỉ ghi chưa kiểm nguồn khác, không phải số sai.
- **Ứng viên:** không có log/checker/DEF s1/s2; G5/G8 vẫn CHƯA KIỂM. Số nền không thay thế được cổng ứng viên.

## 5. Sai lệch, chưa kiểm và quyết định

**Sai lệch:** không tìm thấy sai lệch số đếm; các số thực khớp đến **0,000001 µm**, khác biệt cỡ 10⁻¹¹–10⁻¹² µm do thứ tự cộng/làm tròn. Các vị trí đối chiếu quan trọng đã ghi ở mục 1–2. Bổ sung duy nhất về bằng chứng là overflow nền có thể đọc bằng **0** từ log d34 như mục 4; không làm đổi kết luận.

**Chưa kiểm / giới hạn:**

- Không có ứng viên nên không tính được N600/vòng/p95/HPWL ứng viên, netlist tổng hợp mới, cổng nguồn/kết nối, obstruction row/cell, GRT, dout0→site, thống kê toàn chip d36, thời gian/RAM ứng viên. N600/vòng/p95 toàn bộ baseline vẫn không xác định do lỗi chặn đã chứng minh.
- Không có invocation.json/HostConfig thực tế cho các container khô để chứng thực toàn bộ cờ runtime. Ba lượt introspection của harness và một lượt phiên khác không có argv đầy đủ trong hồ sơ; hai lượt JsonHeader có script lệnh nhưng thiếu inspect runtime. Chưa kiểm dmesg/OOMKilled; “0 event oom và exit 0” chỉ mô tả event được lưu, không đồng nghĩa đã kiểm kernel/inspect.
- Không kiểm việc giữ flock liên tục bằng quan sát trực tiếp, không xác nhận lịch sử ngoài khoảng event đã lưu. Không chứng thực đầy đủ hoạt động của runner trùng phiên đã nêu tại [concurrency-summary:4](/home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-T047/concurrency-summary.json:4).
- Không chạy test RTL/chức năng, DRT, RCX, STA signoff, LVS/DRC/antenna/Magic; không xác nhận đạt (a)–(e). Không chứng nhận tính hợp lệ của một lượt flow chưa xảy ra.
- `baseline-d36.json:32` ghi clock MST **0** là giá trị đo trên net gốc sau CTS có đúng **1** sink `wire3/A`, tôi đã kiểm từ DEF. Đây không phải số 0 điền cho phần chưa đo, và đã được [báo cáo:53](/home/quanpham071204/soc-teleport/AI/T047-SANGLOC-BAOCAO.md:53) tách khỏi clock trước CTS.

Bảng G1–G9 của báo cáo dùng null/CHƯA KIỂM đúng chỗ; các số **0 lần sàng lọc / 0 flow đầy đủ / 0 Magic** phù hợp hồ sơ và không dùng làm số đo vật lý.
Kết luận **s1=CANNOT-VERIFY; s2=CANNOT-VERIFY**, dừng để sửa/đăng ký quy tắc terminal bằng đề riêng, không mở flow, khớp mục 6 và mục 9.
Tôi đồng ý báo cáo giữ nguyên ngân sách **2 flow đầy đủ + 1 Magic** cho bước sau và không dùng kết quả này thay T042-d.

## 6. Dấu vân tay dữ liệu

SHA-256 tính lại, đầy đủ; các hash còn lại nằm trong đầu ra mã phụ lục và manifest đã kiểm.

| File nguồn | SHA-256 |
|---|---|
| [Báo cáo Phần B](/home/quanpham071204/soc-teleport/AI/T047-SANGLOC-BAOCAO.md) | `24a1d91e1b204445befede34d97f97d56480c2ea8e1ec9688ec19b5a0f72e514` |
| [Đề](/home/quanpham071204/soc-teleport/AI/T047-DE.md) | `9dba57037bff8f63a87d0cb3a3b02d0c9f55fa463e6c18f7ef1ad06c2f49c640` |
| [DEF d23](/home/quanpham071204/soc-teleport/SoC/openlane/soc/runs/soc-25mhz-T042-d/23-openroad-globalplacement/soc_top.def) | `306e687ebe52ab839cce9f944bc9363a68f536f71e1a21a6e62647e09b1cc342` |
| [DEF d36](/home/quanpham071204/soc-teleport/SoC/openlane/soc/runs/soc-25mhz-T042-d/36-openroad-repairdesignpostgrt/soc_top.def) | `c1f902183395b04df96bc573bbd1ae65740ca6b7d428a369076f9e576f91e627` |
| [Neo](/home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-T043/baseline/target-anchors.json) | `bf2567e033522acee24856e78538ddf7983e5d1f712c580c9aad46604aef277e` |
| [Tập net](/home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-T043/baseline/target-nets.json) | `be8aa1da7d4862333cbbe1eca25b32438b46b104260a2a12949449c8bfcd5145` |
| [Vi phạm](/home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-T043/baseline/violations.csv) | `01598d7c41f15710b128b7103b5347a160a19bc35bf8bf17dc627b956ceeeea4` |
| [Hình học d42](/home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-T043/baseline/42-soc-repairantennaspostdrt-geometry.json) | `082ee300bea40ba07e81ddcb41d2632f2b1017f6e7f38b152f36d12293013035` |
| [Hình học macro](/home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-T043/baseline/macro-geometry.json) | `f7a6984137bce875543d92075ab83348c9c5b3d71877748fde24f1b196649eec` |
| [LEF chuẩn](/home/quanpham071204/m6-pdk/volare/sky130/versions/0fe599b2afb6708d281543108caf8310912f54af/sky130A/libs.ref/sky130_fd_sc_hd/lef/sky130_fd_sc_hd.lef) | `3a3ea4e9d0973402702764d897659e52fe3d413eb48c306cd811de40a75264fa` |
| [LEF bổ sung](/home/quanpham071204/m6-pdk/volare/sky130/versions/0fe599b2afb6708d281543108caf8310912f54af/sky130A/libs.ref/sky130_fd_sc_hd/lef/sky130_ef_sc_hd.lef) | `99e7fec7196b063ef5fdd485802bf4c819561bf71eb94598720eb2635e63c992` |
| [LEF SRAM](/home/quanpham071204/m6-pdk/volare/sky130/versions/0fe599b2afb6708d281543108caf8310912f54af/sky130A/libs.ref/sky130_sram_macros/lef/sky130_sram_2kbyte_1rw1r_32x512_8.lef) | `e35072ac14a991285619477f13c80fd3837e76ef7ed354ae6ab80d9232ce7a2e` |
| [Config s1](/home/quanpham071204/soc-teleport/SoC/openlane/soc/config-T047-s1.json) | `b0c81b60e04b15d1c7986e24a0bc7e2a15d5601588030bedc77fc4f45834abb4` |
| [Config s2](/home/quanpham071204/soc-teleport/SoC/openlane/soc/config-T047-s2.json) | `735718352e8cc0725c39f4ce45e7d34bc1895ec3ceb1c40dbad1ec849d680bae` |
| [Log GRT nền](/home/quanpham071204/soc-teleport/SoC/openlane/soc/runs/soc-25mhz-T042-d/34-openroad-globalrouting/openroad-globalrouting.log) | `4c4fc9f5235f42a5fc660273bf559bb56a4a73c43a1cac1b0dc3fef70a957f72` |
| [State checker nguồn nền](/home/quanpham071204/soc-teleport/SoC/openlane/soc/runs/soc-25mhz-T042-d/25-checker-powergridviolations/state_out.json) | `dbe5cb934c3b3a2b25ca0276d2af6dba1be378a50ce540b36c40f4258b1275d9` |
| [DEF nguồn nền](/home/quanpham071204/soc-teleport/SoC/openlane/soc/runs/soc-25mhz-T042-d/16-openroad-generatepdn/soc_top.def) | `3f5d69f76f7eeae802f3db44d9c92a37f6f301c15fac3c4903b122baddc97f2f` |

## Phụ lục A — Python đo độc lập, chỉ đọc

Chạy nội dung khối dưới bằng `PYTHONDONTWRITEBYTECODE=1 python3 -` qua stdin, không lưu script phụ vào workspace.
Lần đầu parser của người rà thiếu xử lý chân nguồn LEF không khai báo DIRECTION nên exit 1; đã bổ sung mặc định INOUT chỉ khi USE POWER/GROUND rồi chạy thành công.

```python
from pathlib import Path
import json, re, csv, hashlib, math, heapq, statistics
from collections import Counter, defaultdict, deque
ROOT=Path('/home/quanpham071204/soc-teleport')
BASE=ROOT/'SoC/reports/m6-l2/soc-T043/baseline'
OUT=ROOT/'SoC/reports/m6-l2/soc-T047'
RUN=ROOT/'SoC/openlane/soc/runs/soc-25mhz-T042-d'
def readj(p): return json.loads(p.read_text())
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def clean(s): return s.replace('\\','')
def section(txt,name):
    m=re.search(r'^'+name+r' (\d+) ;\n(.*?)^END '+name+r'\s*$',txt,re.M|re.S)
    assert m, name
    entries=re.findall(r'^\s*-\s+(.*?);',m[2],re.M|re.S)
    assert len(entries)==int(m[1]), (name,len(entries),m[1])
    return entries
resolved=readj(RUN/'resolved.json')
lefpaths=resolved['CELL_LEFS']+[p for v in resolved['MACROS'].values() for p in v['lef']]
lefpaths=[Path(p.replace('/pdk/','/home/quanpham071204/m6-pdk/')) for p in lefpaths]
lib={}
for path in lefpaths:
    text=path.read_text()
    for m in re.finditer(r'^MACRO\s+(\S+)\s*\n(.*?)^END\s+\1\s*$',text,re.M|re.S):
        body=m[2]; size=re.search(r'\bSIZE\s+([\d.]+)\s+BY\s+([\d.]+)',body)
        origin=re.search(r'\bORIGIN\s+([-\d.]+)\s+([-\d.]+)',body)
        assert not origin or tuple(map(float,origin.groups()))==(0.,0.)
        pins={}
        for p in re.finditer(r'^\s+PIN\s+(\S+)\s*\n(.*?)^\s+END\s+\1\s*$',body,re.M|re.S):
            direction_match=re.search(r'\bDIRECTION\s+(\S+)',p[2])
            direction=direction_match[1] if direction_match else 'INOUT'
            assert direction_match or re.search(r'\bUSE\s+(POWER|GROUND)',p[2]),(m[1],p[1])
            coords=[]
            for r in re.finditer(r'\bRECT\s+([-\d.eE+\s]+);',p[2]):
                a=list(map(float,r[1].split()));assert len(a)==4;coords += [(a[0],a[1]),(a[2],a[3])]
            for r in re.finditer(r'\bPOLYGON\s+([-\d.eE+\s]+);',p[2]):
                a=list(map(float,r[1].split()));coords += list(zip(a[0::2],a[1::2]))
            assert coords,(m[1],p[1])
            pins[p[1]]=(direction,(min(x for x,y in coords),min(y for x,y in coords),max(x for x,y in coords),max(y for x,y in coords)))
        lib[m[1]]=(tuple(map(float,size.groups())),pins)
def orient(x,y,o,w=0,h=0):
    return {'N':(x,y),'FS':(x,h-y),'FN':(w-x,y),'S':(w-x,h-y),
            'W':(h-y,x),'E':(y,w-x),'FW':(y,x),'FE':(h-y,w-x)}[o]
def transform(b,x,y,o,w=0,h=0):
    ps=[orient(a,c,o,w,h) for a in (b[0],b[2]) for c in (b[1],b[3])]
    return tuple(round(v,6) for v in (x+min(a for a,c in ps),y+min(c for a,c in ps),x+max(a for a,c in ps),y+max(c for a,c in ps)))
def center(b): return (round((b[0]+b[2])/2,6),round((b[1]+b[3])/2,6))
class Def:
    def __init__(self,path):
        self.path=path;t=path.read_text();u=int(re.search(r'UNITS DISTANCE MICRONS (\d+)',t)[1]);self.comp={};self.ports={};self.nets={};self.p2n={};self.cache={}
        for r in section(t,'COMPONENTS'):
            a=r.split();p=re.search(r'\+\s+(?:PLACED|FIXED|COVER)\s+\(\s*(-?\d+)\s+(-?\d+)\s*\)\s+(\S+)',r)
            assert p,(a[:2])
            self.comp[clean(a[0])]=(a[1],int(p[1])/u,int(p[2])/u,p[3])
        for r in section(t,'PINS'):
            name=clean(r.split()[0]);direction=re.search(r'\+ DIRECTION (\S+)',r)[1]
            p=re.search(r'\+\s+(?:PLACED|FIXED|COVER)\s+\(\s*(-?\d+)\s+(-?\d+)\s*\)\s+(\S+)',r)
            assert p
            boxes=[]
            for a in re.finditer(r'\+ LAYER \S+\s+\(\s*(-?\d+)\s+(-?\d+)\s*\)\s+\(\s*(-?\d+)\s+(-?\d+)\s*\)',r):
                boxes.append(transform(tuple(int(v)/u for v in a.groups()),int(p[1])/u,int(p[2])/u,p[3]))
            assert boxes
            self.ports[name]=(direction,(min(b[0] for b in boxes),min(b[1] for b in boxes),max(b[2] for b in boxes),max(b[3] for b in boxes)))
        for r in section(t,'NETS'):
            name=clean(r.split()[0]);head=r.split('+',1)[0]
            eps=[]
            for a,b in re.findall(r'\(\s*(\S+)\s+(\S+)\s*\)',head):
                pin=clean(b if a=='PIN' else a+'/'+b);eps.append(pin)
                assert pin not in self.p2n, pin
                self.p2n[pin]=name
            self.nets[name]=eps
        self.macros={}
        for n,(master,x,y,o) in self.comp.items():
            if master in resolved['MACROS']:
                w,h=lib[master][0];self.macros[n]=transform((0,0,w,h),x,y,o,w,h)
    def bbox(self,p):
        if p in self.cache:return self.cache[p]
        if p in self.ports:b=self.ports[p][1]
        else:
            n,pin=p.rsplit('/',1);master,x,y,o=self.comp[n];w,h=lib[master][0]
            b=transform(lib[master][1][pin][1],x,y,o,w,h)
        self.cache[p]=b;return b
    def sig(self,p):
        if p in self.ports:return {'function':'PORT','direction':self.ports[p][0]}
        n,pin=p.rsplit('/',1);master=self.comp[n][0]
        return {'function':re.sub(r'_\d+$','',master),'direction':lib[master][1][pin][0]}
    def reach(self,source):
        first=self.p2n[source];vis={(first,0)};q=deque(vis)
        while q:
            net,par=q.popleft()
            for p in self.nets[net]:
                if '/' not in p:continue
                inst,pin=p.rsplit('/',1);master=self.comp[inst][0]
                m=re.search(r'__(buf|clkbuf|inv|clkinv|dly[^_]*)_\d+$',master)
                if not m or lib[master][1][pin][0]!='INPUT':continue
                for op,(di,b) in lib[master][1].items():
                    if di=='OUTPUT' and inst+'/'+op in self.p2n:
                        st=(self.p2n[inst+'/'+op],par^(m[1] in ('inv','clkinv')))
                        if st not in vis:vis.add(st);q.append(st)
        return vis
    def mapped(self,a):
        pins=[a['source']]+a['sinks']
        if any(p not in self.p2n or self.sig(p)!=a['signatures'][p] for p in pins):return False
        reach=self.reach(a['source'])
        return all((self.p2n[p],a['parity'][p]) in reach for p in a['sinks'])
geo=readj(BASE/'42-soc-repairantennaspostdrt-geometry.json')
targets=readj(BASE/'target-nets.json');anchors=readj(BASE/'target-anchors.json')
union=set().union(*map(set,targets['checks'].values()))
rows=list(csv.DictReader((BASE/'violations.csv').open()))
data={r['net'] for r in rows if r['exempt']=='False' and r['net_group'] not in ('clock','from_macro')} & union
length=lambda n:sum(geo['nets'][n]['route']['wire_um_by_layer'].values())
chosen=sorted(n for n in data if length(n)>600)
print('TARGET',json.dumps({'union':len(union),'data':len(data),'selected':len(chosen),'wire':{'min':min(map(length,chosen)),'median':statistics.median(map(length,chosen)),'max':max(map(length,chosen)),'sum':sum(map(length,chosen))},'terminals':sum(1+len(anchors[n]['sinks']) for n in chosen),'macro_terminal_occurrences':sum('u_macro/' in p for n in chosen for p in [anchors[n]['source']]+anchors[n]['sinks'])}))
def inside(pt,b):return b[0]+1e-8<pt[0]<b[2]-1e-8 and b[1]+1e-8<pt[1]<b[3]-1e-8
def shortest_matrix(points,boxes):
    if any(inside(p,b) for p in points for b in boxes):return None
    xs=sorted({p[0] for p in points}|{b[i] for b in boxes for i in (0,2)})
    ys=sorted({p[1] for p in points}|{b[i] for b in boxes for i in (1,3)})
    nx,ny=len(xs),len(ys);adj=[[] for _ in range(nx*ny)]
    def clear(a,b):
        if a[1]==b[1]:
            return not any(r[1]<a[1]<r[3] and max(min(a[0],b[0]),r[0])<min(max(a[0],b[0]),r[2])-1e-8 for r in boxes)
        return not any(r[0]<a[0]<r[2] and max(min(a[1],b[1]),r[1])<min(max(a[1],b[1]),r[3])-1e-8 for r in boxes)
    for i,x in enumerate(xs):
        for j,y in enumerate(ys):
            for a,c in ((i+1,j),(i,j+1)):
                if a<nx and c<ny and clear((x,y),(xs[a],ys[c])):
                    u=i*ny+j;v=a*ny+c;w=abs(x-xs[a])+abs(y-ys[c]);adj[u].append((v,w));adj[v].append((u,w))
    ids=[xs.index(x)*ny+ys.index(y) for x,y in points];mat=[]
    for start in ids:
        dist={start:0.};q=[(0.,start)]
        while q:
            d,u=heapq.heappop(q)
            if d!=dist[u]:continue
            for v,w in adj[u]:
                nd=d+w
                if nd<dist.get(v,math.inf)-1e-9:dist[v]=nd;heapq.heappush(q,(nd,v))
        mat.append([dist.get(v,math.inf) for v in ids])
    return mat
def tree(points,boxes):
    ds=shortest_matrix(points,boxes)
    if ds is None:return None
    visited={0};total=0.;detour=False;edges=[]
    while len(visited)<len(points):
        d,i,j=min((ds[i][j],i,j) for i in visited for j in range(len(points)) if j not in visited)
        assert math.isfinite(d)
        man=sum(abs(a-b) for a,b in zip(points[i],points[j]))
        total+=d;detour|=d-man>1+1e-8;visited.add(j);edges.append((i,j,d,d-man>1+1e-8))
    return total,detour,edges
for k,(pts,rect,expect) in enumerate([([(0,0),(2,2)],[],4),([(-1,1),(3,1)],[(0,0,2,2)],6),([(0,0),(2,2)],[(0,0,2,2)],4),([(1,1),(3,1)],[(0,0,2,2)],None)]):
    val=tree(pts,rect);actual=None if val is None else val[0];assert actual==expect,(actual,expect)
print('MICRO_TESTS 4/4')
d42=Def(RUN/'42-soc-repairantennaspostdrt/soc_top.def')
check=defaultdict(lambda:[0,0,0.]);pin_occ=0
for net in geo['nets'].values():
    for p,info in net['pins'].items():
        b=d42.bbox(p);err=max(abs(a-b) for a,b in zip(b,info['bbox_um']));o=d42.comp[p.rsplit('/',1)[0]][3]
        check[o][0]+=1;check[o][1]+=err<=.01;check[o][2]=max(check[o][2],err);pin_occ+=1
macrogeo=readj(BASE/'macro-geometry.json');macroerrors=[]
for v in macrogeo['pins']:
    p=v['pin'];n=p.rsplit('/',1)[0]
    if max(abs(a-b) for a,b in zip(d42.bbox(p),v['pin_bbox_um']))>.01 or max(abs(a-b) for a,b in zip(d42.macros[n],v['macro_bbox_um']))>.01:macroerrors.append(p)
print('SELFCHECK',json.dumps({'orientations':check,'pin_occurrences':pin_occ,'macro_checked':len(macrogeo['pins']),'macro_errors':macroerrors}))
for stage in ['23-openroad-globalplacement','36-openroad-repairdesignpostgrt']:
    d=Def(RUN/stage/'soc_top.def');suffix='23' if stage.startswith('23-') else '36'
    mapped=[];invalid=[];defined=[];straddles=0;occ=[];comparison_errors=[]
    own=readj(OUT/('baseline-d'+suffix+'.json'));ownlinks={v['link']:v for v in own['links']}
    for n in chosen:
        a=anchors[n];pins=[a['source']]+a['sinks'];ps=[center(d.bbox(p)) for p in pins];mapped.append(d.mapped(a))
        bad=[p for p,pt in zip(pins,ps) if any(inside(pt,b) for b in d.macros.values())];occ+=bad
        inv=bool(bad);invalid.append(inv)
        straddle=any(all(b[0]<=p[0]<=b[2] for p in ps) and min(p[1] for p in ps)<b[1] and max(p[1] for p in ps)>b[3] for b in d.macros.values());straddles+=straddle
        if not inv:
            val=tree(ps,list(d.macros.values()));defined.append(val)
            ref=ownlinks[n]
            if abs(val[0]-ref['L_um'])>1e-6 or val[1]!=ref['detour']:comparison_errors.append(n)
    clocknet=d.p2n['clk'];hpwl=0.;netcount=0
    for n,eps in d.nets.items():
        if n==clocknet or n in ('VPWR','VGND'):continue
        assert not any(p.startswith(('VPWR/','VGND/')) for p in eps)
        if not eps:continue
        ps=[center(d.bbox(p)) for p in eps];hpwl+=max(p[0] for p in ps)-min(p[0] for p in ps)+max(p[1] for p in ps)-min(p[1] for p in ps);netcount+=1
    vals=sorted(v[0] for v in defined);witness='g_cpu_sram.u_cpu_ram.g_bank[2].u_macro/din0[11]'
    result={'stage':stage,'sha256_def':sha(d.path),'components':len(d.comp),'nets':len(d.nets),'macros':len(d.macros),'mapped':sum(mapped),'unmapped':[n for n,m in zip(chosen,mapped) if not m],'invalid_links':sum(invalid),'interior_occurrences':len(occ),'unique_interior':len(set(occ)),'straddle':straddles,'N600':None,'detour':None,'p95':None,'defined_subset':{'n':len(vals),'N600':sum(v>600 for v in vals),'detour':sum(v[1] for v in defined),'min':min(vals),'median':statistics.median(vals),'p95':vals[math.ceil(.95*len(vals))-1],'max':max(vals),'sum':sum(vals)},'subset_comparison_errors':comparison_errors,'hpwl_um':hpwl,'hpwl_net_count':netcount,'buffers':sum(bool(re.search(r'__(?:buf|clkbuf)_\d+$',v[0])) for v in d.comp.values()),'witness_center':center(d.bbox(witness)),'witness_macro':d.macros[witness.rsplit('/',1)[0]]}
    if suffix=='23':
        sinks=[p for p in d.nets[clocknet] if p!='clk' and d.sig(p)['direction']=='INPUT']
        ps=[center(d.bbox(p)) for p in sinks]
        k=10
        while True:
            edges=set()
            for i,p in enumerate(ps):
                closest=heapq.nsmallest(k,((abs(p[0]-q[0])+abs(p[1]-q[1]),j) for j,q in enumerate(ps) if j!=i))
                edges.update((dd,min(i,j),max(i,j)) for dd,j in closest)
            parent=list(range(len(ps)))
            def find(a):
                while a!=parent[a]:parent[a]=parent[parent[a]];a=parent[a]
                return a
            total=0;count=0
            for dd,i,j in sorted(edges):
                a,b=find(i),find(j)
                if a!=b:parent[a]=b;total+=dd;count+=1
            if count==len(ps)-1:break
            k*=2
        src=center(d.bbox('clk'))
        result['clock']={'sinks':len(sinks),'k':k,'mst_um':total,'clk_to_sink_max_um':max(sum(abs(a-b) for a,b in zip(src,p)) for p in ps)}
    print('RESULT',json.dumps(result),flush=True)
print('INPUT_SHA256',json.dumps({str(p):sha(p) for p in lefpaths+[BASE/'target-anchors.json',BASE/'target-nets.json',BASE/'violations.csv',BASE/'42-soc-repairantennaspostdrt-geometry.json',BASE/'macro-geometry.json',RUN/'resolved.json']}))
```

## Phụ lục B — Python kiểm hồ sơ, chỉ đọc

```python
from pathlib import Path
import json,re,gzip,hashlib,collections,datetime
ROOT=Path('/home/quanpham071204/soc-teleport')
R=ROOT/'SoC/reports/m6-l2/soc-T047'
CFG=ROOT/'SoC/openlane/soc'
RUN=CFG/'runs/soc-25mhz-T042-d'
def j(p):return json.loads(p.read_text())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
base=j(CFG/'config-T042-d.json')
for s in ('s1','s2'):
 d=j(CFG/('config-T047-'+s+'.json'));res=j(CFG/('runs/dry-T047-'+s+'/resolved.json'))
 diff=[k for k in sorted(base.keys()|d.keys()) if base.get(k)!=d.get(k)]
 problems=[]
 for m,v in base['MACROS'].items():
  assert {k:x for k,x in v.items() if k!='instances'}=={k:x for k,x in d['MACROS'][m].items() if k!='instances'}
 insts={n:p for m,v in d['MACROS'].items() for n,p in v['instances'].items()}
 for name,p in insts.items():
  k=int(re.search(r'g_bank\[(\d+)\]',name)[1]);tensor='g_tensor_sram' in name
  x=round(119.60+(780.16 if s=='s1' else 845.48)*(k%4),2)
  y=([2559.52,2001.92] if tensor else [119.68,677.28])[k//4] if s=='s1' else ([2562.24,1841.44] if tensor else [119.68,840.48])[k//4]
  o=('N' if k<4 else 'FS') if tensor else ('FS' if k<4 else 'N')
  if p!={'location':[x,y],'orientation':o}:problems.append([name,p,[x,y,o]])
  if res['MACROS'][next(iter(d['MACROS']))]['instances'][name]!=p:problems.append(['resolved',name])
 expected=[[0,0,3300,119.68],[0,2976.06,3300,3100]]+[[round(x-10,2),a,round(x+693.10,2),b] for a,b in [(1093.82,1332.80),(1762.56,2001.92)] for x in [119.60,899.76,1679.92,2460.08]]
 obs=d.get('FP_OBSTRUCTIONS');print('CONFIG',s,json.dumps({'diff':diff,'count':len(insts),'coordinate_errors':problems,'die':d['DIE_AREA'],'obstructions_count':len(obs) if obs else 0,'obstructions_match':obs==expected if s=='s1' else obs is None,'resolved_die_match':res['DIE_AREA']==d['DIE_AREA'],'resolved_obstructions_match':res['FP_OBSTRUCTIONS']==obs,'sha256':sha(CFG/('config-T047-'+s+'.json'))}))
 log=(R/('dry-T047-'+s+'.log')).read_bytes();z=gzip.decompress((R/('dry-T047-'+s+'.log.gz')).read_bytes())
 print('DRY',s,'gzip_exact',log==z,'exit',(R/('dry-T047-'+s+'.exit.txt')).read_text().strip(),'warnings',[ln for ln in log.decode().splitlines() if 'WARNING' in ln],'step_dirs',[p.name for p in (CFG/('runs/dry-T047-'+s)).iterdir() if p.is_dir()])
 print('CANDIDATE',s,'dir_exists',(CFG/('runs/soc-T047-'+s)).exists(),'invocation_exists',(R/s/'invocation.json').exists(),'started_exists',(R/s/'started.txt').exists(),'measure',j(R/s/'measure.json'))
pre=j(R/'preflight-host.json');bad=[]
for p,h in pre['hashes'].items():
 if sha(Path(p))!=h:bad.append(p)
print('BASELINE_HASHES',len(pre['hashes']),'mismatches',bad)
manifest=j(R/'evidence-manifest.json');bad=[]
for n,h in manifest['files'].items():
 if not (ROOT/n).exists() or sha(ROOT/n)!=h:bad.append(n)
print('MANIFEST',len(manifest['files']),'mismatches',bad)
sourcebad=[]
for filename in ['selfcheck.json','baseline-d23.json','baseline-d36.json','config-audit.json','proxy-calibration.json']:
 d=j(R/filename);sources=d.get('source_sha256',{})
 for p,h in sources.items():
  if not Path(p).exists() or sha(Path(p))!=h:sourcebad.append([filename,p])
 if 'script_sha256' in d and sha(CFG/'measure_t047.py')!=d['script_sha256']:sourcebad.append([filename,'measure_t047.py'])
print('SOURCE_HASH_MISMATCHES',sourcebad)
events=[json.loads(ln) for ln in (R/'docker-events.jsonl').read_text().splitlines() if ln.strip()]
print('EVENT_FIELDS',events[0].keys())
starts=[];dies=[];active=set();overlap=[];oom=[];other=[]
for e in events:
 action=e.get('Action',e.get('status'));ident=e.get('id',e.get('Actor',{}).get('ID'));attrs=e.get('Actor',{}).get('Attributes',{});lab=attrs.get('t047.screen')
 if action=='start':
  if active:overlap.append([ident,list(active)])
  active.add(ident);starts.append({'id':ident,'label':lab,'time':e.get('time'),'image':attrs.get('image')})
 elif action=='die':
  active.discard(ident);dies.append({'id':ident,'label':lab,'time':e.get('time'),'exit':attrs.get('exitCode')})
 elif action=='oom':oom.append(e)
print('EVENTS',json.dumps({'count':len(events),'starts':starts,'dies':dies,'overlap':overlap,'active_at_end':list(active),'oom_events':len(oom)}))
print('PREFLIGHT_IMAGE',[json.loads(c['stdout'])[0].get('RepoDigests') for c in pre['commands'] if c['argv'][0:3]==['docker','image','inspect']])
print('PREDICTION_EXISTS',(R/'prediction.md').exists())
for step in ['16-openroad-generatepdn','25-checker-powergridviolations','34-openroad-globalrouting']:
 p=RUN/step;logpaths=list(p.glob('*.log'));metric=j(p/'state_out.json')
 print('GATE',step,'power_metrics',{k:v for k,v in metric.get('metrics',{}).items() if 'power_grid_violation' in k},'logs',[str(x) for x in logpaths])
 for log in logpaths:
  lines=log.read_text().splitlines()
  print('LOG',str(log),'errors',[(i+1,l) for i,l in enumerate(lines) if re.search(r'\bERROR\b',l)],'warnings_PDN',[(i+1,l) for i,l in enumerate(lines) if re.search(r'\[WARNING PDN-',l)],'overflow',[(i+1,l) for i,l in enumerate(lines) if 'overflow' in l.lower() or 'Total ' in l or 'Final congestion' in l])
 if (p/'or_metrics_out.json').exists():print('OVERFLOW_KEYS',[k for k in j(p/'or_metrics_out.json') if 'overflow' in k.lower()])
peak=[]
for p in RUN.glob('*/*process_stats.json'):
 k=int(p.parent.name.split('-',1)[0])
 if 2<=k<=36:
  rss=j(p)['peak_resources']['memory_rss'];m=re.fullmatch(r'([\d.]+)([KMG]iB)',rss);assert m,rss
  peak.append((float(m[1])*{'KiB':2**-20,'MiB':2**-10,'GiB':1}[m[2]],str(p)))
print('PEAK_RSS',max(peak),'files',len(peak))
gpl=RUN/'23-openroad-globalplacement/openroad-globalplacement.log'
print('GPL_HPWL',[(i+1,l) for i,l in enumerate(gpl.read_text().splitlines()) if 'HPWL' in l][-1])
```

SANGLOC-REVIEW: PASS
