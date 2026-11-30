# T052-fix4-I7B — B600-ARE, codexB

Đã chuẩn bị pipeline một lệnh, pre-spec niêm phong, guard và bộ test. **Chưa chạy Docker/OpenROAD**, chưa có kết quả vật lý ARE, STA mới hay verdict v2/v3 của ARE. Đầu phiên: nhánh `t052-fix4-I4B/20261129`, HEAD `2aa7d55b7560b665cad3f12872043b0dd586f34e`.

## Thiết kế và phạm vi đóng băng

- Bắt đầu trực tiếp từ ODB B600 sau bước 39, lượt I4B run4: `~/t052-fix4-I4B-scratch/outputs/B600/40-soc-insertchannelwaypoints/soc_top.odb`. Không replay lại 657 sự kiện ECO cũ, không chạy bước 37–39 lần nữa.
- Nguồn chọn net: `~/t052-fix4-I6B-scratch/results.json`, SHA **`99717d846ff27609d59e6dc7de73dfa949b2c48318d1eb022a7d6b860fc60160`**. Tập sửa đúng **39 net**, gồm **22 net ra ECO + 17 net nền trong tập kiểm v3**; giữ đủ mọi tên trong pre-spec, không chỉ sửa 22 net ECO. Gate anchor rút từ báo cáo antenna thô I6B đã seal: **49 pin gate**.
- Một phương án duy nhất, một lượt: **4 `sky130_fd_sc_hd__diode_2`/gate**, đúng **196 diode**, tối đa **20 diode/net**. Không tăng diode, nới khoảng cách hoặc đổi net sau khi thấy số. `T052_ARE_diode_*` là tên riêng, không giả làm buffer ECO.
- Đặt theo thuật toán site trống hiện có `ParamHaloSiteIndex`: duyệt ứng viên theo khoảng cách Manhattan tới tâm cell, rồi Y/X/orient/tên row; cao bằng row, X đúng pitch, bbox trong row, đúng orient, không chồng cell/blockage, tránh halo macro 20 µm. Tìm trong bán kính 40 µm; sau đặt còn bắt buộc khoảng cách **pin diode → pin gate ≤40 µm**. Hết site hoặc quá khoảng cách thì dừng, giữ output lỗi; không eviction/DPL.
- Kiểm PG đủ VPWR/VPB/VGND/VNB; chỉ nối DIODE vào net đã đăng ký và pin anchor phải là gate INPUT đang nằm trên net đó. Không sửa terminal có sẵn, master/XY/orient/status/DoNotTouch của **bất kỳ cell B600 nào**. R1 tương đối C vẫn giữ đúng 15 swap cũ; ARE có kiểm mạnh hơn, không miễn swap nào so chính B600 đầu vào.
- Nạp đúng guide SS đã seal của B600 → snapshot mọi native segment → `global_route -start_incremental` → đánh dấu đúng 39 net bẩn và chèn diode → `global_route -end_incremental -allow_congestion ...`. So mọi native segment trước/sau: ngoài 39 net thay đổi dù chỉ một net thì ERROR. Không gọi `repair_antennas`, full GRT hoặc DPL.
- **Lý do bắt buộc `-allow_congestion`:** nguồn OpenROAD commit `edf00dff99f6c40d67a30c0e22a8191c5d2ed9d6`, `GlobalRouter.cpp:4674–4718`, cho thấy nhánh incremental khi overflow và `!allow_congestion_` có thể thêm net ngoài tập bẩn và gọi `opendp_->detailedPlacement`. Cờ này tắt nhánh đó; **không nới luật overflow**, R6 vẫn bắt buộc bằng 0. Nguồn và provenance đã được hash trong registration.
- C = K1_39, views giữ đúng byte từ C đã seal. C nạp guide của chính nó, chạy cùng phiên incremental với **journal rỗng, tập bẩn rỗng**; mọi route C phải giữ nguyên. C và ARE đều chạy STA mới TT/SS/FF, cùng RC nominal TLEF, layer policy và mã ghi report 17 chữ số. Mỗi replay ARE phải tái tạo đúng diode/site, mọi cell/terminal/partition và **toàn bộ route** của phiên mutation, kể cả nền.
- Sau STA SS: đo lại đủ WL và slew của mọi đoạn data_long; thiếu số/hữu hạn/coverage không đạt thì lỗi. Dùng nguyên hàm `evaluate_post_final_check` để quyết định hội tụ, không kế thừa flag hội tụ B600 cũ. Chạy audit, d36 equivalence, đo clock 3.001 lá × 3 góc × 2 cạnh, macro_output và đầy đủ R6 từ báo cáo mới.

