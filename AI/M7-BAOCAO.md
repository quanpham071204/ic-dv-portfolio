# M7 — Báo cáo codexB

Ngày 2026-12-01; worktree `~/soc-teleport-m7`, nhánh
`m7-writeup/20261201`. Hoàn thiện phần viết, không commit.

File đổi/tạo:

- Tạo `README.md`: giới thiệu SoC/Riscv/CVA6, sáu highlights, tái lập,
  giới hạn, giấy phép và cách dùng AI.
- Sửa `SoC/README.md`: hình và ASCII, bảng tiêu chí 1–10, Level 1/2,
  tiến trình T040–T042-d, bảy Lessons, rút gọn hạn chế, dịch tiêu đề bảng
  FPGA sang tiếng Anh.
- Tạo `SoC/docs/architecture.svg`: SVG thuần viết tay, nền trắng.
- Thêm báo cáo này và ghi thêm `AI/NOTES.md`.
- Log và script kiểm link nằm trong `SoC/build/m7/` (bị Git ignore),
  không sửa mã nguồn kiểm thử của dự án.

Nguồn số đưa vào hai README và hình (không có phép đo EDA mới):

| Nhóm số | Nguồn |
|---|---|
| RAM mặc định 32/64 KB; base `0x0000_0000`, `0x1000_0000`, `0x4000_0000`, `0x4000_1000`; vùng NNA/UART 4 KB; irq[3], RV32IM, 8N1 | `SoC/SPEC.md` section 4; ASCII README có sẵn |
| Level 2 RAM 16/16 KB, mỗi RAM tám macro 2 KB; 25 MHz / 40 ns | SPEC v0.11 section 9–10 |
| Tiêu chí 1–9 và root highlights: 34/34, 322 layers; UVM 9/278/0, 100%, 99.34%/98.41%; formal ba task và bounded depth 80; 98.49%/10,000; 1,000/1,000 và 20 ảnh C; 33.59x/12.17x; các target | `SoC/README.md` trước sửa, bảng Results; formal scope theo `SoC/formal/README.md` và SPEC section 8/10. UVM lưu ở `SoC/reports/m6/uvm-rerun/`, formal ở `SoC/reports/rerun-2026-11-14/formal/` |
| Run 22: 50 MHz/nine corners, setup 0.2807 ns, hold 0.0613 ns, area 92327.3 µm², 16619 instances, 50.7 MHz ước từ slack; 3.707254 mW; FPGA NNA 965 LUT/699 FF | README có sẵn; `SoC/reports/m6/run-22/`, `SoC/reports/m6/power-22/`, `SoC/fpga/README.md` |
| Toàn bộ bảng T040→T042 a–d: slew/cap và setup/hold đến chín chữ số thập phân | `SoC/reports/m6-l2/soc-T042/README.md`; T040 đổi dấu phẩy thập phân sang dấu chấm, không đổi giá trị |
| d: 4.99 ns; c: 0.23 ns; giảm slew 69.29%, cap 49.29% | Làm tròn bảng nguồn; tính thật `(1143-351)/1143*100 = 69.29133858267717`, `(560-284)/560*100 = 49.28571428571429` |
| T042-d đạt (a)–(d) trong phạm vi công bố, 351 slew/284 cap còn lại; TT-only, năm rule SRAM loại trừ, 208 chân addr0/wmask0, 40 ps; antenna thiếu gate area, 125 **net trên B600** | SPEC v0.11 đầu file và section 10; `AI/T042-RASOAT-MAGIC.md`; `AI/T052-I5I7-DONG.md` phần đính chính. Không gọi 125 là phép đo mới trên T042-d |
| T043–T052 không tạo kết quả thay thế T042-d; đóng âm 2026-11-30 | `AI/T052-BAOCAO.md`, SPEC v0.11 |
| Lessons L08, L14–L15, L28, L54, L68, L77, L78 | Đọc các mục tương ứng trong `SoC/SO-TAY-HOC.md`; không sửa sổ |

Đối chiếu mô tả hai phần còn lại với `Riscv/TIEN_DO.md`,
`CVA6/TU_LIEU_PR3672.md`, `CVA6/study4/README.txt`,
`CVA6/study5/README.md`; không tuyên bố trạng thái PR upstream hiện tại.

