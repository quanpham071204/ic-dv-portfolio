# T052 — Báo cáo sàng lọc `agy3` (dừng tại `C600`)

- **Vai trò & nhánh:** `agy3`, worktree `/home/quanpham071204/soc-teleport-agy3`, nhánh `t052-agy3/20261127` tạo từ đúng `origin/t052-merged/20261127` (`006653d2a689c3c4d3611accfd2417361a3abfb6`).
- **Điều kiện đầu vào:** `/home/quanpham071204/soc-teleport-agy4/AI/T052-agy4-BAOCAO-v2.md` kết luận **`ĐỦ ĐIỀU KIỆN`** cho `agy3` chạy `BASE` (đối chiếu với [prediction.md](../SoC/reports/m6-l2/soc-T052/prediction.md) và [gates.json](../SoC/reports/m6-l2/soc-T052/gates.json)).
- **Kết luận chuỗi sàng lọc:** **`BASE` = `PASS` (`unknown = 0`), dừng ngay tại `C600` = `CANNOT-VERIFY` (`unknown = 23`, container `exit = 1` ở `SoC/openlane/soc/flow_t052.py:362`)** theo đúng quy tắc dừng ngay khi bất kỳ cổng nào khác `PASS`.
- **Ngân sách đã tiêu:** **`2` tag sàng lọc (`soc-T052-BASE`, `soc-T052-C600`), `0` full, `0` Magic**. Quỹ chung **`2 full + 1 Magic` còn nguyên vẹn**. Giữ nguyên nền `soc-25mhz-T042-d` (**`351` slew / `284` cap**, tiêu chí 10(e) chưa đạt).

---

## 1. Vòng đời tag, RAM đỉnh / OOM và trạng thái cổng `H1–H9`

Mọi container chạy tuần tự dưới `flock /home/quanpham071204/.openlane.lock`, giới hạn `40m` (`2400s`) mỗi tag, `--memory=8g --network=none --pull=never --read-only`, mount `:ro` `soc-25mhz-T042-d` vào `/work/openlane/soc/runs/soc-25mhz-T042-d:ro` và `/home/quanpham071204/m6-pdk:/pdk:ro`, `started.json`/`finished.json` ghi đầy đủ trước khi gọi `measure_t052.py`. Các tag chưa mở tuyệt đối không chạy và ghi `null — CHƯA KIỂM`.

| Pha | Tag / Container | Trạng thái (`verdict`) | `unknown` | Cổng `H1–H9` | `exit` | Thời gian (s) | `peak_rss_mb` / Container (MiB) | OOM / Timeout / C5 |
|---|---|---|---:|---|---:|---:|---:|---|
| `B0` (có sẵn) | — | `PASS` | `0` | `H8=PASS`; còn lại `CHUA-KIEM` | — | — | `null — CHƯA KIỂM` | — |
| `dry` (có sẵn) | `dry-T052` / `t052-merged-dry-T052` | `PASS` | `0` | `H1,H5,H8=PASS`; còn lại `CHUA-KIEM` | `0` | `67.825` | `1576.96` / `1576.96` | `false/false/false/false` |
| `BASE` | `soc-T052-BASE` / `agy3-soc-T052-BASE` | **`PASS`** | **`0`** | **`H1,H3,H8=PASS`**; `H2,H4,H5,H6,H7,H9=CHUA-KIEM` | `0` | `270.482` | `815.86` / `700.80` | `timed_out=false`, `oom_killed=false`, `kernel_oom=false`, `c5_stopped=false` |
| `C600` | `soc-T052-C600` / `agy3-soc-T052-C600` | **`CANNOT-VERIFY`** | **`23`** | **`H1,H3,H5,H6,H8=CANNOT-VERIFY`**; `H2,H4,H7,H9=CHUA-KIEM` | **`1`** | `4.750` | `null — CHƯA KIỂM` (dừng sau `4.75s`) | `timed_out=false`, `oom_killed=false`, `kernel_oom=false`, `c5_stopped=false` |
| `QS` | Chưa chạy | `null — CHƯA KIỂM` | `null` | `null — CHƯA KIỂM` | `null` | `null` | `null — CHƯA KIỂM` | `null — CHƯA KIỂM` |
| `QU` | Chưa chạy | `null — CHƯA KIỂM` | `null` | `null — CHƯA KIỂM` | `null` | `null` | `null — CHƯA KIỂM` | `null — CHƯA KIỂM` |
| `QC` | Chưa chạy | `null — CHƯA KIỂM` | `null` | `null — CHƯA KIỂM` | `null` | `null` | `null — CHƯA KIỂM` | `null — CHƯA KIỂM` |
| `G40` | Chưa chạy | `null — CHƯA KIỂM` | `null` | `null — CHƯA KIỂM` | `null` | `null` | `null — CHƯA KIỂM` | `null — CHƯA KIỂM` |
| `full1 / full2 / Magic` | Chưa mở (`0 full, 0 Magic`) | `null — CHƯA KIỂM` | `null` | `null — CHƯA KIỂM` | `null` | `null` | `null — CHƯA KIỂM` | `null — CHƯA KIỂM` |

