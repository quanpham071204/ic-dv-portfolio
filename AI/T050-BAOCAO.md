# T050 — Báo cáo B6: dừng tại B0.5, chưa chạy mẫu

Ngày 2026-11-20; người làm: codexA. Chỉ tổng hợp dữ liệu đã có, theo `AI/T050-DE.md` mục 6–10 và chỉ thị B6 của Quân.
**KẾT QUẢ: CANNOT-VERIFY. Chốt T042-d; 10(e) chưa đạt: 351 slew / 284 cap ở max_ss, ngoài đúng 208 tên ngoại lệ slew.**
Runner dừng lúc 2026-11-20T16:29:56Z: **gate A=FAIL, QS=SKIPPED, QU=SKIPPED, QC=SKIPPED**.
Nguồn runner: `/home/quanpham071204/t050-sangloc.log`; B0 đã lưu trong commit `2417acd`.
Gate A=FAIL là cổng hồ sơ không đủ điều kiện mở mẫu; chưa có số vật lý ứng viên để kết luận FAIL vật lý của PA1.

## 1. Nguồn và phạm vi

- `R` = `/home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-T050`.
- `D` = `/home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-T042/attempt-d`.
- `P` = `/home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-T044-H1/runtime/runs/soc-T044-H1-2` (chỉ đọc đối chứng lịch sử).
- Đề/ngưỡng: `/home/quanpham071204/soc-teleport/AI/T050-DE.md`, mục 5–8; mọi đường dẫn viết tắt bên dưới nối vào ba gốc tuyệt đối trên.
- B6 chỉ sửa báo cáo này, mục T050 trong EXPERIMENTS, nối NOTES và ghi COMMIT-LIST; không chạy collector/EDA/Docker/tag/B5, không thêm mẫu.

## 2. B0 từng mục và nguyên nhân dừng

| Mục | Kết quả đã lưu và đối chiếu | Nguồn |
|---|---|---|
| B0.1 | PASS: 4/4 hash ODB42/DEF42/SPEF52/CSV khớp; snapshot Docker trống, lock rảnh, image đúng digest; RAM khả dụng 23 GiB; bốn tag chưa tồn tại | `R/preflight-b0.json`: `hashes`, `tags`, `image_id`, `docker_ps`, `lock_free`, `free_g` |
| B0.2 | PASS: max_ss 351 S/108 net, 284 C/284 net; hợp 324 net, giao 68 net, 620 chân; QS=0/1, QU=13/1, QC=1/1 S/C | `R/b0-gate.json`: `checks.B0.2`; `D/violations.csv` |
| B0.3 | PASS phép replay trên 27 checks: d→d 2664 bộ/0 mới; d→P2 2563 bộ, 357 mới/99 chân; 90 report clock cho 15/45 cặp UNKNOWN, giữ hai tập tên | `R/b0-gate.json`: `replay`, `checks.B0.3` |
| B0.4 | PASS: phát hiện đủ 46 cặp driver–load khóa đồng thời của T045; ba net mẫu có 0 xung đột trong phép kiểm offline | `R/b0-gate.json`: `checks.B0.4` |
| B0.5 | Hình học PASS: 1725 lượt cell, 176 macro, 3 macro clk0, 5 IO; 0 đầu mút không xác định. Clock/hold bank 5 CANNOT-VERIFY; ba số chuyên biệt đều null | `R/endpoint-b0.json`; `R/clock-hold-coverage-b0.json`; `R/b0-gate.json`: `checks.B0.5` |
| B0.6 | PASS manifest 324/324 net, 620 chân; nhóm dài/ngắn/output macro/clock = 250/19/51/4; có driver, tải, diode, hậu duệ | `R/manifest-324.json`; `R/b0-gate.json`: `checks.B0.6` |
| B0.7 | CANNOT-VERIFY, `hashes_ok=true`, `dryrun=null`; B0.5 chưa đủ, không được mở B1 | `R/b0-gate.json`: `status`, `dryrun`, `reasons` |

**Điểm chặn bằng số:** 18/18 report `clock.rpt` nền d và bản cache d không in chân `g_cpu_sram.u_cpu_ram.g_bank[5].u_macro/clk0`.
18 report `min.rpt` có 0 dòng Startpoint/Endpoint bank 5; đây là báo cáo cực trị chung, không chứng minh đã phủ mọi đường qua bank 5.
Latency bank 5 = **null — CHƯA KIỂM**; skew bank 5 = **null — CHƯA KIỂM**; hold slack chuyên biệt bank 5 = **null — CHƯA KIỂM**.
Danh sách đường dẫn/hash từng report nằm trong `R/endpoint-b0.json.clock_baseline.sources` và `R/clock-hold-coverage-b0.json.sources`.
Không lấy hold toàn chip nền +0,030384 ns thay cho hold chuyên biệt bank 5. Không chạy STA bổ sung để lấp số.

