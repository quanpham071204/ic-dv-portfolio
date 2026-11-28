# T042 — Rà soát độc lập kết quả Magic DRC trên GDS lượt d (`soc-25mhz-T042-d`)

- **Thời điểm rà soát:** `2026-11-20T00:32:00+07:00`
- **Vai trò:** Người rà độc lập (chỉ đọc; không chạy Magic hay Docker; không sửa bất kỳ file nào ngoài `/home/quanpham071204/soc-teleport/AI/T042-RASOAT-MAGIC.md`; không `git commit`).
- **Đối tượng rà soát:**
  - Mục Magic mới nhất (`## Thu kết quả Magic DRC GDS lượt d hoàn tất — 2026-11-20, 00:22 +07:00 (Gemini qua agy)`, dòng 751–875) trong `/home/quanpham071204/soc-teleport/AI/T042-BAOCAO.md` (commit `c5e5d39c1daf43cc3bcf2fab0028e153b25bf346`).
  - Hồ sơ chạy và báo cáo DRC đã lưu tại `/home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-T042/magic-d-20261119/` (mã nguồn chạy/giám sát được đóng băng từ commit `d535274d9cda7e0e5a8114f3a4e4f007f02aa9ba` trước giờ khởi chạy).
  - Quy tắc L54 và mục 06L trong `/home/quanpham071204/soc-teleport/SoC/SO-TAY-HOC.md`, cùng quy ước tại `/home/quanpham071204/soc-teleport/AI/AGENTS.md`.

---

## 1. Kiểm tra điều kiện hoàn tất L54 và tính toàn vẹn đầu vào trước khi tin số lỗi

Đối chiếu trực tiếp các file bằng chứng trong `/home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-T042/magic-d-20261119/` với 5 điều kiện L54 trong `/home/quanpham071204/soc-teleport/SoC/SO-TAY-HOC.md` (dòng 312 và 3080–3151):

1. **Dấu hiệu kết thúc `DRC Checking DONE` trong log Magic:**
   - Đọc trực tiếp `/home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-T042/magic-d-20261119/magic.log` (`80.244` byte, `850` dòng): dòng 15 có `T042_MAGIC_BEGIN`, dòng 842–850 có đầy đủ chuỗi hoàn tất:
     ```text
     [INFO] Loading soc_top

     DRC style is now "drc(full)"
     Loading DRC CIF style.
     [INFO] COUNT: 75792909
     [INFO] Should be divided by 3 or 4
     [INFO] DRC Checking DONE (/out/reports/drc_violations.magic.rpt)
     [INFO] Saving mag view with DRC errors (/out/views/soc_top.drc.mag)
     [INFO] Saved
     ```
   - Không có `T042_MAGIC_ERROR` hay lỗi cú pháp Tcl trong `/home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-T042/magic-d-20261119/magic.log`. (Các dòng thông báo về layer/datatype không xác định hoặc `contact_7 placed on top of itself` khi nạp `sky130_fd_bd_sram__*` / `sky130_sram_2kbyte_1rw1r_32x512_8_*` là đặc trưng cố hữu của GDS macro OpenRAM, giống các lượt 01–06L).
