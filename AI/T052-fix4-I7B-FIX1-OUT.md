# T052-fix4-I7B-FIX1 — codexB

**Đã sửa lỗi so sánh SWIG proxy; 49/49 anchor hợp lệ. Attempt 1 giữ FAIL tại mutation, không sửa kết quả hay pre-spec cũ. Chưa chạy vật lý attempt 2.** HEAD nhận việc: `38f9092fa9f5304420df67780b8883c1c000dc20`.

## Anchor và điều kiện gây lỗi

- Sự kiện đầu tiên: **`T052_ARE_diode_1`**, net **`T052_buf_119_out`**, anchor **`wire5099/A`**, master `sky130_fd_sc_hd__clkbuf_2`. Dừng trước `dbInst.create`, vì **`sink.getNet() == net`** so hai Python/SWIG proxy khác nhau của cùng net. Không phải lỗi escape/bus, mất terminal, sai net, output, macro hay chân clock.
- `terminal_index` dùng `norm(instance + '/' + mterm)`, chứa đúng tên anchor. Audit ODB và DEF cùng nối `wire5099/A → T052_buf_119_out`. LEF: `CLASS CORE`, `A` là INPUT/SIGNAL, gate area 0,213 µm². Net là SIGNAL, không thuộc SPECIALNETS. Những predicate còn lại đều đúng.
- Helper có sẵn `insert_t052.same_net()` đã ghi rõ SWIG không có pointer equality; các worker cũ dùng helper này cho load và PG. FIX1 dùng nguyên helper tại guard anchor và guard PG; không chuẩn hóa hai tên khác nhau thành cùng net.
- Danh sách **đủ 49 anchor**, theo thứ tự sự kiện, có master/direction/class và từng predicate: [T052-fix4-I7B-FIX1-ANCHORS.tsv](T052-fix4-I7B-FIX1-ANCHORS.tsv). Chứng cứ JSON, SHA nguồn, từng input SRAM: [T052-fix4-I7B-FIX1-diagnosis.json](T052-fix4-I7B-FIX1-diagnosis.json). Kết quả: tồn tại 49/49, đúng net 49/49, INPUT 49/49, không phải chân clock 49/49, không phải BLOCK 49/49; **không có anchor thật sự không hợp lệ theo guard đã đăng ký**.
- Hai anchor `ANTENNA_1602/DIODE`, `ANTENNA_1603/DIODE` trên `T052_buf_534_out` vẫn giữ nguyên: LEF của diode_2 là `CORE ANTENNACELL`, INPUT/SIGNAL, có ANTENNAGATEAREA 0,4347 µm². Đây là pin được report/guard cũ nhận; không tự bỏ chúng hoặc giảm 196 diode.
- Đã kiểm chỉ đọc qua **audit của ODB B600 được seal**, DEF cùng nguồn và LEF gốc; không có binding `odb` trên host. SHA ODB: `a40d047dfe8ed8549891c9f63ea65b1ca3667b8433438adbc78ffba0a914a7e2`. Audit ghi đúng SHA ODB này; toàn bộ output seal B600 và I6B đã được kiểm lại. Không tuyên bố có probe proxy trên OpenDB thật trong phiên FIX1.

## Sửa mã và xác nhận SRAM

- `checked_anchor()` giữ nguyên năm predicate và ghi rõ `anchor`, `net`, danh sách `failed` trong lỗi; được gọi trước chọn site và khi insert/replay. PG cũng so qua `same_net`; PG sai vẫn dừng và ghi anchor/supply. Không thay net, anchor, 4 diode/gate, 40 µm, site/halo, replay, scope route, R1–R6, meter hoặc null policy.
- Xác nhận độc lập kết luận I7A bằng audit/DEF/LEF gốc, không lấy bảng I7A làm đáp án: **125/128 net thiếu số có input SRAM không có ANTENNAGATEAREA**; LEF SRAM không có từ khóa ANTENNA. Ba tên còn lại: `T052_buf_47_out`, `T052_buf_65_out`, `_08168_`. Dữ liệu từng net/pin nằm trong JSON chẩn đoán.
- 125 net SRAM tiếp tục null/FAIL theo R4′ v3 với model hiện tại; sửa hết 39 net cũng không làm đủ 995 số đo. Không suy gate area từ pin rectangle/capacitance và không miễn net SRAM. Chưa công bố verdict vật lý mới.

## Archive và pre-spec attempt 2