- Giữ nguyên tài nguyên host trong lúc chạy: `BASE` lấy mẫu 70 lần (`min MemAvailable = 22.8057 GiB`, `max SwapUsed = 0.0 MiB`); `C600` lấy mẫu 1 lần (`min MemAvailable = 23.4796 GiB`, `max SwapUsed = 0.0 MiB`); cả 2 container đều `container_stopped = true` và `dmesg` không có dòng OOM mới.

---

## 2. Kết quả thực đo pha `BASE` (`PASS`, STA chỉ đọc)

- **Độ phủ và toàn vẹn (`BASE/measure.json` & `BASE/verdict.json`):** `d36_grt_corners = 3`, `d39_grt_corners = 3` (checkpoint `39-openroad-resizertimingpostgrt` tiền-`40` của `T042-d`), `d42_rcx_corners = 9` (SPEF `d52`), `clock_edges = 2` (`3001` clock sink mỗi góc gồm `g_cpu_sram.u_cpu_ram.g_bank[5].u_macro/clk0`), `coverage_missing = 0` (`160` chân port-1 `conb` miễn đúng quy tắc D2), `marker_hash_errors = 0`, `annotation_errors = 0` (`1059 = 160 constant-driver + 899 unconnected-dummy-output` trên toàn bộ 15 thư mục góc), `baseline_mutations = 0` (`63/63` khớp), `topology_spef_errors = 0` (`9/9` góc khớp: `34.996` net toàn chip / `34.484` net có dây trên `d42` ODB, `d51` ODB và `d52/{min,nom,max}.spef`).
- **Tái xác nhận điện `d42` 9 góc RCX (ngoài `208` ngoại lệ slew `addr0`/`wmask0`):** `max_ss_100C_1v60` = **`351` slew / `284` cap**, `nom_ss` = `247/229`, `min_ss` = `174/118`, `max_tt` = `10/283`, `nom_tt` = `2/228`, `min_tt` = `0/116`, `max_ff` = `0/282`, `nom_ff` = `0/226`, `min_ff` = `0/114` — tổng `|V| = 2664` bộ.
- **Số đo nền `bank[5]/clk0` (`g_cpu_sram.u_cpu_ram.g_bank[5].u_macro/clk0`) trên `d36` (3 góc GRT), `d39` (state đầu vào step `40`, 3 góc GRT), `d42` (9 góc RCX):**