2. **Thời điểm ghi và kích thước báo cáo DRC sau khi bước bắt đầu:**
   - Theo `/home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-T042/magic-d-20261119/preflight.json`, commit `d535274d9cda7e0e5a8114f3a4e4f007f02aa9ba` có `committer_epoch = 1795101769` (`2026-11-19T15:22:49+00:00`), đứng trước thời điểm khởi chạy `launch_epoch = 1795101831.1551554` (`62,155` giây).
   - Container `t042-magic-d-20261119` (`74a6f40158f67f7d76b327a42bce09bcacffd70f6c1f117e5c7bbea842ec306a`) bắt đầu lúc `2026-11-19T15:23:52.188219387Z`; tiến trình Magic bắt đầu lúc `2026-11-19T15:23:52.504826+00:00` (theo `/home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-T042/magic-d-20261119/magic-exit.json`).
   - Kiểm tra `stat()` trực tiếp trên `/home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-T042/magic-d-20261119/reports/drc_violations.magic.rpt`:
     - Kích thước: **`3.284.066.836` byte** (~3,059 GiB, khác hoàn toàn trường hợp 0 byte của L54).
     - `mtime_ns = 1795108142855318877`, tương ứng **`2026-11-19T17:09:02.855319+00:00`** (`2026-11-20T00:09:02.855319+07:00`), tức được ghi xong **sau khi tiến trình Magic bắt đầu `6.310,350` giây (~1 giờ 45 phút 10,35 giây)**.
     - Dòng cuối của file báo cáo kết thúc bằng `[INFO] COUNT: 75792909` và `[INFO] Should be divided by 3 or 4`.
   - File `/home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-T042/magic-d-20261119/views/soc_top.drc.mag` có kích thước **`117.579.580` byte**, `mtime_ns = 1795108152433742568` (`2026-11-19T17:09:12.433743+00:00`).
3. **Mã thoát (`exit`) của Magic và container:**
   - `/home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-T042/magic-d-20261119/magic-exit.json` ghi nhận Magic kết thúc lúc `2026-11-19T17:09:14.504515+00:00` với `exit_code: 0`.
   - `/home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-T042/magic-d-20261119/run-result.json` và `/home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-T042/magic-d-20261119/container-inspect-end.json` ghi nhận container kết thúc lúc `2026-11-19T17:09:14.821993422Z` với `docker_run_exit: 0`, `container_exit: 0`, `State.Status = "exited"`, `State.ExitCode = 0`.
4. **Kiểm tra OOM (`dmesg` và `OOMKilled`):**
   - `/home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-T042/magic-d-20261119/container-inspect-end.json` xác nhận `State.OOMKilled = false`, `State.Dead = false`, `State.Error = ""`.
   - `/home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-T042/magic-d-20261119/kernel-oom-before.json` (`2026-11-19T15:23:51.951873+00:00`) và `/home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-T042/magic-d-20261119/kernel-oom-after.json` (`2026-11-19T17:09:17.276188+00:00`) đều có `exit_code: 0`, `oom_line_count: 0`, `oom_lines: []`.
   - Người rà chạy trực tiếp `dmesg --time-format iso` tại thời điểm rà soát cũng nhận được `exit_code = 0`, `oom_count = 0`.
5. **Ngưỡng dừng của bộ giám sát (`monitor.py`):**
   - Trong `/home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-T042/magic-d-20261119/monitor.py` (dòng 27–28, 56–57), điều kiện dừng là kết hợp `AND`: `MemAvailable < 1.048.576 KiB` (1 GiB) **VÀ** `SwapUsed > 14.680.064 KiB` (14 GiB).
   - Người rà đã quét độc lập toàn bộ **`3.205` mẫu** trong `/home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-T042/magic-d-20261119/memory.jsonl`:
     - `MemAvailable` nhỏ nhất: **`54.760 KiB`** (~53,48 MiB)
     - `SwapFree` nhỏ nhất: **`8.824.788 KiB`** (trên `SwapTotal = 16.777.216 KiB`)
     - `SwapUsed` lớn nhất: **`7.952.428 KiB`** (~7,584 GiB, thấp hơn nhiều so với ngưỡng `14.680.064 KiB`)
     - Số mẫu thỏa điều kiện dừng kết hợp: **`0 / 3.205`**.
   - Do đó bộ giám sát không can thiệp dừng container (`resource_stop: null` trong `/home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-T042/magic-d-20261119/run-result.json`, không tồn tại file `resource-stop.json`).
6. **Đối chiếu SHA-256 đầu vào trên đĩa:**
   - Người rà tự băm lại toàn bộ các file đầu vào trong workspace, tất cả đều khớp 100% với `/home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-T042/selected.json`, `/home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-T042/magic-d-20261119/input-hashes.json`, `/home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-T042/magic-d-20261119/supporting-input-hashes.json`, `/home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-T042/magic-d-20261119/macro-outlines.json` và mục Magic mới nhất của `/home/quanpham071204/soc-teleport/AI/T042-BAOCAO.md`:

