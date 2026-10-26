# ACT4: cấu trúc framework và mục F S6 (#2644)

Nghiên cứu ngày 24/10/2026, trên nhánh `act4` commit `ac1923b`.

## 1. Kết luận nhanh

- **F S6 đã được sửa rồi.** Mục S6 trong báo cáo F của #2644 ghi "ZicsrF.yaml references nonexistent coverpoints" (trạng thái *todo*). Nhưng cùng lỗi đó cũng nằm trong mục **ZicsrF S1**, và PR **#2616** ("ZicsrF: fix rule mapping…", merge 29/09/2026) đã sửa xong. Bảng trong issue chưa được cập nhật.
- Đã kiểm tra: cả 18 tham chiếu trong `coverpoints/norm/ZicsrF.yaml` (15 cái tới `ZicsrF_cg`, 3 cái tới `F_fadd_s_cg` và `F_fdiv_s_cg`) đều có khai báo trong các file `.svh`.
- **Quét toàn repo** (tất cả `coverpoints/norm/*.yaml`) thì còn đúng 3 tham chiếu hỏng:

| File | Rule | Tham chiếu | Đánh giá |
|---|---|---|---|
| `Vx.yaml` | `vrgather_vrgatherei16_vl` | `Vx16_vrgatherei16_vv_cg/cr_vl_lmul_sew16` | **Lỗi thật.** Covergroup này chỉ có `cr_vl_lmul_e16_sew16` |
| `Sm.yaml` | `m_access_all_lower_priv_csrs` | `H_mcsr_cg/cp_hcsr_access` | Trỏ tới suite H chưa có trong repo. Có vẻ là chỗ giữ trước, nên để nguyên |
| `Sstc.yaml` | `stce_bit_exist` | `SstcH_vs_cg/cp_vs_stimecmp_accessible` | Như trên, thuộc phần H |

- Vì sao lỗi này lọt qua được: không có bước nào kiểm tra tham chiếu coverpoint trong `coverpoints/norm/`. `generators/ctp/generate_norm_table.py` chỉ kiểm tra **tên rule** có trong `norm-rules.json`. `generate_priv_testplans.py` có đọc và phân tích các tham chiếu (hàm `coverpoints_of`), nhưng không đối chiếu chúng với file `.svh`. Nó cũng không xét các suite unpriv như Vx.

## 2. Đề xuất PR khởi động (thay cho F S6)

**Bước 0. Comment trên #2644** (tiếng Anh, Wan tự viết), ý chính:
> F S6 appears resolved by #2616: every coverpoint referenced in `coverpoints/norm/ZicsrF.yaml` is declared at act4 `ac1923b`. While checking, I scanned all norm YAML files and found one dangling reference, `Vx16_vrgatherei16_vv_cg/cr_vl_lmul_sew16` in Vx.yaml (should be `cr_vl_lmul_e16_sew16`). I'd like to fix that and add a check so dangling references fail the CTP build. I'm also claiming Zfbfmin #5 (ZfbfminD) and D S4.

**PR 1 (rất nhỏ, làm ngay):** sửa 1 dòng trong `coverpoints/norm/Vx.yaml`:
```diff
-        "Vx16_vrgatherei16_vv_cg/cr_vl_lmul_sew16",
+        "Vx16_vrgatherei16_vv_cg/cr_vl_lmul_e16_sew16",
```
Lý do: với `vrgatherei16`, toán hạng chỉ số luôn là EEW=16, nên generator đặt tên cross có hậu tố `_e16`. Cần tự xác nhận bằng cách mở `coverpoints/unpriv/Vx16_coverage.svh`, tìm `covergroup Vx16_vrgatherei16_vv_cg` rồi đọc danh sách cross trong đó.

**PR 2 (phần đáng giá hơn, làm sau khi maintainer đồng ý):** thêm bước kiểm tra để lỗi kiểu S6 không xuất hiện lại.
- Chỗ nên sửa: `generators/ctp/generate_priv_testplans.py`. File này đã có sẵn `coverpoints_of()` (tách tham chiếu, hỗ trợ cả dạng `{A_cg,B_cg}/cp_{x,y}`) và `covergroup_suites()`.
- Logic: gom mọi covergroup và coverpoint từ `coverpoints/priv/*.svh` và `coverpoints/unpriv/*.svh`. Với mỗi cặp (covergroup, coverpoint) lấy từ YAML:
  - Covergroup không tồn tại: chỉ cảnh báo, vì có thể là suite chưa viết (như H).
  - Coverpoint không có trong covergroup đó: báo lỗi. Ngoại lệ là "tên họ" (family): tham chiếu `cp_x` được chấp nhận nếu có coverpoint bắt đầu bằng `cp_x_`. Repo đang dùng quy ước này, ví dụ `cp_trigger_reg` đại diện cho `cp_trigger_reg_mip_seip` và các coverpoint cùng họ.
  - Lưu ý: hiện script chỉ được gọi với `--coverage coverpoints/priv`. Muốn kiểm tra cả unpriv thì phải thêm thư mục, hoặc viết thành một script riêng chạy trong prek/CI.