| Giai đoạn / Góc | `bank5` rise / fall (ns) | Leaf max rise / fall (ns) | Skew rise / fall (ns) | `bank5_launch` min / max slack (ns) | `bank5_capture` min / max slack (ns) | Toàn chip setup / hold WS (ns) |
|---|---:|---:|---:|---:|---:|---:|
| `d36` `nom_ff_n40C_1v95` (GRT) | `1.6649 / 1.5495` | `1.8292 / 1.6999` | `0.3629 / 0.3106` | `20.5433 / 16.4063` | `0.5022 / 36.8441` | `15.4596 / 0.0398` |
| `d36` `nom_ss_100C_1v60` (GRT) | `4.2689 / 3.9928` | `4.6988 / 4.3571` | `0.9142 / 0.7726` | `21.4409 / 10.1099` | `1.7934 / 29.5566` | `7.4377 / 0.7067` |
| `d36` `nom_tt_025C_1v80` (GRT) | `2.4261 / 2.2428` | `2.6718 / 2.4531` | `0.5269 / 0.4400` | `20.7943 / 14.5715` | `0.8570 / 35.0183` | `13.0893 / 0.2135` |
| `d39` (tiền `d40`) `nom_ff` (GRT) | `1.6865 / 1.5690` | `1.8490 / 1.7208` | `0.3600 / 0.3094` | `20.5420 / 16.3837` | `0.4901 / 36.8845` | `15.4403 / 0.0522` |
| `d39` (tiền `d40`) `nom_ss` (GRT) | `4.3085 / 4.0196` | `4.7390 / 4.3825` | `0.9099 / 0.7662` | `21.3665 / 10.0920` | `1.7982 / 29.5378` | `7.3663 / 0.7408` |
| `d39` (tiền `d40`) `nom_tt` (GRT) | `2.4527 / 2.2641` | `2.6976 / 2.4724` | `0.5226 / 0.4334` | `20.7452 / 14.5473` | `0.8577 / 35.0066` | `13.0307 / 0.2300` |
| `d42` `max_ff_n40C_1v95` (RCX) | `2.2852 / 1.9954` | `2.5470 / 2.3234` | `0.5868 / 0.5414` | `20.4319 / 15.7694` | `0.5494 / 36.1940` | `14.4026 / 0.0304` |
| `d42` `max_ss_100C_1v60` (RCX) | `5.7504 / 4.9584` | `6.4611 / 5.5437` | `1.4683 / 1.1282` | `21.0472 / 8.5380` | `1.9975 / 28.0162` | `4.9921 / 0.6855` |
| `d42` `max_tt_025C_1v80` (RCX) | `3.3098 / 2.8407` | `3.7007 / 3.2448` | `0.8442 / 0.7138` | `20.5617 / 13.6917` | `0.9439 / 34.1281` | `11.6405 / 0.2073` |
| `d42` `min_ff_n40C_1v95` (RCX) | `2.0638 / 1.8069` | `2.2929 / 2.0557` | `0.5008 / 0.4329` | `20.4413 / 16.0155` | `0.5384 / 36.4496` | `14.8813 / 0.0513` |
| `d42` `min_ss_100C_1v60` (RCX) | `5.2489 / 4.6041` | `5.8686 / 5.1213` | `1.2562 / 0.9854` | `21.1283 / 9.0995` | `1.9806 / 28.5406` | `5.7848 / 0.7320` |
| `d42` `min_tt_025C_1v80` (RCX) | `3.0031 / 2.6092` | `3.3450 / 2.9338` | `0.7226 / 0.5937` | `20.6013 / 14.0143` | `0.9353 / 34.4517` | `12.1199 / 0.2315` |
| `d42` `nom_ff_n40C_1v95` (RCX) | `2.1821 / 1.8988` | `2.4333 / 2.1923` | `0.5536 / 0.4928` | `20.4275 / 15.8744` | `0.5425 / 36.3181` | `14.6316 / 0.0418` |
| `d42` `nom_ss_100C_1v60` (RCX) | `5.5213 / 4.7902` | `6.1973 / 5.3651` | `1.3791 / 1.0812` | `21.0711 / 8.7747` | `1.9997 / 28.2630` | `5.2882 / 0.7077` |
| `d42` `nom_tt_025C_1v80` (RCX) | `3.1672 / 2.7269` | `3.5393 / 3.1042` | `0.7932 / 0.6683` | `20.5726 / 13.8250` | `0.9418 / 34.2849` | `11.8342 / 0.2231` |

- Tham chiếu chiều dài guide GRT nền (`BASE` `CTS=1000`, `nom_ss_100C_1v60/fresh.guide`): `clknet_5_17_0_clk` = `1069.50 µm` (cả `d36` và `d39`); `21` net `g_cpu_sram.u_cpu_ram.rdata[*]` trong `manifest-324.json` = `1055.70–1373.10 µm` (`d36`) và `1069.50–1352.40 µm` (`d39`).