| Đường dẫn tuyệt đối | Kích thước (byte) | SHA-256 thực tế trên đĩa | Khớp hồ sơ |
|---|---:|---|---|
| `/home/quanpham071204/soc-teleport/SoC/openlane/soc/runs/soc-25mhz-T042-d/56-klayout-streamout/soc_top.gds` | `92.632.876` | `074a42300c44b12fdd857fa53f1349654d1cc2ba8408c5732583a7b10965d289` | Khớp |
| `/home/quanpham071204/soc-teleport/SoC/openlane/soc/runs/soc-25mhz-T042-d/56-klayout-streamout/soc_top.klayout.gds` | `92.632.876` | `074a42300c44b12fdd857fa53f1349654d1cc2ba8408c5732583a7b10965d289` | Khớp |
| `/home/quanpham071204/soc-teleport/SoC/openlane/soc/runs/soc-25mhz-T042-d/55-magic-streamout/soc_top.magic.gds` | `162.795.964` | `3349a6b0e99203509cb7b008acc2af526861e0e2be2f5beb35d287933d4051f5` | Khớp |
| `/home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-T042/magic-d-20261119/reference-drc.tcl` | `2.402` | `b251d57c8e90a00a4a7364ba577308a9c579c67291309ff5c121a5789ce41e99` | Khớp |
| `/home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-T042/selected.json` | `4.530` | `f5dd751618fa53915c3d000bd3a03c071031685b3d4d5187787ca7539a13faad` | Khớp |
| `/home/quanpham071204/soc-teleport/SoC/openlane/soc/runs/soc-25mhz-T042-d/resolved.json` | `155.346` | `38fd9a2bc75bbcbcfd188362fca823382b672157de470faccff0aed5bbd25b77` | Khớp |
| `/home/quanpham071204/soc-teleport/SoC/openlane/soc/runs/soc-25mhz-T042-d/51-odb-cellfrequencytables/soc_top.def` | `84.673.222` | `1410a4f19d63489816d0141c122b8e1cf7985da5a3ba7e66f242119c8e309bc2` | Khớp |

**Kết luận mục 1:** Báo cáo DRC tại `/home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-T042/magic-d-20261119/reports/drc_violations.magic.rpt` và mục Magic mới nhất của `/home/quanpham071204/soc-teleport/AI/T042-BAOCAO.md` **hợp lệ và thỏa mãn đầy đủ mọi điều kiện L54**.

---

## 2. Tự đếm lại độc lập số lỗi ngoài macro từ báo cáo DRC bằng Python chỉ đọc

- **Phương pháp đếm độc lập:**
  - Không gọi và không import `/home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-T042/magic-d-20261119/classify.py`.
  - Tự đọc trực tiếp `/home/quanpham071204/soc-teleport/SoC/openlane/soc/runs/soc-25mhz-T042-d/51-odb-cellfrequencytables/soc_top.def`, trích `UNITS DISTANCE MICRONS 1000` và 16 dòng đặt `FIXED` của `sky130_sram_2kbyte_1rw1r_32x512_8`, kết hợp kích thước chuẩn `683,1 × 416,54 µm` (đối chiếu khớp với `/home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-06L/magic-drc-in-out-macro.txt` và `/home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-T042/magic-d-20261119/macro-outlines.json`) để dựng khung tọa độ `[bx1, by1, bx2, by2]` của 16 macro SRAM.
  - Viết script Python chỉ đọc riêng biệt, chụp snapshot `(size, mtime_ns)` toàn bộ các file trong `/home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-T042/magic-d-20261119/` trước và sau khi chạy (xác nhận `s_before == s_after`), quét toàn bộ `3.284.066.836` byte của `/home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-T042/magic-d-20261119/reports/drc_violations.magic.rpt`.