- Bản sao archive đã tạo và kiểm SHA: **`/tmp/t052-fix4-I7B-FIX1-checks/attempt-1/`**. Giữ **126 file / 866.734.484 byte** của scratch run1 trong `raw/`, **114 file mã/đầu vào repo gốc** khớp registration trong `registered-code/`, và log ngoài `T052-I7B-run1.log`. File mã đã sửa được lấy nguyên từ commit attempt 1 và đối chiếu SHA; không ghi ngược mã mới vào archive.
- Manifest `archive.json` SHA: **`a53b8ebed8bc110585b0f76adbb88c076ed19d58ce3e399fc0e11d81df86e1ed`**. Đã kiểm nguyên byte nguồn ↔ bản sao và output seal C. `raw/results.json` giữ nguyên null/CHƯA KIỂM của verdict; ledger ghi **FAIL_MUTATION** cho attempt 1, không đổi thành một lượt đạt hoặc một lượt chưa chạy.
- Sandbox chỉ ghi worktree và `/tmp`, nên scratch gốc `~/t052-fix4-I7B-scratch` vẫn nguyên vẹn. Lệnh archive bên dưới sẽ tạo **`~/t052-fix4-I7B-attempt-1`**, giữ cả bản sao `raw/` và thư mục gốc chuyển sang `original-active/`; không xóa dữ liệu. Guard kiểm snapshot đúng registration attempt 2 trước khi chuyển. Runner kiểm archive trước/sau và từ chối ghi nếu active registration còn thuộc lượt cũ.
- Pre-spec mới: [T052-fix4-I7B-FIX1-registration/pre_spec.json](T052-fix4-I7B-FIX1-registration/pre_spec.json), SHA **`03dee78dbbb03080dcb5d90bdb06bccfa5084d28a8be2a473c51315056753f35`**, UTC **2026-11-30T08:37:44.202338+00:00**. Dẫn chiếu attempt 1 SHA `6103d9b8…f49a91`, code HEAD, FAIL_MUTATION, event/anchor và digest của toàn bộ snapshot/mã/log archive.
- So cấu trúc với pre-spec attempt 1: chỉ thay `frozen_utc`, `code_head_at_registration`, `files`, `host_only_files`, thêm `attempt=2` và `previous_attempt`. **Mọi trường còn lại bằng nhau**, bao gồm nguyên `plan`, `policy`, sources, meter, ngưỡng và stop conditions. Mỗi attempt vẫn chỉ một lượt, không retry/tune tự động. C phải chạy lại dưới parent mới, không tái dùng seal C run1.
- Một bản đăng ký dự thảo trước thực thi được giữ nguyên cùng toàn bộ mã đã hash trong `/tmp/t052-fix4-I7B-FIX1-checks/pre-execution-draft-1/`; sau đó thêm guard chặn gọi runner trước archive và freeze bản cuối ở trên. Không có Docker/EDA hay phép đo nào dưới bản dự thảo.

## Kiểm đã chạy và giới hạn

- **100/100 test**: I7B 42 + I6B 35 + v2 23; **py_compile 9/9**, `git diff --check` sạch. Test regression dùng đúng mã `repair_eco_i7b.py` của attempt 1 đã archive: fixture của sự kiện đầu, mỗi `getNet()` trả proxy mới cùng tên, vẫn lỗi guard trước tạo cell. Bản sửa đi hết insert và bốn PG. Có ca sai net/disconnected/missing/output/CLK/BLOCK, từng PG sai, archive/activation/overwrite/tamper và gọi sai thứ tự không ghi lại kết quả cũ.
- **Dry-run all exit 0**, stderr rỗng; **1.734 input +195 host reference**, protected **4/4**, evidence **9/9**, hai lệnh container C/ARE. Kiểm input/seal/lineage archive ở preflight và finally đều qua; không gọi Docker. Logs, regression gốc, freeze/diff và kiểm cuối nằm trong `/tmp/t052-fix4-I7B-FIX1-checks/`.
- Lỗi khi làm công cụ chẩn đoán: `audit.complete` thực tế là chuỗi `T052_COMPLETE`, không phải boolean; LEF GPIO/core-side thay thế có macro trùng. Đã dùng đúng completion marker và chỉ đọc CELL_LEFS + macro LEF thực sự nạp. Một fixture site cũ thiếu `getName()` được bổ sung để mô phỏng API thật; không đổi guard production để chiều fixture.
- **Chưa kiểm:** runtime OpenDB bản sửa, site/placement 196 diode thật, incremental routing/overflow, antenna ARE, STA TT/SS/FF mới, convergence, R1–R6 và verdict ARE. Không Magic/full flow/tag/DRT/RCX; không sửa gates, luật v2/v3, pre-spec cũ, r1/r2, protected hoặc worktree I7A. H-B vẫn xung đột `plan.json:529`.

## Bàn giao cho Claude

Commit qua bundle **`/tmp/t052-fix4-I7B-FIX1-checks/commit/I7B-FIX1.bundle`**, SHA commit/bundle và danh sách file trong `commit/commit-info.json`; object/index riêng dưới `/tmp`, không cập nhật index/nhánh chung, không push, không dòng AI attribution. Không đưa đề I4 untracked vào commit.

Sau khi duyệt/nhập bundle, chạy từ Bash (archive lỗi thì dừng, không chạy lại hay sửa ngược attempt 1):

```bash
set -euo pipefail
python3 -B ~/soc-teleport-agy-t052-fix4-I4B/SoC/openlane/soc/t052fix4/archive_fix4_i7b_fix1.py --activate
python3 -B ~/soc-teleport-agy-t052-fix4-I4B/SoC/openlane/soc/t052fix4/run_fix4_i7b.py --stage all 2>&1 | tee ~/soc-teleport-logs/T052-I7B-run2.log
```

Kiểm lại archive riêng: `python3 -B ~/soc-teleport-agy-t052-fix4-I4B/SoC/openlane/soc/t052fix4/archive_fix4_i7b_fix1.py --verify-only`. Nếu snapshot run1 đã đổi hoặc archive đích đã tồn tại thì lệnh từ chối, giữ dữ liệu để duyệt.

DONE-codexB-I7B-FIX1