Lý do dừng thứ hai (mục 7): telemetry chính chủ lúc 2026-11-20T16:26:57.340Z ghi hạn mức tuần còn **2,0%**; dừng tại ranh giới B0.
Nguồn `R/preflight-b0.json.quota`; lệnh `/status` tương tác = null — CHƯA KIỂM. B6 không đo lại hạn mức.

Lỗi offline đã gặp: DFS hậu duệ báo `ValueError: Buffer output coverage: clkload248` vì output buffer tải CTS bỏ trống.
B0 đã xử lý chân A này như lá, không duyệt tiếp output chưa nối; lưu lỗi và kiểm offline lại, theo ngoại lệ sửa harness B0.
Nguồn `R/offline-harness-errors.json`; không có container gãy, không chạy lại tag, không mở tag cứu. B6 không sửa harness.

## 3. B1/B2 và căn cứ binding

`R/dryrun-t050.json` ghi thực: `status="CANNOT-VERIFY"`, `attempted=false`, `exit=null`, `measurement_status="CHƯA KIỂM"`.
`dir()` Tech/dbDatabase/dbBlock/dbInst/dbITerm/dbWireDecoder và mã binding trích từ image = **null — CHƯA KIỂM**; B1 chưa chạy.
Tìm master, giải mã dây extension, Tcl catch/chuỗi trả lỗi, nạp lại context và propagated clock đều **CHƯA KIỂM**.
`R/verification-b0.json` chỉ ghi kiểm cú pháp collector/supervisor/launcher, Bash và schema PASS; `wrapper_runtime=null — CHƯA KIỂM`.
B2 chưa vào: không có `R/prediction.md` hoặc `R/gates.json`, không có commit đăng ký dự đoán trước started.
Log gate A còn báo `gates.json unreadable: FileNotFoundError`; đây là hệ quả B0 dừng, không tạo hồ sơ giả để vượt cổng.

## 4. QS/QU/QC cạnh dự đoán trong đề

Đây là các dự đoán/ngưỡng **của đề mục 5**, chưa phải prediction do B2 đăng ký. Mọi số ứng viên chưa đo giữ null; không chấm ĐÚNG/SAI từ nền.

| Mẫu/đại lượng | Dự đoán trong đề; ngưỡng giữ nguyên | Số đo ứng viên | Chấm |
|---|---|---|---|
| QS: dây stub sau DRT | 15–30 µm; ≤25 µm | null | CHƯA KIỂM |
| QS: cap dout0[7] SS | ≈0,008679 pF; ≤0,010 pF, limit 0,02756 pF không đổi | null | CHƯA KIỂM |
| QS: cap/slew sau buf_1 | Dự đoán null — CHƯA KIỂM; cap ≤0,8×0,081492 pF, slew ≤0,60 ns | null / null | CHƯA KIỂM |
| QS: đổi S/C max_ss | −0 S/−1 C; không bộ vi phạm mới ở 9 góc | null / null; mới=null | CHƯA KIỂM |
| QU: Ctotal từng đoạn | ≈0,10370/0,10975 pF; ≤0,12 pF và ≤0,8×limit driver | null / null | CHƯA KIỂM |
| QU: slew SS mọi tải, gồm 11 diode | Output buf_8 ≈0,314–0,318 ns chưa gồm dây; tải sau dây ≤0,60 ns | null | CHƯA KIỂM |
| QU: đổi S/C max_ss | −13 S/−1 C; không bộ vi phạm mới ở 9 góc | null / null; mới=null | CHƯA KIỂM |
| QC: Ctotal từng đoạn | Dự đoán null — CHƯA KIỂM; ≤0,12 pF và ≤0,8×limit driver | null | CHƯA KIỂM |
| QC: slew SS tại bank 5/mọi tải | Dự đoán null — CHƯA KIỂM; ≤0,60 ns | null | CHƯA KIỂM |
| QC: hold/latency/skew bank 5 | Hold không âm; cổng hold ≥0,020 ns, 0 cặp clock UNKNOWN | null / null / null; UNKNOWN=null | CHƯA KIỂM |
| QC: đổi S/C max_ss | −1 S/−1 C; không bộ vi phạm mới ở 9 góc | null / null; mới=null | CHƯA KIỂM |
| Cả ba: S/C max_ss chip | 337/281 nếu chỉ ba mẫu sạch, không lỗi mới; chỉ là phép trừ | null / null | CHƯA KIỂM |
| Cả ba: cell/site/legal, net kề đổi dây | Dự đoán null — CHƯA KIỂM; phải legal và hậu kiểm toàn chip | null | CHƯA KIỂM |
| Cả ba: setup/hold toàn chip | Nền +4,992064/+0,030384 ns; cổng ≥4,0/≥0,020 ns mọi góc | null / null | CHƯA KIỂM |
| Cả ba: antenna/DRC/disconnected | Cổng 0/0/0 | null / null / null | CHƯA KIỂM |
| Cả ba: thời gian/RAM đỉnh | Mỗi tag ≤40 phút; RAM đỉnh phải ghi sau chạy | null / null | CHƯA KIỂM |