- **Kết quả đếm độc lập của người rà:**
  - Tổng số dòng tọa độ hộp lỗi đếm được: **`75.792.909`** (khớp chính xác `[INFO] COUNT: 75792909` ở cuối file báo cáo và trong `magic.log`).
  - Tổng số chuỗi tiêu đề luật trong báo cáo: **`30`** (không có lỗi `nwell.4` nào).
  - **Phân loại theo hình chữ nhật lỗi đóng nguyên vẹn (`bx1 <= x1 <= x2 <= bx2` và `by1 <= y1 <= y2 <= by2`):**
    - Số hộp lỗi nằm hoàn toàn trong một macro SRAM (`inside`): **`75.792.909`**
    - Số hộp lỗi ngoài 16 macro SRAM, kể cả cắt biên (`outside_including_crossing`): **`0`**
    - Số hộp lỗi cắt biên macro (`crossing`): **`0`**
  - **Phân loại theo tâm hộp lỗi (`cx = (x1+x2)/2`, `cy = (y1+y2)/2`):**
    - Số hộp lỗi có tâm nằm trong 16 macro SRAM (`inside_by_center`): **`75.792.909`**
    - Số hộp lỗi có tâm nằm ngoài 16 macro SRAM (`outside_by_center`): **`0`**
  - **Kiểm tra hình học bổ sung của người rà (ngoài `classify.py`):**
    - Số hộp có thứ tự tọa độ bất thường (`x1 > x2` hoặc `y1 > y2`): **`0`**.
    - Kích thước hộp lỗi lớn nhất: rộng **`314,560 µm`**, cao **`261,870 µm`**.
    - Khoảng cách lùi vào bên trong biên macro nhỏ nhất (`min(x1 - bx1, bx2 - x2, y1 - by1, by2 - y2)`) trên toàn bộ `75.792.909` hộp lỗi là **`9,040 µm`**. Điều này chứng minh mọi hộp lỗi không những nằm trọn trong 16 macro SRAM mà còn cách biên ngoài của từng macro ít nhất `9,040 µm` (không có hộp nào chạm hay tiệm cận ranh giới macro).
  - **Đối chiếu chi tiết các bảng số liệu:**
    - Đã đối chiếu tự động bằng Python toàn bộ **30 hàng của bảng phân bố theo luật** (dòng 804–834 của `/home/quanpham071204/soc-teleport/AI/T042-BAOCAO.md`) và **16 hàng của bảng phân bố theo từng macro SRAM** (dòng 840–856 của `/home/quanpham071204/soc-teleport/AI/T042-BAOCAO.md`) với kết quả đếm độc lập và `/home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-T042/magic-d-20261119/classification.json`: **khớp tuyệt đối 100% từng con số**.

---

## 3. Sai lệch, lỗi chặn và phần chưa kiểm

### 3.1. Sai lệch (`Discrepancies`)
- **Sai lệch số liệu trong mục Magic mới nhất của `/home/quanpham071204/soc-teleport/AI/T042-BAOCAO.md` (dòng 751–875):** **Không có (0 sai lệch).** Mọi con số về tổng hộp lỗi (`75.792.909`), số lỗi ngoài macro (`0` cả theo tâm lẫn theo trọn hộp), số lỗi cắt biên (`0`), phân bố 30 luật, phân bố 16 macro, kích thước file, thời gian `mtime`, SHA-256, mã thoát và thông số bộ nhớ (`MemAvailable` thấp nhất `54.760 KiB`, `SwapUsed` cao nhất `7.952.428 KiB`, `SwapFree` thấp nhất `8.824.788 KiB`) đều khớp chính xác với dữ liệu gốc.
- **Hai ghi nhận giải thích nhỏ (không phải lỗi của báo cáo):**
  1. Trong `/home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-T042/magic-d-20261119/run-result.json`, trường `elapsed_s = 6496.571` giây (~1 giờ 48 phút 16,571 giây) được đo bằng `time.monotonic()` trong WSL2, có độ lệch ~171,4 giây so với hiệu hai mốc đồng hồ thực UTC `finished_utc - started_utc = 6322.634` giây (~1 giờ 45 phút 22,634 giây). Báo cáo đã trích dẫn đúng cả `elapsed_s` của `run-result.json` lẫn khoảng thời gian ghi file báo cáo `6.310,351` giây sau khi Magic bắt đầu.
  2. Do `/home/quanpham071204/soc-teleport/AI/T042-BAOCAO.md` được cập nhật theo quy ước nối tiếp các mốc lịch sử ở cuối file, các đoạn tóm tắt cũ ở đầu file (dòng 6, 32, 49, 448, 476, 513, 595 viết ngày 2026-11-15 và 2026-11-18) vẫn giữ câu chữ tại thời điểm đó ("Magic ngoài macro trên chính GDS d chưa kiểm"), còn kết quả hoàn tất ngày 2026-11-19/2026-11-20 nằm ở mục cuối cùng (dòng 751–875). Mục cuối này đã nêu rõ tiêu chí (a) đạt DRC ngoài macro nhưng tổng thể T042 vẫn `KHÔNG ĐẠT` vì tiêu chí (e) (còn 351 chân slew ngoài ngoại lệ và 284 chân cap ở góc xấu nhất).