## Bộ đo, verdict và pre-spec

- Điểm cắm rõ ràng: `antenna_meter_i7b.py`, interface `measure(design, output, targets, existing) -> measurement-v1` và `validate(output, targets)`. Dùng nguyên parser I6B, cờ `(VIOLATED)` của engine trước làm tròn và quy tắc thiếu guide/native geometry/Pin/Layer/ratio → **null, FAIL**. Bộ đo chỉ nạp guide SS mới, không tự route; so mọi native segment và snapshot cell/topology trước/sau `check_antennas`.
- **Tập kiểm R4′ vẫn đủ 995 net**, không thu hẹp thành 39 net sửa. Giữ nguyên 128 tên thiếu số của I6B trong pre-spec. Không làm phần đo net ngắn hay diễn giải cận 54S/0C của I7A. Nếu 128 net vẫn không đo được thì ARE **FAIL v3**, dù 39 net hết antenna.
- Thay adapter sau này phải có **registration mới**: SHA mã, interface, policy và danh sách đều được khóa; không có tùy chọn đổi bộ đo sau số.
- R1/R2/R3/R5/R6 gọi nguyên các hàm production v2 và kiểm raw float. R2 chỉ ánh xạ nhãn producer I7B sang nhãn I5B mà classifier cũ nhận **sau** khi kiểm phạm vi/tên/master/net/gate/count/site của I7B; kết quả vẫn ghi đúng producer và journal I7B, không giả provenance. Báo đủ từng cell thêm và diode clock; diode clock làm FAIL.
- R4/v2 báo đủ net mới/hết vi phạm toàn chip so C cùng adapter; lưu riêng phép tập-con và bắt coverage đủ trên tập kiểm. R4′/v3 chỉ cần một vi phạm hoặc một null trong 995 net là FAIL. Chỉ báo nền ngoài tập/C để tham khảo trong v3. I5B/v2 và I6B/v3 cũ giữ nguyên FAIL.
- Các ngưỡng timing, clock, zero-margin 60/60, giảm 150/150, macro 51/51, stub 25 µm/cap 0,018 pF, overflow/GRT/coverage/hash/topology đều ghi trong pre-spec và giữ nguyên v2/v3. Không sửa luật, gates hoặc plan. **PASS v2/v3 không là PASS gates.json; H-B vẫn xung đột `plan.json:529`.**
- Pre-spec execution và sidecar đóng băng tại **`AI/T052-fix4-I7B-registration/pre_spec.{json,sha256}`**, UTC **`2026-11-30T08:13:39.241615+00:00`**, SHA **`6103d9b8fd56b7f5fe0a2836f9bd88359e4974377a119080a71b6e49b0f49a91`**. Ghi đủ 39 net, 49 gate, 995 net kiểm, SHA nguồn/mapping qua insertion, guide/views, mã, luật, tham số, điều kiện dừng và 1.732 input +191 host reference hash.
- Khi chạy, runner chép **nguyên byte** registration này vào scratch I7B trước container đầu; registration khác đã tồn tại thì từ chối ghi đè. Có kiểm UTC seal < start < measurement < finish, request SHA, input trước/sau, seal output và seal toàn bộ evaluation. Thay đổi protected/evidence hoặc hash cuối lượt sẽ vô hiệu mọi verdict, kể cả score từng PASS.

## Kiểm đã chạy và lỗi đã xử lý

