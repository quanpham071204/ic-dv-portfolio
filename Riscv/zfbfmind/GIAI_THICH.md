# ZfbfminD: giải thích bản nháp (làm trên cloud, 24/10/2026)

> Lưu ý: file `0001-ZfbfminD.patch` đã được gỡ khỏi nhánh `main` (chứa email cá nhân trong phần tác giả). Bản gốc còn ở nhánh lưu trữ: [zfbfmind/0001-ZfbfminD.patch](https://github.com/quanpham071204/ic-dv-portfolio/blob/archive/dev-logs-20261201/Riscv/zfbfmind/0001-ZfbfminD.patch).

Bản nháp nằm trong `0001-ZfbfminD.patch` (cùng thư mục). Một commit trên nhánh `act4` (gốc `ac1923b`).

## 1. Vấn đề cần giải quyết

Khi core có cả D (FLEN=64) và Zfbfmin, một giá trị BF16 16-bit nằm trong thanh ghi f 64-bit. Spec (mục NaN-boxing, chương F/D) yêu cầu:

- **Ghi kết quả hẹp**: lệnh ghi BF16 vào `fd` phải đặt **48 bit trên [63:16] toàn 1**.
- **Đọc đầu vào hẹp** (lệnh không phải transfer, ví dụ `fcvt.s.bf16`): nếu [63:16] không toàn 1 thì coi đầu vào là **canonical NaN của BF16 (0x7FC0)**.
- **Lệnh transfer** (`fmv.x.h`, `fsh`): chỉ lấy 16 bit thấp, **bỏ qua** các bit trên, kể cả khi box sai.

Suite `Zfbfmin` hiện có chỉ test ở mức S_H (box 16 trong 32). Nó **không** bắt được một core chỉ box tới bit 31, hoặc chỉ kiểm tra [31:16] mà bỏ qua [63:32]. Đó là lỗ hổng "ZfbfminD (no testplan)" trong #2687 (Tier 2) và mục Zfbfmin #5 của #2644.

## 2. Thay đổi (chỉ 2 file viết tay, phần còn lại là file sinh tự động)

### `testplans/Zfbfmin.csv` (viết tay)
- Thêm cột `ExtraExtensions` sau `RV64` (xem `docs/DeveloperGuide.md`, dòng ~283).
- Thêm 6 dòng có `ExtraExtensions = D`, giống hệt cách `Zfhmin.csv` làm cho ZfhminD:

| Lệnh | Coverpoint | Ý nghĩa |
|---|---|---|
| `fcvt.bf16.s` | `cp_NaNBox_D_H` | kết quả BF16 phải box tới 64 bit |
| `flh` | `cp_NaNBox_D_H` | load 16 bit phải box tới 64 bit |
| `fmv.h.x` | `cp_NaNBox_D_H` | move int→f phải box tới 64 bit |
| `fcvt.s.bf16` | `cp_fs1_badNB_D_H` | đầu vào box sai → coi là canonical NaN |
| `fmv.x.h` | `cp_fs1_badNB_D_H` | transfer: bỏ qua bit trên |
| `fsh` | `cp_fs2_badNB_D_H` | transfer: bỏ qua bit trên |

Generator tự đặt tên suite là `ZfbfminD`, thêm `D` vào `REQUIRED_EXTENSIONS`, và bọc covergroup trong `` `ifdef D_SUPPORTED ``. Nên core không có D sẽ tự bỏ qua các test này.

### `coverpoints/norm/Zfbfmin.yaml` (viết tay)
Map các covergroup mới (`ZfbfminD_*_cg`) vào các normative rule đã có: `fp_nan_boxing`, `fp_transfer_instrs_narrow_transfer_in/out`, `fp_nontransfer_instrs_improper_nan_boxed_input`, `fmv-h-x_op`, `fmv-x-h_op`, `fcvt-bf16-s_op`, `fcvt-s-bf16_op`. Làm theo mẫu `coverpoints/norm/Zfhmin.yaml`.

### File sinh tự động (bằng `EXTENSIONS=Zfbfmin make tests`, không sửa tay)
- `coverpoints/unpriv/Zfbfmin_coverage.svh`, `Zfbfmin_coverage_init.svh`: 6 covergroup mới.
- `tests/rv64i/Zfbfmin/ZfbfminD-*.S` và `tests/rv32i/Zfbfmin/ZfbfminD-*.S`: 12 file test.

## 3. Đọc hiểu code generator (nên tự đọc kỹ)

- `generators/testgen/src/testgen/coverpoints/cp_fp_NaNBox.py`: với hậu tố `D_H` thì nạp sẵn vào `fd` giá trị box sai `0x0123456789ABCDEF`, rồi chạy lệnh. Nếu lệnh không ghi đủ 48 bit trên toàn 1 thì chữ ký 64-bit sẽ khác Sail → FAIL.
- `cp_fp_badNB.py`: với `D_H`, dùng 14 giá trị trong `FLOAT_EDGES.bad_NaN_double_half` (`generators/testgen/src/testgen/data/edges.py`, dòng ~419). Mỗi giá trị có 16 bit thấp hợp lệ nhưng phần trên **sai ở nhiều vị trí khác nhau**, ví dụ `0xFFFFFFFF0000_0000` (sai ở [31:16]) và `0x7FFFFFFFFFFF_3C00` (chỉ sai bit 63).
- Đọc thử `tests/rv64i/Zfbfmin/ZfbfminD-fcvt.s.bf16-00.S` để thấy macro `RVTEST_SIGUPD_F` kiểm cả giá trị lẫn `fflags`.

## 4. Kết quả chạy

| Config | Kết quả |
|---|---|
| `make sail-rv64-max EXTENSIONS=Zfbfmin` | 12/12 PASS |
| `make sail-rv32-max EXTENSIONS=Zfbfmin` | 12/12 PASS |
| `make spike-rv64-max EXTENSIONS=Zfbfmin` | 12/12 PASS |
| `make spike-rv32-max EXTENSIONS=Zfbfmin` | 12/12 PASS |
| `prek` (yaml, prettier, codespell...) | Passed |

Công cụ trên cloud: GCC 2026.08.27 prebuilt, Sail 0.16, Spike bản HEAD build từ source.

### Mutation test (chứng minh test có tác dụng)

Build một bản Spike có 2 lỗi cài sẵn (chỉ trên cloud, file sửa: `riscv/insns/fcvt_s_bf16.h`, `riscv/insns/fmv_h_x.h`):
- **M1** `fcvt.s.bf16` chỉ kiểm tra box ở bit [31:16], bỏ qua [63:32].
- **M2** `fmv.h.x` chỉ box tới bit 31, để [63:32] = 0.

Chạy `spike-rv64-max EXTENSIONS=Zfbfmin` bằng Spike lỗi:

| Test | Kết quả |
|---|---|
| 6 test `Zfbfmin-*` (suite cũ, S_H) | **đều PASS**, tức là không bắt được lỗi nào |
| `ZfbfminD-fcvt.s.bf16-00` | **FAIL** ở bin `b0x7fffffffffff3c00` (chỉ bit 63 sai box), mong đợi `0xffffffff7fc00000` |
| `ZfbfminD-fmv.h.x-00` | **FAIL** ở bin `NaNBox`, mong đợi `0xffffffffffff3fa6` |
| 4 test ZfbfminD còn lại | PASS (đúng, vì lỗi không nằm ở các lệnh đó) |

Đây là bằng chứng chính cho PR và cho report: suite mới bắt được lỗi NaN-boxing ở FLEN=64 mà suite cũ bỏ sót.

## 5. Ý tưởng mở rộng (để Wan tự làm, làm PR mạnh hơn)

Các bin `badNB` và giá trị `bad_NaN_double_half` được thiết kế cho **half (FP16)**, không phải BF16. Ví dụ `0x7E00` là qNaN của FP16, nhưng trong BF16 nó là một số thường rất lớn. Trong 14 giá trị, chỉ `0x7FFF` là NaN của BF16, và **không có giá trị nào là sNaN của BF16** (ví dụ `0x7F81`).

Vì sao quan trọng: với `fcvt.s.bf16`, nếu core bỏ qua kiểm tra box và dùng 16 bit thấp là sNaN BF16, nó sẽ bật cờ NV. Core đúng thì coi là canonical NaN (quiet) nên không bật NV. Thêm một giá trị box sai có 16 bit thấp là sNaN BF16 sẽ phân biệt được hai trường hợp này qua `fflags`. Lỗ hổng này có cả ở suite Zfbfmin (S_H) hiện tại.

Cách làm có thể: thêm biến thể `D_BF16` / `S_BF16` trong `cp_fp_badNB.py` và `edges.py`, cùng template covergroup tương ứng. Nên hỏi maintainer (jcarlin) trên issue trước khi làm.

## 6. Cách áp dụng patch trên máy (WSL)

```bash
cd ~/work/riscv-arch-test
git fetch origin act4 && git checkout -b zfbfmind origin/act4
git am /mnt/d/<đường dẫn tới>/0001-ZfbfminD.patch
EXTENSIONS=Zfbfmin make tests && git status   # không có thay đổi nào = file sinh khớp
EXTENSIONS=Zfbfmin make sail-rv64-max spike-rv64-max
```

Nếu `act4` đã đi tiếp và `git am` lỗi: sửa lại `testplans/Zfbfmin.csv` và `coverpoints/norm/Zfbfmin.yaml` bằng tay theo mục 2, rồi chạy `make tests`.

## 7. Trước khi mở PR
1. Comment nhận mục Zfbfmin #5 trên #2644 (chưa làm vì cloud không có quyền GitHub).
2. Fork `riscv-non-isa/riscv-arch-test` về `quanpham071204`, push nhánh `zfbfmind`, mở PR vào `act4`, ghi `Refs #2644`.
3. Mô tả PR ngắn gọn theo `AGENTS.md`.