---

## 3. Nguyên nhân gốc pha `C600` dừng (`CANNOT-VERIFY`) & các pha sau chưa chạy

- **Lỗi thực tại `C600` (`SoC/reports/m6-l2/soc-T052/C600/container.log`):**
  Container `agy3-soc-T052-C600` (`37cc430d4753`) chạy `python3 /work/openlane/soc/flow_t052.py --phase C600 --plan /work/reports/m6-l2/soc-T052/plan.json --output /out`, ghi xong `/out/runtime-config.json` và `/out/initial-state.json`, rồi thoát ngay với `exit = 1` ở `SoC/openlane/soc/flow_t052.py:362` trước khi bước `OpenROAD.CTS` khởi chạy:
  `click.exceptions.BadParameter: Directory '/out/runtime' does not exist.`
- **Nguyên nhân sâu:** `flow_t052.py:362` (kế thừa từ `flow_t051.py:323`) truyền `--design-dir /out/runtime` vào `openlane.__main__.cli.main(...)`, nơi tùy chọn Click kiểm tra `exists=True` trước khi chạy flow, nhưng `flow_t052.py` không gọi `Path('/out/runtime').mkdir(parents=True, exist_ok=True)` trước dòng `362` (và script `AI/run_t051_sangloc_all.sh:1060` cũng chỉ `run_dir.mkdir()`). `dry-T052` dùng `dryrun_t052.py` còn `BASE` thoát sớm ở `run_baseline()` (`flow_t052.py:349`), nên `C600` là pha đầu tiên thực thi nhánh `flow_t052.py:362`.
- **Xử lý đúng quy tắc:** Vì `flow_t052.py` đã niêm phong trong `hashes.json` và `soc-T052-C600` là tag dùng một lần (cũng như `plan.json` không đăng ký nhánh dự phòng `CTS=1000`), giữ nguyên container dừng và bằng chứng `C600`, chấm `measure_t052.py --phase C600` (`CANNOT-VERIFY`, `unknown = 23`), **không tạo `SoC/reports/m6-l2/soc-T052/C600/runner-seal.json`**, **không dò CTS 700/800 hoặc CTS 1000**, và dừng chuỗi trước `QS`, `QU`, `QC`, `G40`.
- Số đo ứng viên `C600` của `clknet_5_17_0_clk`, toàn bộ số đo `QS`/`QU`/`QC`, và số đo `G40` cho `21` net `g_cpu_sram.u_cpu_ram.rdata[*]` cùng `clknet_5_17_0_clk` đều là **`null — CHƯA KIỂM`**.

---

## 4. Bảng Slew/Cap trước và sau theo nhóm, phần dư, cận trên bảo thủ và đề nghị `full1`

| Nhóm | Số root | Trước (`T042-d` `max_ss` S/C) | Sau `G40` GRT (S/C) | Phần dư thực (`model-324`) | Cận trên bảo thủ vs `60/60` (`H9`) / `150/150` (`H7`) / `25/25` (`10(e)`) |
|---|---:|---:|---:|---:|---|
| `data_long` | `250` | `296 / 229` | `null — CHƯA KIỂM` | `null — CHƯA KIỂM` | `null — CHƯA KIỂM` |
| `data_short` | `19` | `54 / 0` | `null — CHƯA KIỂM` | `null — CHƯA KIỂM` | `null — CHƯA KIỂM` |
| `macro_output` | `51` | `0 / 51` | `null — CHƯA KIỂM` | `null — CHƯA KIỂM` | `null — CHƯA KIỂM` |
| `clock` | `4` | `1 / 4` | `null — CHƯA KIỂM` | `null — CHƯA KIỂM` | `null — CHƯA KIỂM` |
| `collateral` (ngoài 324) | — | `0 / 0` | `null — CHƯA KIỂM` | `null — CHƯA KIỂM` | `null — CHƯA KIỂM` |
| **Tổng** | **`324`** | **`351 / 284`** | **`null — CHƯA KIỂM`** | **`null — CHƯA KIỂM`** | **`null — CHƯA KIỂM` (`BLOCKED_CHUA_KIEM`)** |