- **34/34 test I7B +35/35 I6B +23/23 v2 =92/92**, production guard positive/negative: cell nền dịch 0,46 µm/lật/resize/xóa/status/DNT, diode ngoài net/gate/master/producer/count/distance, hết site/site replay khác, route nền bị đổi/thêm/xóa, native repair/full route/DPL, null/missing geometry, SHA/report giả, timestamp cũ, preview, mount rw ngoài phạm vi, variant lạ, score chưa seal, lỗi hash cuối dry-run. Có test gọi trực tiếp classifier R2 với diode I7B trên net nền và validator output C đầy đủ.
- **`py_compile` 7/7**, global symbol worker/evaluator/meter không thiếu tên. `git diff --check` sạch ở lượt kiểm mã.
- **Dry-run `--stage all` exit 0**, stderr rỗng, **1.732 input +191 host hash**, protected **4/4**, evidence **9/9**, seal I4B/I5B/I6B khớp. In đúng **hai lệnh** container C/ARE; không chạy Docker/EDA/socket.
- Logs/checks tại **`/tmp/t052-fix4-I7B-checks/`**: `selftest.{stdout,stderr}.log`, `checks/selftest.json`, `pycompile.json`, `freeze.json`, `dry-run.{stdout,stderr}.log`, `registration/`, `checks/{preflight-hashes,pipeline-final-post-hashes}.json`.
- Lỗi gặp khi kiểm dữ liệu thật: guard đầu tiên đòi `pipeline_complete_valid=True` của I6B, nhưng I6B cố ý ghi False/INCOMPLETE vì 128 net thiếu số, trong khi `errors=[]` và verdict là FAIL. Đã sửa guard I7B nhận đúng bản ghi INCOMPLETE/FAIL đã ghim SHA và seal; không sửa I6B hoặc chuyển net thiếu thành sạch.
- Chuẩn hóa tên: tên bus trong report có escape, còn results dùng tên normalized; dùng `norm` trước khi ghép section/gate/net để giữ đủ 17 net nền. Không match tên thô rồi làm mất bus.
- Rủi ro native incremental tự mở rộng/DPL đã xử lý bằng cờ trên và so native segment toàn chip. Cảnh báo `read_guides` về parasitic được ghi rõ: báo cáo annotation/coverage/hash STA phải kiểm thật, không coi có lệnh `estimate_parasitics` là bằng chứng annotation đủ.
- Khi đóng bundle trong bare Git tạm, lệnh `diff --cached --check` thiếu revision nền đã so toàn cây với cây rỗng (HEAD tạm chưa tồn tại), sinh output lớn và lỗi decode UTF-8. Sửa lệnh thành `diff --cached --check <base_HEAD>`, chỉ kiểm đúng 11 file bàn giao; không sửa source registration hoặc Git dùng chung.

## Giới hạn phiên và bàn giao

Sandbox hiện tại chỉ cho ghi worktree và `/tmp`, không cho ghi `~/t052-fix4-I7B-scratch` hoặc Git common `~/soc-teleport/.git`. Vì vậy registration nguồn được lưu trong worktree, kiểm/dry-run ở `/tmp`; **scratch I7B chưa bị ghi**. Commit được tạo trong Git object/index riêng dưới `/tmp` và bàn giao bằng **`/tmp/t052-fix4-I7B-checks/I7B.bundle`**, metadata `commit-info.json`; không cập nhật nhánh/index dùng chung. Không commit runs/, đề I4 untracked hoặc dòng AI attribution; không push. Claude có thể nhập bundle sau khi duyệt.

**Một lệnh Claude chạy trên worktree hiện tại** (mọi output container chỉ ghi `/out`, bind rw duy nhất vào scratch I7B; `flock ~/.openlane.lock`, image digest ghim, `--read-only --network=none --pull=never`):

```bash
python3 -B /home/quanpham071204/soc-teleport-agy-t052-fix4-I4B/SoC/openlane/soc/t052fix4/run_fix4_i7b.py --stage all
```

Stage riêng: `prepare`, `control`, `b600-are`, `evaluate`, `report`, `self-test`; dry-run: thêm `--dry-run`. Lượt vật lý luôn ghi `~/t052-fix4-I7B-scratch`, không có override execution. Output dở dang bị từ chối tái dùng/ghi đè; giữ lại để duyệt lỗi, không tự xóa hoặc tune.

**Chưa kiểm:** binding/runtime OpenROAD mới, legality/placement thật 196 diode, overflow sau sửa, giá trị antenna ARE và coverage 995 net, STA mới TT/SS/FF, data_long convergence, slew/cap, clock R3, R6 và verdict ARE. DRT/RCX/Magic/full flow/tag, antenna sau DRT, pin-access/SRAM API, mô hình hiệu chuẩn vẫn CHƯA KIỂM. Không gọi PASS khi chưa có lệnh vật lý thật.

DONE-codexB-I7B