Nền QC đã có: dây 892,14 µm (`R/manifest-324.json`, net6044); slew SS 0,860001 ns >0,75 ns, cap SS 0,207823 pF >0,2 pF (`D/violations.csv`).
Đây là lỗi của nền d, chưa phải số đo sau ECO QC. Nền setup/hold toàn chip đọc từ `D/metrics.json`, các khóa `timing__{setup,hold}__ws__corner:*`.

## 5. Cổng H1–H9 và cổng runner

| Cổng | Số/căn cứ và ngưỡng | Kết luận |
|---|---|---|
| A | B0.5 thiếu 3 số bank 5; dryrun=null; gates.json chưa có; quota 2,0%; log runner 16:29:56Z | **FAIL mở chuỗi**; QS/QU/QC SKIPPED |
| H1 | B1 chưa chạy (`R/dryrun-t050.json.attempted=false`); binding/API/Tcl/guide/annotation/timeout ứng viên=null | CHƯA KIỂM; không PASS, chưa có lỗi binding thực đo |
| H2 | Bộ mới QS/QU/QC 9 góc=null, cần 0; replay lịch sử d→d=0, d→P2=357/99 chỉ kiểm cổng (`R/b0-gate.json.replay`) | CHƯA KIỂM ứng viên |
| H3 | Setup/hold QS/QU/QC=null/null, cần ≥4,0/≥0,020 ns mọi góc; bank 5=null (`R/clock-hold-coverage-b0.json`) | CHƯA KIỂM |
| H4 | Antenna/DRC/disconnected QS/QU/QC=null/null/null, cần 0/0/0; không có measure.json do mẫu bị bỏ qua (log runner) | CHƯA KIỂM |
| H5 | check_placement/limit hai phía=null, chưa có cell ECO/measure.json; chưa chạy mẫu (log runner) | CHƯA KIỂM |
| H6 | Dây/cap/slew/QC clock coverage ứng viên=null; so ngưỡng mục 5 ở bảng trên; replay 15/45 UNKNOWN là dữ liệu lịch sử (`R/b0-gate.json.replay`) | CHƯA KIỂM |
| H7 | B5 không mở, giảm S/C=null/null, UNKNOWN=null; cần giảm ≥150/≥150, 0 mới, 0 UNKNOWN; không có model-324.json | CHƯA KIỂM |
| H8 | Phần B0 PASS: hash 4/4, nền 351/284, replay 2664/2563 và 357/99 đúng (`R/preflight-b0.json`, `R/b0-gate.json`); tái hiện mô hình B5=null | PASS riêng B0; B5 CHƯA KIỂM |
| H9 | Phần dư B5=null/null; cần ≤60 S/≤60 C, tương đương giảm ≥291/≥224; không có model-324.json | CHƯA KIỂM |

Không cổng H nào có số ứng viên đo được trượt ngưỡng vật lý. **B0.5 là điểm không đủ kiểm chứng chặn A**, nên kết luận chung CANNOT-VERIFY theo mục 6–8.
Không dùng 357 lỗi mới của T044 P2 hoặc lỗi nền net6044 để chấm FAIL một mẫu T050 chưa chạy.

## 6. B5 và phần dư

Không làm B5 vì QS/QU/QC đều SKIPPED; không viết mô hình hoặc thêm mẫu. Số dưới đây chỉ phân biệt nền đã có với dự báo chưa có.