### 3.2. Lỗi chặn (`Blocking errors`)
- **Đối với đợt kiểm và thu kết quả Magic DRC trên GDS lượt d (`soc-25mhz-T042-d`):** **Không có (0 lỗi chặn).**
- **Đối với toàn bộ bài toán T042:** Như `/home/quanpham071204/soc-teleport/AI/T042-BAOCAO.md` đã ghi nhận trung thực, việc hoàn tất Magic DRC ngoài macro (0 lỗi) chỉ đóng phần kiểm tra còn thiếu của tiêu chí (a) trên GDS lượt d, không làm thay đổi kết luận tổng thể T042 là `KHÔNG ĐẠT` do tiêu chí (e) (slew/cap) chưa về 0.

### 3.3. Phần chưa kiểm (`Unverified items`)
1. Không chạy lại Magic và không gọi trực tiếp daemon Docker (tuân thủ yêu cầu đề bài và giới hạn môi trường sandbox không có binary `docker`); thông tin cấu hình và trạng thái container được kiểm qua các file `container-inspect-start.json`, `container-inspect-running.json`, `container-inspect-end.json`, `docker-ps-before.txt`, `docker-ps-after.txt`, `image-inspect.json` trong `/home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-T042/magic-d-20261119/`.
2. Ba file PDK nằm ngoài workspace (`/home/quanpham071204/m6-pdk/volare/sky130/versions/0fe599b2afb6708d281543108caf8310912f54af/sky130A/libs.tech/magic/sky130A.magicrc`, `/home/quanpham071204/m6-pdk/volare/sky130/versions/0fe599b2afb6708d281543108caf8310912f54af/sky130A/libs.tech/magic/sky130A.tech`, `/home/quanpham071204/m6-pdk/sky130A/libs.ref/sky130_sram_macros/lef/sky130_sram_2kbyte_1rw1r_32x512_8.lef`) nằm ngoài phạm vi đọc trực tiếp của sandbox; hash của chúng được kiểm qua `/home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-T042/magic-d-20261119/supporting-input-hashes.json` và `/home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-T042/magic-d-20261119/macro-outlines.json` (đã commit trước khi chạy ở `d535274d9cda7e0e5a8114f3a4e4f007f02aa9ba`), còn kích thước macro `683,1 × 416,54 µm` được đối chiếu khớp với `/home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-06L/magic-drc-in-out-macro.txt` và tọa độ `FIXED` trong `/home/quanpham071204/soc-teleport/SoC/openlane/soc/runs/soc-25mhz-T042-d/51-odb-cellfrequencytables/soc_top.def`.
3. Không đối chiếu bộ luật DRC xưởng riêng dành cho cấu trúc transistor/contact bên trong lõi OpenRAM SRAM (`75.792.909` hộp lỗi đều nằm sâu bên trong 16 macro SRAM với khoảng cách tối thiểu tới biên macro là `9,040 µm`).
4. Không kiểm lại các kết quả STA 9 góc, KLayout DRC, LVS, antenna hay mô phỏng RTL trong phạm vi rà soát chuyên biệt cho Magic DRC này.

MAGIC-REVIEW: PASS
