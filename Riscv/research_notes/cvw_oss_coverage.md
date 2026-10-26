# Nghiên cứu: chạy ACT4 trên CVW bằng Verilator, và coverage bằng công cụ mã nguồn mở

Ngày: 24/10/2026. Dựa trên repo `riscv/riscv-arch-test` nhánh `act4` (commit ngày 24/10/2026), `openhwgroup/cvw` (commit a23c805, 22/10/2026) và changelog Verilator master.

## Kết luận ngắn

1. **Lớp 2 (chạy ACT4 trên CVW bằng Verilator) đã có sẵn trong ACT4.** Repo có config `config/cores/cvw/` (rv32i, rv32imc, rv32gc, rv64i, rv64gc), chạy bằng `wsim --sim verilator`, và CI của ACT4 chạy nó mỗi lần có PR. Wan vẫn nên tự chạy để học và để thử các test FP mình viết, nhưng nó **không còn là đóng góp mới**.
2. **Lớp 3 (backend coverage bằng Verilator) đã có người làm.** PR [#2483 "Add Verilator as a coverage simulator"](https://github.com/riscv/riscv-arch-test/pull/2483) của David Harris (người duy trì ACT/CVW) đã có script, report parser và tài liệu. Kết quả: 4946/4955 covergroup khớp với Questa. PR chưa được merge (cập nhật lần cuối 06/10/2026). **Không nên làm lại.**
3. **Cái Wan vẫn làm được và có giá trị:** (a) dùng CVW để chạy các test FP Wan viết (D S4) nhằm tìm bug RTL thật; (b) thử nghiệm và review PR #2483 trên máy mình, báo kết quả lên PR; (c) nếu muốn đào sâu: bài toán hiệu năng của coverage bằng Verilator (mục 4).

=> Đề xuất: **bỏ lớp 3 khỏi danh sách đóng góp chính**, đổi lớp 2 thành "kiểm chứng test FP của mình trên một core thật (CVW)". Phần chính vẫn là F S6 → ZfbfminD → D S4.

## 1. Cơ chế coverage của ACT4 (để hiểu vì sao Verilator làm được)

Coverage của ACT4 **không phải coverage của RTL**. Luồng như sau:

1. Sail chạy từng test và xuất trace; `sail_to_rvvi.py` đổi trace sang định dạng RVVI.
2. Một testbench SystemVerilog thuần (`framework/src/act/fcov/testbench.sv`, `rvviTrace.sv`, `riscv_arch_test.sv`) đọc file trace và đưa vào các `covergroup` trong `coverpoints/`.
3. Mỗi suite (I, F, D, ...) được biên dịch riêng với define `<SUITE>_COVERAGE`, rồi simulator xuất database (`.ucdb` của Questa, `.vdb` của VCS).
4. `coverreport.py` đọc database và tạo report/summary.

Code chọn simulator nằm ở: `framework/src/act/config.py` (enum `CoverageSimulator`), `build_plan.py::gen_coverage_tasks`, `coverreport.py`, và hai script `riscv-arch-test.do` (Questa), `riscv-arch-test-vcs.sh` (VCS).

Vì không cần DUT, chỉ cần simulator hỗ trợ đủ `covergroup`/`coverpoint`/`cross`/`bins`, nên Verilator làm được khi nó hỗ trợ covergroup.

## 2. Verilator hỗ trợ functional coverage tới đâu

| Phiên bản | Mốc |
|---|---|
| 5.050 (01/07/2026) | Lần đầu hỗ trợ thật `covergroup`, `coverpoint`, `bins` (#784, #7117, #7728) |
| 5.052 (05/09/2026) | Thêm nhiều tính năng covergroup. CI của ACT4 dùng bản này để chạy CVW |
| 5.053 devel (master) | Các fix PR #2483 cần: #8459, #8460, #8463, #8464 (đều của David Harris). Thêm `with` filter cho bins và cross, `iff`, `illegal_bins/ignore_bins` cho cross, `option.at_least` |
| master, 24/09/2026 | Hỗ trợ `option.weight` / `type_option.weight` (verilator#8472, đã merge) |

Ý nghĩa với Wan:
- Verilator 5.053 trên máy Wan (oss-cad-suite cài ngày 23/10) **có thể đã có đủ** các fix trên. Cần kiểm tra bằng `verilator --version` và ngày build.
- PR #2483 tự tính lại weight vì lúc viết Verilator chưa hỗ trợ. Giờ #8472 đã merge, nên phần workaround đó có thể bỏ. Jordan Carlin (maintainer) đã nói muốn dùng weight gốc của Verilator. Đây là một điểm review có ích Wan có thể nêu trên PR, kèm số liệu.

## 3. Chạy ACT4 trên CVW (các bước cho máy Wan, WSL2)

Chưa chạy thử trên máy thật; các bước lấy từ `.github/scripts/install-cvw.sh` của ACT4.

```bash
# 1. Lấy CVW đúng commit mà CI của ACT4 dùng
cd ~/work
git clone https://github.com/openhwfoundation/cvw.git
cd cvw && git checkout a23c80585e7229cf39b4d0db2973199ce8dd9b8f
git submodule update --init addins/verilog-ethernet
export WALLY=~/work/cvw
export PATH=$WALLY/bin:$PATH          # để có lệnh wsim

# 2. Build trước model Verilator của rv64gc (mất vài chục phút, tốn RAM)
make -j4 -C $WALLY/sim/verilator WALLYCONF=rv64gc TESTBENCH=testbench PARAM_ARGS="" DEFINE_ARGS="" BUILD_HASH=""

# 3. Chạy ACT4 trên CVW, chỉ F và D cho nhanh
cd ~/work/riscv-arch-test
make cvw-rv64gc EXTENSIONS=F,D
```

Lưu ý:
- CI dùng Verilator **5.052**. Nếu 5.053 lỗi khi build CVW, cài thêm 5.052 riêng.
- Nên dùng `-j4` thay vì `-j$(nproc)` để WSL không hết RAM khi biên dịch C++.
- Kết quả PASS/FAIL đọc từ dòng `RVCP-SUMMARY: TEST PASSED/FAILED` (xem `run_tests.py`).
- **CVW không hỗ trợ Zfbfmin**, nên suite ZfbfminD chỉ chạy được trên Sail và Spike. Test D S4 (rounding mode của `fcvt.d.*`) thì chạy được trên CVW, nên đây là nơi có khả năng tìm ra bug RTL thật.
- Khi một test FAIL trên CVW mà PASS trên Sail: chạy lại với `DEBUG=1` (dùng lệnh debug trong `run_cmd.txt`, cần Questa, nên trên máy Wan thì so sánh trace bằng tay với Sail). Sau đó kiểm tra lỗi nằm ở test hay ở RTL, rồi mới mở issue bên CVW.

## 4. Coverage bằng Verilator: thử PR #2483 và các việc còn mở

### Thử PR #2483 trên máy mình
```bash
cd ~/work/riscv-arch-test
git fetch origin pull/2483/head:verilator-coverage
git checkout verilator-coverage
make coverage COVERAGE_SIMULATOR=verilator EXTENSIONS=F,D
# Kết quả: work/<config>/reports/_overall_summary.txt
```
- **Chỉ chạy vài suite.** Chạy toàn bộ tốn khoảng 49 GB ổ đĩa và khoảng 330 phút CPU để biên dịch C++ (số liệu của David Harris trên máy 16 nhân). Máy 4 nhân của Wan sẽ chậm hơn nhiều.
- Có `ccache` thì lần sau nhanh hơn: `sudo apt install ccache`.
- Sau khi chạy được, comment lên PR: phiên bản Verilator, máy, số suite, thời gian, dung lượng, các covergroup lệch (nếu có). Đó là review thật, maintainer cần dữ liệu này.

### Việc còn mở (nếu muốn làm sâu hơn)
- **Hiệu năng:** David Harris đã thử dựng một model cho mỗi config thay vì một model cho mỗi suite: thời gian còn khoảng 12.5 phút, ổ đĩa còn 3.5 GB. Nhưng 19/249 suite cho kết quả khác, vì một số code kiểm tra suite nào đang được biên dịch. Muốn sửa phải đổi các kiểm tra đó sang phụ thuộc vào config. Việc này khó và có thể David đang làm, **phải hỏi trên PR trước**.
- **Backend xsim (Vivado), issue [#1054](https://github.com/riscv/riscv-arch-test/issues/1054):** maintainer nói hoan nghênh PR. Nhưng xsim chưa hỗ trợ đủ cú pháp coverpoint, nên giá trị thấp. Không khuyến nghị.
- **Upstream Verilator:** các cảnh báo `COVERIGN` còn lại trong issue [#2484](https://github.com/riscv/riscv-arch-test/issues/2484) (ví dụ array bins hơn 1000 giá trị). Đóng góp vào Verilator (C++) là điểm cộng lớn cho hồ sơ IC, nhưng đường cong học tập dốc.

## 5. Đề xuất cập nhật kế hoạch

| Lớp | Trước | Đề xuất mới |
|---|---|---|
| 1 | Test FP vào ACT4 (F S6, ZfbfminD, D S4) | Giữ nguyên, vẫn là phần chính |
| 2 | Chạy ACT4 trên CVW để tìm bug | Đổi thành: chạy test D S4 của mình trên CVW (rv64gc) so với Sail. Có bug thì báo bên CVW |
| 3 | Viết backend coverage Verilator | Bỏ. Thay bằng: thử và review PR #2483, báo số liệu trên máy laptop (tùy chọn) |

Nguồn:
- [riscv-arch-test PR #2483](https://github.com/riscv/riscv-arch-test/pull/2483), [issue #2484](https://github.com/riscv/riscv-arch-test/issues/2484), [issue #1054](https://github.com/riscv/riscv-arch-test/issues/1054), [PR #2693](https://github.com/riscv/riscv-arch-test/pull/2693)
- [verilator PR #8472 (weight)](https://github.com/verilator/verilator/pull/8472), [verilator #8450/#8452](https://github.com/verilator/verilator/pull/8452), changelog `Changes` của Verilator master
- Code trong repo ACT4: `Makefile`, `framework/src/act/build_plan.py`, `coverreport.py`, `config/cores/cvw/`, `.github/scripts/install-cvw.sh`