| Nhóm | Net nền | S/C nền từ manifest | S/C phần dư B5 | Trạng thái dự báo |
|---|---:|---:|---|---|
| Dữ liệu dài | 250 | 296/229 | null / null | CHƯA KIỂM |
| Dữ liệu ngắn | 19 | 54/0 | null / null | CHƯA KIỂM |
| Output macro | 51 | 0/51 | null / null | CHƯA KIỂM |
| Clock | 4 | 1/4 | null / null | CHƯA KIỂM |
| Toàn chip | 324 | 351/284 | null / null | CHƯA KIỂM |

Nguồn nền: `R/manifest-324.json.nets[*].violations_max_ss`; các số 0 nền là đã đếm, không đại diện số chưa đo sau ECO.
Repeater dự báo=null; UNKNOWN của mô hình=null — **CHƯA KIỂM**. Chưa có nhóm nào được hiệu chuẩn bằng mẫu T050 thật.
So H9 60/60: chưa thể chấm; để đạt ≤25/≤25 từ nền cần giảm **326/259**. Chưa có số giảm đo được để so hai mốc này.
Kịch bản T049 70–140/46–98 là giả định chưa hiệu chuẩn, không phải phần dư B5. Không suy ba mẫu sạch thành toàn chip sạch hoặc dự kiến đạt 10(e).

## 7. Ngân sách và tính hợp lệ lượt

| Tag | Số lần chạy đã ghi nhận | Phút chạy / trần | Trạng thái |
|---|---:|---|---|
| dry-T050 | 0 | null — CHƯA KIỂM / 40 phút | B1 chưa mở |
| soc-T050-QS | 0 | null — CHƯA KIỂM / 40 phút | SKIPPED |
| soc-T050-QU | 0 | null — CHƯA KIỂM / 40 phút | SKIPPED |
| soc-T050-QC | 0 | null — CHƯA KIỂM / 40 phút | SKIPPED |

Nguồn: `R/preflight-b0.json.tags`, `R/dryrun-t050.json`, `R/verification-b0.json`, log runner; B6 kiểm các thư mục tag vẫn vắng trên filesystem.
Không có started.json/finished.json/measure.json/verdict.json của QS/QU/QC vì không khởi chạy; không tạo marker giả. Exit/timed_out/OOM/RAM đỉnh mỗi mẫu=null — CHƯA KIỂM.
Wrapper `run_t050_tag.sh` chỉ được kiểm cú pháp ở B0; setsid/flock/timeout/nhãn/mount/lifecycle runtime **CHƯA KIỂM** vì chưa có container T050.
**0 flow đầy đủ; 0 Magic; 0 tag chạy lại/cứu; không push.** Runner chuỗi giữ SHA-256 `b951c8ab2979a7054f39ce9b3030482f296089bf0d0bd6734d802271b3da56a3`.

## 8. Đã kiểm

- B6 dùng Python chuẩn chỉ đọc: tự đếm CSV/nhóm manifest, đối chiếu giá trị và trạng thái JSON/log; băm lại 160 file duy nhất trong các bảng hash nguồn B0, gồm 4 đầu vào ghim và runner: tất cả khớp.
- Đọc lại nguồn coverage: 18 report clock không có target, 18 report hold không có Startpoint/Endpoint bank 5; giữ ba số null.
- Xác nhận prediction/gates/model chưa có, các thư mục dry/QS/QU/QC chưa có; không gọi Docker để kiểm lại trạng thái hiện tại.
- Kiểm báo cáo ≤200 dòng, marker cuối, bốn file B6 <1 MiB/file, diff chỉ đúng danh sách B6; commit cục bộ theo `R/COMMIT-LIST.txt`, không dòng ghi công.

## 9. Chưa kiểm và đề xuất

- CHƯA KIỂM B1/binding/Tcl/decoder/context/propagated clock, wrapper runtime, B2, site/legalization, mọi số sau ECO QS/QU/QC, net kề, route/RCX/STA 9 góc/antenna/DRC/disconnected.
- CHƯA KIỂM latency/skew/hold chuyên biệt bank 5, B5/H7/H9, test chức năng/signoff ứng viên, rà độc lập T050 và duyệt cuối của Claude.
- **Dừng, chốt T042-d; 10(e) chưa đạt 351/284.** Không mở full hoặc mẫu bổ sung từ báo cáo này. Claude + Quân quyết định tiếp theo; mọi phần thiếu vẫn CHƯA KIỂM.

T050-BAOCAO: DONE