- Hướng này hợp với PR #2824 ("CTP: fail loudly instead of working around problems") mà maintainer vừa merge.

Claude có viết thử một bản kiểm tra (khoảng 30 dòng, dùng lại `coverpoints_of`) để ra kết quả ở bảng trên. Bản đó chỉ dùng để đối chiếu. Wan nên tự viết bản của mình rồi so kết quả: chạy trên repo hiện tại phải ra đúng 3 dòng như bảng.

## 3. Cấu trúc ACT4 (tóm tắt)

**Ba package Python** trong một uv workspace:
- `framework/` (package `act`): build test, chạy reference model (Sail) để lấy signature, sinh ELF tự kiểm tra.
- `generators/testgen/` (`testgen`): sinh file assembly `.S`.
- `generators/coverage/` (`covergroupgen`): sinh covergroup SystemVerilog từ template.

**Luồng của test unpriv** (F, D, Zfh, Zfbfmin, Vx…):
1. `testplans/<Suite>.csv`: mỗi dòng là một lệnh, mỗi cột là một coverpoint (`cp_fs1_edges`, `cp_frm`, `cp_csr_fflags`…). Ô có thể chứa biến thể, ví dụ `vdoun` sinh ra `cp_csr_fflags_vdoun`.
2. Từ CSV, `covergroupgen` sinh `coverpoints/unpriv/<Suite>_coverage.svh`, với covergroup tên là `<Suite>_<lệnh>_cg`.
3. Cũng từ CSV, `testgen` tạo stimulus: mỗi tên coverpoint ứng với một generator đăng ký bằng `@add_coverpoint_generator("cp_…")` trong `generators/testgen/src/testgen/coverpoints/`.
4. `make tests` sinh `tests/` và các file coverpoint. Những file này được commit vào repo, và CI kiểm tra chúng khớp với generator. Không sửa tay các file sinh ra.

**Luồng của test priv** (ZicsrF, Sm, Interrupts…):
- Generator viết tay ở `generators/testgen/src/testgen/priv/extensions/<Suite>.py`.
- Coverage viết tay ở `coverpoints/priv/<Suite>_coverage.svh`.
- Testplan ở `testplans/priv/<Suite>.yaml`.

**Ánh xạ rule chuẩn sang coverpoint** (đây là chỗ có lỗi S6):
- `coverpoints/norm/<Suite>.yaml` liệt kê các mục, mỗi mục gồm `name`/`names` (tên rule trong ISA manual) và `coverpoint: ["<cg>/<cp>", ...]`.
- Các script trong `generators/ctp/` (gọi từ `docs/ctp/Makefile`) đọc file này để dựng bảng trong tài liệu CTP.

**Chạy:** `make tests`, `make <config>` (ví dụ `make sail-rv64-max EXTENSIONS=F`), `make coverage EXTENSIONS=<suite>` (cần Questa hoặc VCS).

**Trước khi commit:** chạy `mise run prek` (ruff, pyright, prettier, codespell…). PR nhắm vào nhánh `act4`, mô tả ngắn gọn. Xem thêm `AGENTS.md` trong repo.

## 4. Cách tự kiểm chứng (Wan chạy trên WSL)

```bash
cd ~/work/riscv-arch-test && git pull
awk '/covergroup Vx16_vrgatherei16_vv_cg/,/endgroup/' coverpoints/unpriv/Vx16_coverage.svh \
  | grep -E "^\s*cr_\w+\s*:" | grep -o "cr_[a-z0-9_]*"   # phải thấy cr_vl_lmul_e16_sew16
grep -n "vrgatherei16_vv_cg/cr_vl_lmul" coverpoints/norm/Vx.yaml
```

## 5. Đoạn dán vào TIEN_DO.md

```markdown
## Nghiên cứu ACT4 + F S6 (24/10/2026)
- F S6 ("ZicsrF.yaml references nonexistent coverpoints") **đã được sửa** bởi PR #2616 (merge 29/09). Đã kiểm tra trên act4 `ac1923b`: cả 18 tham chiếu trong `coverpoints/norm/ZicsrF.yaml` đều tồn tại. Bảng trong #2644 chưa cập nhật.
- Quét toàn bộ `coverpoints/norm/*.yaml`: còn 1 tham chiếu hỏng thật, `Vx16_vrgatherei16_vv_cg/cr_vl_lmul_sew16` trong `Vx.yaml` (đúng ra là `cr_vl_lmul_e16_sew16`). Hai tham chiếu tới suite H (`H_mcsr_cg`, `SstcH_vs_cg`) là chỗ giữ trước cho suite H sau này.
- Nguyên nhân gốc: CTP không kiểm tra tham chiếu coverpoint trong norm YAML với file `.svh`.
- Kế hoạch khởi động mới: (1) comment trên #2644 báo S6 đã xong và nhận 3 mục; (2) PR1 sửa 1 dòng trong Vx.yaml; (3) PR2 thêm bước kiểm tra tham chiếu coverpoint trong norm YAML (dựa trên `coverpoints_of()` trong `generators/ctp/generate_priv_testplans.py`).
- Ghi chú chi tiết: `research_notes/act4_F_S6.md`
```
