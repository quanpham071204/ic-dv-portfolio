## D S4: rm cho fcvt chuyển đổi chính xác (nghiên cứu xong 24/10/2026)
Báo cáo đầy đủ: https://claude.ai/artifact/RXHMVarSsx8YMkiyFL8zs1

**Lỗ hổng:** `fcvt.d.s`, `fcvt.d.w`, `fcvt.d.wu` luôn được test với rm=000, vì binutils (2.42) không cho viết rm cho các lệnh này. Rule `roundingmode_unaffected_rm_decode` trong `coverpoints/norm/Ssstrict.yaml` vẫn là `TODO`. Sweep `cp_Ftype` của Ssstrict để fmt/rs2 ngẫu nhiên, nên gần như không trúng.

**Không trùng PR đang mở:** #2619 thêm giá trị biên cho các chuyển đổi có làm tròn, và chỉ thêm edge `W_D` (không có frm) cho `fcvt.d.w/wu`. #2620 chỉ test frm dự trữ với `fadd.s`. Rủi ro: #2619 đổi header `testplans/D.csv`, nên phải rebase sau khi #2619 merge.

**Kế hoạch:**
- Phần A (suite D): `cp_frm=2` cho 3 lệnh. Testgen sinh `.insn 0x...` thay cho mnemonic. Coverage không cần sửa, vì disassembler SV đã in rm.
- Phần B (Ssstrict): sweep rm 0..7 cho 3 lệnh, cộng test rm=111 với frm=5/6/7. Rm=101/110 và dyn+frm dự trữ phải trap.

**Mutant Spike:** `d_s4/spike-ds4-mutants.patch` (Spike 2c300cd), chọn bằng `SPIKE_MUTANT=M1..M4`. Đã build và kiểm chứng trên cloud bằng 24 test nhỏ (`d_s4/minitest/`).
- M1: decoder chỉ nhận rm=000
- M2: không kiểm tra rm dự trữ
- M3: `fcvt.d.w` làm tròn qua single khi rm≠0
- M4: dyn bỏ qua frm dự trữ
- Dự đoán: suite hiện tại không bắt được mutant nào. Phần A bắt M1 và M3, Phần B bắt M2 và M4.

**Việc tiếp:**
- [ ] Đọc dòng D S4 trong #2644 để xác nhận
- [ ] Thử `fcvt.d.w fa0, a0, rtz` với assembler của GCC 16.1
- [ ] Build spike-mut, chạy minitest
- [ ] Đo kill matrix trước khi sửa (suite D với M1..M4)
- [ ] Làm Phần A, chạy Sail và Spike
- [ ] Làm Phần B
- [ ] Đo kill matrix sau khi sửa
- [ ] Mở PR