- **Đề nghị về `full1`:** **KHÔNG MỞ `full1`** (`BLOCKED_CHUA_KIEM`). Chưa có `C600`, `QS`, `QU`, `QC`, `G40` và `model-324.json`; cần một bản vá nhỏ cho vòng sau (`Path('/out/runtime').mkdir(parents=True, exist_ok=True)` trong `flow_t052.py` trước dòng `362` và/hoặc kiểm chứng thêm bằng `dry-T052`) trước khi mở chuỗi sàng lọc mới.

---

## 5. Lỗi đã gặp và cách xử lý

1. **`HOME` phiên `agy3` là `/home/quanpham071204/agy-home-3` (khác passwd home `/home/quanpham071204`):** Nếu dùng `~/.openlane.lock` hoặc mặc định `~/.gitconfig` sẽ khóa nhầm file và thiếu thông tin `git`. **Xử lý:** Khóa cứng `/home/quanpham071204/.openlane.lock` trong supervisor và truyền `-c include.path=/home/quanpham071204/.gitconfig` khi `commit`/`push`.
2. **Lỗi `runc` `EROFS` (`ExitCode: 128`, container `e6ca8f82935d`) ở lần thử mở `BASE` đầu tiên (`StartedAt: 0001-01-01T00:00:00Z`, `0` tiến trình chạy):** Bind-mount `/work:ro` khi chưa tồn tại thư mục con `SoC/openlane/soc/runs/soc-25mhz-T042-d` khiến `runc` không thể `mkdir` mountpoint trên hệ thống tệp `:ro`. **Xử lý:** Lưu hồ sơ lỗi vào scratch, xóa container chưa khởi chạy `e6ca8f82935d`, tạo thư mục rỗng gitignored `SoC/openlane/soc/runs/soc-25mhz-T042-d` trước khi mở container rồi `rmdir` sau khi dừng; `BASE` chạy lại sạch (`exit = 0`, `270.482s`).
3. **Container dev `aiotquantest-*` đang chạy sẵn trên máy:** Chỉ kiểm tra xung đột theo image OpenLane ghim, không dừng hay tác động container ngoài phạm vi.
4. **Lỗi `flow_t052.py:362` thiếu tạo `/out/runtime` ở `C600` (`37cc430d4753`, `exit = 1`):** Không sửa mã đã niêm phong hay chạy lại tag một lần; giữ nguyên container và log, chấm `measure_t052.py --phase C600` (`CANNOT-VERIFY`) và dừng chuỗi ngay lập tức.

---

## 6. Đã kiểm và Chưa kiểm

- **Đã kiểm:** Khớp chính xác `origin/t052-merged/20261127` (`006653d2a689c3c4d3611accfd2417361a3abfb6`); `16/16` hash trong `hashes.json` và `322/322` trong `input-hashes.json` bất biến; `dryrun_t052.py --self-test` (`16/16`), `measure_t052.py --self-test` (`38/38`), `measure_t052.py --verify-readonly` (`PASS`); vòng đời + STA chỉ đọc `BASE` (`soc-T052-BASE`, `exit=0`, `270.482s`, `peak_rss_mb=815.86`, `kernel_oom=false`, `verdict=PASS`, `unknown=0`, `annotation_errors=0`, `topology_spef_errors=0`, đủ số đo `bank[5]/clk0` 15 điểm); vòng đời + chẩn đoán dừng `C600` (`soc-T052-C600`, `exit=1`, `4.750s`, `kernel_oom=false`, `verdict=CANNOT-VERIFY`, `unknown=23`).
- **Chưa kiểm:** Toàn bộ kết quả CTS600 (`clknet_5_17_0_clk` sau GRT, `checkpoint36`, `sink-map`, `runner-seal.json`); toàn bộ pha `QS`, `QU`, `QC`, `G40` (`21` net `rdata[*]`, `clknet_5_17_0_clk`, `16` whitelist swaps + `3` delay cells); mô hình `model-324.json`, phần dư, cận trên `60/60`, và `full1`/`full2`/`Magic` (`0 full, 0 Magic`, tất cả là `null — CHƯA KIỂM`).

DONE-agy3
