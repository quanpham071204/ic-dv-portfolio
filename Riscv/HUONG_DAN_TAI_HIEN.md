# Hướng dẫn tái hiện trên WSL

> Lưu ý: file `0001-ZfbfminD.patch` đã được gỡ khỏi nhánh `main` (chứa email cá nhân trong phần tác giả). Bản gốc còn ở nhánh lưu trữ: [zfbfmind/0001-ZfbfminD.patch](https://github.com/quanpham071204/ic-dv-portfolio/blob/archive/dev-logs-20261201/Riscv/zfbfmind/0001-ZfbfminD.patch).

Cập nhật: 24/10/2026. Làm trong terminal Ubuntu (WSL) trên máy bạn. Mỗi bước có phần **Hiểu gì**: đọc kỹ phần này, vì đó là thứ người phỏng vấn sẽ hỏi.

Đường dẫn dùng chung:

```bash
SP=/mnt/d/Hoc/261/Self-Project     # thư mục chứa patch và ghi chú
ACT=~/work/riscv-arch-test         # repo ACT4 đã cài ở phase 0
```

(Mỗi lần mở terminal mới thì gõ lại 2 dòng này, hoặc thêm vào `~/.bashrc`.)

---

## Bước 0. Kiểm tra môi trường (5 phút)

```bash
dv                                  # bật venv
which spike sail_riscv_sim riscv64-unknown-elf-gcc
cd $ACT && git status               # phải sạch, đang ở nhánh act4
```

**Hiểu gì:** Sail là model chính thức viết từ spec. Nó sinh ra "chữ ký" (signature) mong đợi. Spike là simulator đóng vai DUT, và kết quả của nó được so với chữ ký đó.

---

## Bước 1. Đọc spec và code trước khi chạy (1 đến 2 giờ, quan trọng nhất)

1. Spec, mục NaN-boxing: https://docs.riscv.org/reference/isa/v20260120/unpriv/d-st-ext.html#nanboxing
2. Đọc `$SP/zfbfmind/GIAI_THICH.md`, mục 1 đến 3.
3. Mở các file trong repo:
   ```bash
   cd $ACT
   less testplans/Zfhmin.csv           # mẫu ZfhminD mà mình làm theo
   less testplans/Zfbfmin.csv
   less generators/testgen/src/testgen/coverpoints/cp_fp_NaNBox.py
   less generators/testgen/src/testgen/coverpoints/cp_fp_badNB.py
   ```

**Tự trả lời được thì mới qua bước sau:**
- Vì sao suite Zfbfmin cũ không bắt được lỗi box ở bit [63:32]?
- `cp_NaNBox_D_H` nạp giá trị gì vào `fd` trước khi chạy lệnh, và vì sao?
- Vì sao `fmv.x.h` phải bỏ qua bit trên, còn `fcvt.s.bf16` thì không?

---

## Bước 2. Áp patch ZfbfminD (10 phút)

```bash
cd $ACT
git fetch origin act4
git checkout -b zfbfmind origin/act4
git am $SP/zfbfmind/0001-ZfbfminD.patch
git show --stat                     # xem patch đổi những file nào
```

Nếu `git am` báo lỗi (do `act4` đã đi tiếp):
```bash
git am --abort
git checkout -b zfbfmind-base ac1923b && git am $SP/zfbfmind/0001-ZfbfminD.patch
```
Sau đó rebase lên act4. Hoặc **tốt hơn cho việc học**: tự sửa tay 2 file theo GIAI_THICH.md mục 2.

**Bài tập nên làm:** xóa patch đi (`git reset --hard origin/act4`) rồi **tự viết lại** 6 dòng CSV và phần YAML mà không nhìn patch. Sau đó so với patch bằng `git diff`.

---

## Bước 3. Sinh test và kiểm tra file sinh khớp (10 đến 20 phút)

```bash
EXTENSIONS=Zfbfmin make tests
git status                          # không có thay đổi = file sinh khớp với patch
ls tests/rv64i/Zfbfmin/ | grep ZfbfminD
less tests/rv64i/Zfbfmin/ZfbfminD-fcvt.s.bf16-00.S
```

**Hiểu gì:** chỉ có testplan CSV và YAML là viết tay. Covergroup (`coverpoints/unpriv/Zfbfmin_coverage.svh`) và file test `.S` do generator sinh. Không bao giờ sửa tay các file sinh ra. Trong file `.S`, tìm `RVTEST_SIGUPD_F` để thấy test kiểm cả giá trị lẫn `fflags`.

---

## Bước 4. Chạy trên Sail và Spike (khoảng 15 phút)

```bash
make sail-rv64-max  EXTENSIONS=Zfbfmin
make spike-rv64-max EXTENSIONS=Zfbfmin
make sail-rv32-max  EXTENSIONS=Zfbfmin
make spike-rv32-max EXTENSIONS=Zfbfmin
mise run prek                       # kiểm tra định dạng trước khi commit
```

Kết quả mong đợi: 12/12 PASS ở cả 4 cấu hình. Ghi số liệu và thời gian chạy vào `TIEN_DO.md`.

---

## Bước 5. Mutation test cho ZfbfminD (khoảng 1 giờ, phần lớn là chờ build)

Ý tưởng: build một bản Spike có lỗi cài sẵn, rồi xem test có FAIL không.

```bash
sudo apt install -y device-tree-compiler     # Spike cần dtc
cd ~/work
git clone https://github.com/riscv-software-src/riscv-isa-sim spike-mut
cd spike-mut
patch -p1 < $SP/zfbfmind/spike-mutants.diff  # sửa fcvt_s_bf16.h và fmv_h_x.h
git diff                                      # ĐỌC kỹ 2 chỗ sửa
mkdir build && cd build
../configure --prefix=$HOME/tools/spike-mut
make -j8 && make install
```

Chạy ACT4 với Spike lỗi. Đặt Spike lỗi lên đầu PATH để `make` dùng nó:
```bash
cd $ACT
PATH=$HOME/tools/spike-mut/bin:$PATH which spike    # phải ra spike-mut
PATH=$HOME/tools/spike-mut/bin:$PATH make spike-rv64-max EXTENSIONS=Zfbfmin
```
(Nếu `which` vẫn ra Spike cũ thì ACT4 đang lấy Spike theo đường dẫn khác. Tìm chỗ đó bằng `grep -rn spike config/` rồi sửa tạm.)

Kết quả mong đợi:

| Test | Spike lỗi |
|---|---|
| 6 test `Zfbfmin-*` cũ | PASS (bỏ sót lỗi) |
| `ZfbfminD-fcvt.s.bf16-00` | **FAIL** |
| `ZfbfminD-fmv.h.x-00` | **FAIL** |
| 4 test ZfbfminD còn lại | PASS |

**Hiểu gì:** đây là con số 0/2 so với 2/2 trong hồ sơ. Hãy tự giải thích được vì sao M1 chỉ bị bắt ở giá trị `0x7FFFFFFFFFFF3C00` (chỉ bit 63 sai).

**Bài tập nên làm:** tự nghĩ thêm một mutant thứ 3 (ví dụ `flh` chỉ box tới bit 31), sửa Spike, build lại, và xem test nào bắt được.

---

## Bước 6. D S4: minitest với 4 mutant (khoảng 1 giờ)

```bash
cd ~/work
git clone https://github.com/riscv-software-src/riscv-isa-sim spike-ds4
cd spike-ds4 && git checkout 2c300cd
git apply $SP/d_s4/spike-ds4-mutants.patch
mkdir build && cd build
../configure --prefix=$HOME/tools/spike-ds4
make -j8 && make install

cp -r $SP/d_s4/minitest ~/work/ds4-minitest
bash ~/work/ds4-minitest/run.sh $HOME/tools/spike-ds4/bin/spike
```

So bảng kết quả với `$SP/d_s4/minitest/results_cloud.txt`. Hai bảng phải giống hệt nhau.

Cách đọc bảng: mỗi cột là một mutant (`none` là Spike bình thường). `TRAP` nghĩa là lệnh bị coi là illegal, còn `WRONG` nghĩa là kết quả sai.

**Hiểu gì:** vì sao `fcvt.d.w` với giá trị 16777217 (= 2^24 + 1) lộ ra mutant M3? Gợi ý: số này không biểu diễn chính xác được bằng single.

Bước tiếp của D S4 (Phần A và Phần B) là việc mới, bạn tự làm theo kế hoạch trong `d_s4/TIEN_DO_snippet.md`.

---

## Bước 7. Vx.yaml (15 phút)

```bash
cd $ACT && git checkout act4
awk '/covergroup Vx16_vrgatherei16_vv_cg/,/endgroup/' coverpoints/unpriv/Vx16_coverage.svh \
  | grep -o "cr_[a-z0-9_]*" | sort -u              # phải thấy cr_vl_lmul_e16_sew16
grep -n "vrgatherei16_vv_cg/cr_vl_lmul" coverpoints/norm/Vx.yaml
```

Sau đó tự viết script quét mọi tham chiếu hỏng (xem `research_notes/act4_F_S6.md` mục 2). Chạy trên repo hiện tại phải ra đúng 3 dòng.

---

## Sau khi tái hiện xong

1. Ghi kết quả của **chính máy bạn** vào `TIEN_DO.md`, gồm số liệu và thời gian chạy.
2. Commit vào repo cá nhân.
3. Fork `riscv-arch-test`, push nhánh `zfbfmind`, mở PR vào `act4` với `Refs #2644`.

Khi kẹt ở bước nào, chụp lỗi gửi vào thread, mình sẽ hướng dẫn.