Kiểm bằng lệnh thật, từ `SoC/` (Verilator 5.053, RISC-V GCC 16.1.0):

| Lệnh | Exit | Tóm tắt/log trong `SoC/build/m7/` |
|---|---:|---|
| `make check lint` | 0 | 34 dòng PASS C rồi `ALL PASS`; `PASS: 300/300 random cases matched (seed=1, valid=255, illegal=45, wrap=49).`; `PASS model-rv32: 0 undefined symbols`; hai `All checks passed.`; năm lời gọi lint kết thúc. `check-lint.log` |
| `make rtl-test` | 0 | `RESULT: PASS groups=8 layers_run=322 cycles=6096316`. `rtl-test.log` |
| `make soc-test` | 0 | `SUMMARY images=0..1 nna_bit_exact=2 c_images=1 label_correct=2`; `RESULT: PASS errors=0`. `soc-test.log` |
| `make spec-check` | 0 | `spec_check.py` và `exercise_check.py` đều `All checks passed.`. `spec-check.log` |
| XML parse theo đúng lệnh đề | 0 | `python3 -c "import xml.dom.minidom,sys; xml.dom.minidom.parse(sys.argv[1])" SoC/docs/architecture.svg` từ gốc repo |
| `python3 SoC/build/m7/check_links.py` | 0 | `README.md`: 15 link; `SoC/README.md`: 39 link; `RESULT: 54 relative links, 0 missing/outside worktree`. `links.log` |
| `git diff --check` | 0 | Không lỗi whitespace |

Script Python kiểm link ngắn dùng `re` lấy link Markdown/image,
`urlsplit` bỏ URL ngoài, `unquote` giải mã path, rồi `Path.resolve()`,
`is_relative_to(root)` và `exists()` cho từng đích, kể cả link chỉ có
fragment. Một phép đối chiếu bổ sung các fragment với heading Markdown
chuẩn hóa cục bộ không thấy fragment thiếu; chưa kiểm bằng GitHub renderer.

So với README: 34/34 C và 322 layers khớp. `soc-test` hiện tại cho
NNA 478343 cycles (khớp số local đã có); C 16560432 cycles và 34.62x
trên **một ảnh**, không phải trung bình 20 ảnh 16560556 cycles đã công bố.
Hand-optimised C hiện là 5718443 cycles / 11.95x trên một ảnh, khác số
GCC 13.2 5825509 cycles / 12.17x trên 20 ảnh. Sobel 44.56x và blur
42.78x khác 45.7x / 43.9x trong README. Giữ nguyên số lịch sử theo đề;
khác compiler và phạm vi mẫu, không dùng lượt ngắn này thay phép đo cũ.

Vướng mắc và xử lý: đề gọi tiêu chí ở section 11, nhưng SPEC thực tế đặt
chúng ở section 10; README dẫn section 10. Báo cáo T042 ban đầu còn thiếu
Magic, dùng SPEC v0.11 và rà Magic sau đó để ghi đúng (a). Báo cáo đóng
T052 có cách gọi 125 chân trên nền; dùng đính chính/SPEC mới hơn, chỉ ghi
125 net đã đo trên B600. Các đường dẫn hướng dẫn nhóm `AI/_nhom` và ổ D
không có trong môi trường này; không giao thêm agent hoặc CLI khác.
Không có lệnh bắt buộc nào bị thiếu công cụ, sandbox chặn hoặc thất bại.

`git status --short` cuối phiên:

```text
 M AI/NOTES.md
 M SoC/README.md
?? AI/M7-BAOCAO.md
?? README.md
?? SoC/docs/
```

CHƯA KIỂM: không chạy MNIST 100/1,000 ảnh, train, mutation, UVM, formal,
Yosys/soc-synth hoặc công cụ vật lý; không Docker/OpenLane/Vivado/Magic.
Không đo lại timing/power/DRC/LVS/antenna; chưa xem hình qua renderer
GitHub sáng/tối (đã có nền trắng rõ ràng và XML hợp lệ). Không kiểm link
ngoài Internet hoặc tình trạng PR hiện tại. Không commit/push. Không sửa
SPEC, RTL, firmware, test, gates, plan, reports hoặc sổ học.

DONE-codexB-M7
