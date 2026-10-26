# D S4 — rounding mode cho `fcvt.d.*` (exact conversions)

Người viết: r-dS4 · Ngày: 2026-10-24 · ACT4 `act4` @ `70907fc67` (2026-10-24) · Sail 0.16 · Spike 1.1.1-dev (`2c300cd9`) · GCC 16.1.0 / binutils 2.47.20260726

## TL;DR

- **Yêu cầu gốc** (#2644, mục D, dòng S4): "fcvt.d.s/d.w/d.wu only run with rm=000 (roundingmode_unaffected_rm_decode); needs .insn; Sail support is a question" — status `todo`.
- **Thực chất**: rule `norm:roundingmode_unaffected_rm_decode` (f-st-ext.adoc) bắt implementation "treat the rm field as usual" với các lệnh exact. Từ đó có **2 nửa**:
  1. **Legal rm** (001–100, và 111 với frm 0–4) phải được chấp nhận và cho cùng kết quả → thuộc suite **D** (cp_frm_2 + cp_csr_frm). Đây là phần "needs .insn".
  2. **Reserved rm** (101, 110; 111 khi frm=5–7) → thuộc suite **Ssstrict** (`coverpoints/norm/Ssstrict.yaml:43-47` đang là `TODO`).
- **Đã kiểm chứng**: binutils 2.47 **từ chối** `fcvt.d.s fa0, fa1, rtz` (illegal operands), objdump hiện rm≠000 là `.insn`. `.insn` thì assemble được.
- **Đã kiểm chứng**: Sail 0.16 và Spike **giống hệt nhau** trên 105 case (7 lệnh × 15 tổ hợp rm/frm): legal rm cho cùng kết quả, fflags=0; reserved rm (kể cả 111+frm 5–7) đều trap illegal-instruction (mcause=2), mtval giống nhau. → "Sail support is a question" đã có câu trả lời: **Sail hỗ trợ**. Không tìm thấy bug Spike/Sail.
- **PR #2619** (OPEN, `mergeable_state=dirty`) **không** phủ D S4: `fcvt.d.w/wu` chỉ thêm `cp_rs1_cvt_edges_W_D` (không frm), `fcvt.d.s` không đổi. Nhưng #2619 sửa **cùng dòng** của `testplans/D.csv` (thêm cột) → chắc chắn conflict.
- **Cảnh báo quan trọng**: #2687 (Test Plan Review, rev 7) ghi rõ đã **loại** các mục "rm=000-only for exact conversions (D fcvt.d.s/d.w/d.wu…)" vì "not significant", nhưng lại liệt kê Ssstrict mục 3 "Reserved rounding modes only partly swept (DYN with frm 5–7, rm-insensitive conversions)". → Maintainer có thể coi nửa (1) là giá trị thấp; nửa (2) mới được coi là gap thật.
- **Prototype đã chạy** trong worktree riêng: sửa 3 dòng D.csv + formatter emit `.insn` → sinh 33 testcase mới/XLEN, không file test nào khác thay đổi. Kết quả chạy Spike/mutant: xem §6.3.

---

## 1. Yêu cầu gốc trong #2644

Issue #2644 "Critical Review Report for ACT" (davidharrishmc, OPEN). Mục "## D — 2026-09-28 (act4 d40cf3db2, static)":

| # | Finding | Status |
|---|---|---|
| S4 | fcvt.d.s/d.w/d.wu only run with rm=000 (roundingmode_unaffected_rm_decode); needs .insn; Sail support is a question | todo |

Các dòng cùng họ (cùng vấn đề, suite khác):

| Suite | Trích nguyên văn | Status |
|---|---|---|
| Zfhmin/ZfhminD #2 | "fcvt.s.h / fcvt.d.h rm field always 000 (binutils); rm-decode rule unmapped (same as D S4)" | todo |
| Zfbfmin #6 | "fcvt.s.bf16 rm field always 000 (binutils encoding); same as D-S4 / Zfhmin S2" | todo |

Phân biệt với **F S4** ("int→float rounding modes barely distinguished (no ties)" → PR #2619) — khác hoàn toàn, F S4 là về lệnh inexact.

#2687 (Test Plan Review, rev 9, 2026-10-19):
- Change log rev 7: "Left out as not significant: rm=000-only items for exact conversions (D fcvt.d.s/d.w/d.wu, Zfh fcvt.s.h, ZfhD fcvt.d.h), because rm cannot change an exact result."
- Hàng 91–92 SsstrictS/U, mục 3: "Reserved rounding modes only partly swept (DYN with frm 5–7, rm-insensitive conversions)". Không có PR.

## 2. Spec

Nguồn: `riscv/riscv-isa-manual` `src/unpriv/f-st-ext.adoc`, `d-st-ext.adoc` (commit gần nhất của f-st-ext: `d8a0c13888`, 2026-10-08), tương ứng §20.1.2 và §21.1.5 trên https://docs.riscv.org/reference/isa/v20260120/unpriv/.

### 2.1 Các rule liên quan (nguyên văn)

- `norm:roundingmode_rsv` (f-st-ext.adoc:78-79): "The behavior of floating-point instructions that depend on rounding mode when executed with a reserved rounding mode is _reserved_, including both static reserved rounding modes (101–110) and dynamic reserved rounding modes (101–111)."
- `norm:roundingmode_unaffected_rm_decode` (f-st-ext.adoc:79-81): "Some instructions, including widening conversions, have the _rm_ field but are nevertheless mathematically unaffected by the rounding mode; software should set their _rm_ field to RNE (000) but implementations must treat the _rm_ field as usual (in particular, with regard to decoding legal vs. reserved encodings)."
- Bảng rounding mode (f-st-ext.adoc:84-96): 101, 110 "Reserved for future use."; 111 "In instruction's _rm_ field, selects dynamic rounding mode; In Rounding Mode register, _reserved_."
- NOTE (f-st-ext.adoc:106-112): trước đây reserved dynamic rm bắt buộc illegal-instruction, nay "weakened to reserved … Raising an illegal-instruction exception is a valid behavior".
- `norm:fcvt_float_rounding` (d-st-ext.adoc:161-162): "fcvt.s.d rounds according to the _rm_ field; fcvt.d.s will never round".
- d-st-ext.adoc:146-148 (không có tag norm riêng, nằm sau `fcvt_int_double_valid_input`): "Note that fcvt.d.w and fcvt.d.wu always produce an exact result and are unaffected by rounding mode."

### 2.2 Bảng lệnh

| Lệnh | funct7 | rs2 | Exact? | rm ảnh hưởng kết quả? | Ở testplan hiện tại |
|---|---|---|---|---|---|
| fcvt.d.s | 0100001 | 00000 | exact (luôn) | không | D, rm=000 only |
| fcvt.d.w | 1101001 | 00000 | exact | không | D, rm=000 only |
| fcvt.d.wu | 1101001 | 00001 | exact | không | D, rm=000 only |
| fcvt.d.l | 1101001 | 00010 | inexact (>53 bit) | có | D, cp_frm_2 + cp_csr_frm |
| fcvt.d.lu | 1101001 | 00011 | inexact | có | D, cp_frm_2 + cp_csr_frm |
| fcvt.d.h | 0100001 | 00010 | exact | không | ZfhminD, rm=000 only |
| fcvt.s.h | 0100000 | 00010 | exact | không | Zfhmin, rm=000 only |
| fcvt.s.bf16 | 0100000 | 00110 | exact | không | Zfbfmin, rm=000 only |
| fcvt.d.q | 0100001 | 00011 | inexact | có | (Q: không có suite) |
| fcvt.q.{s,d,h,w,wu,l,lu} | 0100011/1101011 | … | exact | không | (Q: không có suite; GCC 16 `-march=..._q` báo "extension 'q' is unsupported") |
| Ngược chiều: fcvt.s.d, fcvt.w/wu/l/lu.d | — | — | inexact | có | D, đã có cp_frm_2/cp_csr_frm |

### 2.3 Kết luận spec (suy luận có dẫn chứng)

- Encoding với rm ∈ {001,010,011,100,111(frm∈0..4)} cho lệnh exact là **legal**; spec chỉ khuyên software dùng 000 ("should"), còn implementation "must treat the rm field as usual". → Một DUT trap khi rm≠000 là **sai spec**, test cho rm legal **không thể** fail trên DUT đúng.
- rm 101/110 (static) và 111+frm 5–7: behavior **reserved**. Trap illegal là hợp lệ nhưng không bắt buộc trong suite thường. Chỉ dưới **Ssstrict** ("attempts to execute unimplemented opcodes or reserved encodings raise an illegal instruction exception", `coverpoints/norm/Ssstrict.yaml:21-24`) thì mới được kỳ vọng trap.
- **Điểm chưa rõ**: 111 + frm reserved là "reserved encoding" hay "reserved state"? #2644 mục ZicsrF viết "Reserved dynamic rm with DYN is now *reserved* in the spec … so no suite may test it", trong khi TODO ở `Ssstrict.yaml:46` và #2687 hàng 91–92 lại đòi sweep "111 with reserved frm". Header của `Ssstrict.yaml:5-8` loại trừ "Reserved encodings whose legality depends on system state". → Cần hỏi maintainer (xem §8).

## 3. Assembler và `.insn` (đã kiểm chứng)

Toolchain: `riscv64-unknown-elf-gcc (g6afcc4f6d) 16.1.0`, `GNU assembler (GNU Binutils) 2.47.20260726`.

### 3.1 Mnemonic có rm → lỗi

`scratchpad/r-dS4/asm/t1b.S`, `-march=rv64gc_zfh_zfbfmin`:
```
t1b.S:3: Error: illegal operands `fcvt.d.s fa0,fa1,rne'
t1b.S:4: Error: illegal operands `fcvt.d.s fa0,fa1,rtz'
...
t1b.S:8: Error: illegal operands `fcvt.d.s fa0,fa1,dyn'
t1b.S:9: Error: illegal operands `fcvt.d.w fa0,a1,rtz'
t1b.S:10: Error: illegal operands `fcvt.d.w fa0,a1,dyn'
t1b.S:11: Error: illegal operands `fcvt.d.wu fa0,a1,rmm'
t1b.S:12: Error: illegal operands `fcvt.s.h fa0,fa1,rtz'
t1b.S:13: Error: illegal operands `fcvt.d.h fa0,fa1,rup'
t1b.S:14: Error: illegal operands `fcvt.s.bf16 fa0,fa1,rtz'
```
Kể cả `rne` tường minh cũng bị từ chối. → Nguyên nhân gốc của "rm=000 only" là **assembler**, không phải spec.

### 3.2 `.insn` → OK; objdump không nhận ra rm≠000

```
.insn r OP_FP, 0, 0x21, fa0, fa1, f0     ->  42058553  fcvt.d.s fa0,fa1
.insn r OP_FP, 1, 0x21, fa0, fa1, f0     ->  42059553  .insn 4, 0x42059553
.insn r OP_FP, 5, 0x21, fa0, fa1, f0     ->  4205d553  .insn 4, 0x4205d553
.insn r OP_FP, 1, 0x69, fa0, a1, x0      ->  d2059553  (fcvt.d.w rtz)
.insn r OP_FP, 7, 0x69, fa0, a1, x1      ->  d215f553  (fcvt.d.wu dyn)
.insn r OP_FP, 3, 0x21, fa0, fa1, f2     ->  4225b553  (fcvt.d.h rup)
.insn r OP_FP, 4, 0x20, fa0, fa1, f2     ->  4025c553  (fcvt.s.h rmm)
.insn r OP_FP, 1, 0x20, fa0, fa1, f6     ->  40659553  (fcvt.s.bf16 rtz)
.insn 4, 0x42058553                      ->  fcvt.d.s fa0,fa1
```
→ binutils opcode mask cho các lệnh này **bao gồm cả trường rm** (disassembler chỉ nhận ra rm=000). Đây chính là kiểu bug mà D S4 bắt được ở hardware: một decoder sinh từ bảng mask kiểu binutils sẽ trap khi rm≠000.

Công thức encode (dùng trong prototype):
```
word = funct7<<25 | rs2<<20 | rs1<<15 | rm<<12 | rd<<7 | 0b1010011
```

### 3.3 Clang (chưa kiểm chứng)

- Repo có config `config/sail/sail-rv64-max-clang`, `sail-rv32-max-clang` (`test_config.yaml:2 compiler_exe: clang`) và chạy trong CI (`config/sail/ci.yaml`). Clang không có trên máy này.
- Tiền lệ đã chạy được qua clang CI: `.insn 0x81a98063` (`tests/rv64i/I/I-beq-00.S:8112`, sinh từ `generators/testgen/src/testgen/coverpoints/cp_imm_edges_branch.py:98`). Dạng `.insn 4, 0x…` chỉ có trong script priv (`generators/testgen/scripts/priv/_raw_encoding.py:157`), không thấy trong `tests/`.
- **Khuyến nghị**: dùng dạng `.insn 0x{word:08x}` (giống I suite) để chắc chắn tương thích clang. Prototype ở §6 dùng `.insn 4, 0x…` — nên đổi khi làm PR thật.

## 4. Hiện trạng repo (`70907fc67`)

### 4.1 Vì sao chỉ có rm=000

| Tầng | Bằng chứng | Kết luận |
|---|---|---|
| Testplan | `testplans/D.csv:6-8`: `fcvt.d.s`, `fcvt.d.w`, `fcvt.d.wu` để trống cột `cp_frm` và `cp_csr_frm`; so với `fcvt.d.l` (`D.csv:4`) có `2` và `x` | Không có coverpoint frm cho lệnh exact |
| Covergroup | `coverpoints/unpriv/D_coverage.svh:334` `D_fcvt_d_s_cg`, `:436` `D_fcvt_d_w_cg`, `:489` `D_fcvt_d_wu_cg` không có `cp_frm_2`/`cp_csr_frm` (file autogenerated từ CSV bởi covergroupgen) | |
| Generator | `generators/testgen/src/testgen/coverpoints/cp_frm.py:23` sweep `("dyn","rdn","rmm","rne","rtz","rup")`; `cp_csr_frm.py:28` sweep frm 0–4 với rm=dyn | Generator sẵn có, chỉ không được gọi |
| Formatter | `formatters/types/fi_type.py:23,29` và `x2f_type.py:23,29`: `f"{instr_name} f{fd}, f{fs1}{frm}"` → mnemonic + `, rtz` | Nếu bật cột thì assembler sẽ lỗi (§3.1) |
| Assembler | §3.1 | Gốc rễ |

### 4.2 Coverage side đã sẵn sàng

- `framework/src/act/fcov/riscv_arch_test.sv:42`: disassembly dùng cho coverage là `disassemble()` trong SV, không phải của simulator.
- `framework/src/act/fcov/disassemble.svh:433-435`: `FCVT_D_S/D_W/D_WU` luôn in `get_frm_string(frm)` làm operand thứ 3 → `ins.ops[2]` có rm.
- `framework/src/act/fcov/coverage/RISCV_imported_decode_pkg.svh:236-237`: pattern decode `FCVT_D_S = 32'b010000100000?????????????1010011` → không phụ thuộc rm.
- `RISCV_disassemble_helpers.svh:221-233`: rm 101/110 → chuỗi `rm5`/`rm6`; `RISCV_coverage_common.svh:441-450` `get_frm()` map chuỗi lạ về `dyn` (default). Không gây sai vì các coverpoint có `iff (ins.trap == 0)`, nhưng là điểm cần nhớ (một DUT không trap ở rm=101 sẽ được tính là bin `dyn`!).

### 4.3 Norm mapping hiện có

- `coverpoints/norm/Ssstrict.yaml:39-47`: `roundingmode_unaffected_rm_decode` → `"TODO: sweep reserved rm values (101, 110, and 111 with reserved frm) on widening conversions such as fcvt.d.s, fcvt.s.h, and fcvt.d.w"`.
- `coverpoints/norm/D.yaml:53-59` `fcvt_round`: comment "Representative: fcvt.d.w and fcvt.d.wu are exact and never round" → chỉ map `fcvt.d.l/lu`.
- `D.yaml:197-203` `fcvt_float_rounding`: `D_fcvt_d_s_cg/{cp_fs1_edges, cp_csr_fflags_v}` → "never round" chỉ được kiểm ở rm=000.
- Rule `roundingmode_unaffected_rm_decode` **không xuất hiện** trong D.yaml, F.yaml, Zfhmin.yaml, Zfbfmin.yaml (grep cả repo chỉ thấy Ssstrict.yaml:43).

### 4.4 Ssstrict hiện tại phủ được gì

- `coverpoints/general/RISCV_coverage_instr.svh:100`: `Ftype : coverpoint {insn[14:12], insn[31:27]}` cho OP-FP — funct3 × funct5, không quan tâm fmt/rs2.
- `generators/testgen/src/testgen/priv/extensions/Ssstrict.py:391`: `RawSweep("cp_Ftype", "EEEEERRRRRRRRRRRREEERRRRR1010011")` → với funct5=01000, rm=101, fmt (2 bit) và rs2 (5 bit) là **random**. Xác suất trúng đúng fcvt.d.s ≈ 1/128 mỗi bin → không hệ thống.
- `cp_fcvtff` (`Ssstrict.py:398`, `RISCV_coverage_instr.svh:122`) quét `insn[24:22]` với rm=000 cố định → không đụng rm.
- Không chỗ nào trong Ssstrict ghi `frm` (grep `frm` trong `Ssstrict.py` chỉ thấy `cp_cvtmodwdfrm`).
- `_emit_raw_words(..., setup=...)` (`Ssstrict.py:176-188`) đã có hook `setup` → có thể dùng để `fsrmi 5/6/7` trước sweep nếu maintainer đồng ý test 111+frm reserved.

### 4.5 Tiền lệ `.insn` trong generator

| File | Dạng |
|---|---|
| `coverpoints/cp_imm_edges_branch.py:98,116` | `.insn {encode_branch(...):#x}` + hàm encode cục bộ |
| `coverpoints/cp_imm_edges_jal.py:115-125` | `.insn 0xB101` |
| `coverpoints/special/cp_custom_fence_i.py:24-29,72` | `encode_fence_i()` + `.insn {enc:#010x}` |
| `priv/extensions/sv/ExceptionsSvCommon.py:27-29` | `.insn i 0x13, 0, …` (dạng symbolic) |
| `scripts/priv/_raw_encoding.py:157` | `.insn 4, 0x{encoded:08x}` |
| Ssstrict | `.word 0b…` |

→ Chưa có tiền lệ `.insn` cho **FP** trong unpriv suite. Mẫu gần nhất để làm theo: `cp_imm_edges_branch.py` (dict + hàm encode + comment mnemonic).

## 5. Chồng lấn với PR khác

| PR | Tiêu đề | Trạng thái (2026-10-24) | Chồng lấn với D S4 |
|---|---|---|---|
| #2619 | FP conversions: add rounding-mode, saturation and boundary edges | OPEN, tạo 2026-09-29, head `f3ed2dd2`, cập nhật 2026-10-22, `mergeable_state=dirty`, 115 file (+27767/−3764) | **Không phủ** nội dung, nhưng **conflict file** |
| #2620 | ZicsrF: tininess, frm-reserved and FMA special cases under every static rounding mode | OPEN, head `70de6bb1`, cập nhật 2026-10-04, `blocked` | Không (chỉ ZicsrF; không có fcvt.d.s/w/wu) |
| #2302 | ZicsrF: static rounding modes with frm set to a reserved value | MERGED 2026-09-10 | Không (dùng fadd) |
| #2826 | Ssstrict: accept 16- or 32-bit xtval … | OPEN | Có thể conflict nếu sửa `Ssstrict.py` |
| #2960 | Merge Ssstrict suites | MERGED 2026-10-23 | Nền mới của Ssstrict; làm trên đó |
| #581 | [ACT]fix fcvt_d_s testcases | MERGED 2024-12 (framework cũ) | Không (NaN-box input) |

Chi tiết #2619 (đọc từ `gh api repos/riscv/riscv-arch-test/pulls/2619/files`; `gh pr diff` bị lỗi stream do diff quá lớn):
- `testplans/D.csv`: thêm cột `cp_rs1_cvt_edges`, `cp_rs1_fp_edges`, `cp_fs1_cvt_edges` vào header → **mọi dòng** đổi. `fcvt.d.w/wu` được `W_D` (không frm); `fcvt.d.s` chỉ dịch cột, **không** thêm frm.
- Template mới `cp_rs1_cvt_edges_W_D.sv`: chỉ 2 bin INT32_MIN/MAX, không cross frm.
- `cp_cvt_edges.py`: `STATIC_FRM_MODES` chỉ áp cho key bắt đầu `frm_`; exact cases dùng `frm=None`.
- Zfhmin/Zfbfmin: `fcvt.s.h`, `fcvt.d.h`, `fcvt.s.bf16` chỉ dịch cột, không frm.
- Comment trên PR: chỉ 3 comment Copilot "unable to review … quota limit". Không có thảo luận về rm của lệnh exact.

→ **Phần D S4 còn trống hoàn toàn.** Kế hoạch: làm PR trên `act4` hiện tại nhưng chuẩn bị rebase sau #2619 (hoặc stack lên #2619 như David làm với #2620/#2616). Khối lượng conflict nhỏ (3 dòng CSV + regenerate).

## 6. Thí nghiệm trên Spike / Sail

### 6.1 Test bare-metal tự viết (đã kiểm chứng)

Files: `scratchpad/r-dS4/sim/{gen.py,link.ld,t_rm.S,t_rm2.S,parse.py}`. 7 lệnh × (rm 0..6 với frm=0, rm=7 với frm 0..7) = 105 case; mỗi case xoá f10/fflags, chạy `.insn r OP_FP, rm, funct7, f10, src, rs2`, đọc f10, fflags, mcause (handler: lưu mcause/mtval, mepc+=4).

Lệnh:
```
riscv64-unknown-elf-gcc -nostdlib -nostartfiles -march=rv64gc_zfh_zfbfmin -mabi=lp64d -T link.ld t_rm.S -o t_rm.elf
spike --isa=rv64gc_zfh_zfbfmin -l --log-commits t_rm.elf 2> spike.log
sail_riscv_sim --trace-instr --trace-gpr --trace-exception t_rm.elf > sail.log   # config mặc định
python3 parse.py
```

Kết quả (rút gọn; bảng đầy đủ không có dòng `DIFF` nào):

| Lệnh (input) | rm 0–4 | rm 5,6 | rm 7, frm 0–4 | rm 7, frm 5–7 |
|---|---|---|---|---|
| fcvt.d.s (0x3fc00001) | 0x3ff8000020000000, ff=0 | trap mcause=2 | như rm 0–4 | trap mcause=2 |
| fcvt.d.w (−7) | 0xc01c000000000000, ff=0 | trap 2 | giống | trap 2 |
| fcvt.d.wu (−7 → 4294967289) | 0x41efffffff200000, ff=0 | trap 2 | giống | trap 2 |
| fcvt.d.h (0x3e01) | 0x3ff8040000000000 | trap 2 | giống | trap 2 |
| fcvt.s.h (0x3e01) | 0xffffffff3fc02000 | trap 2 | giống | trap 2 |
| fcvt.s.bf16 (0x3e01) | 0xffffffff3e010000 | trap 2 | giống | trap 2 |
| fcvt.d.l (2^63−1, đối chứng) | RNE/RUP/RMM 0x43e0000000000000, RTZ/RDN 0x43dfffffffffffff, ff=NX | trap 2 | theo frm | trap 2 |

- **Spike = Sail ở cả 105 case** (kết quả, fflags, mcause). mtval (t_rm2.S) cũng trùng: = instruction bits (vd 0x4205d553).
- Sail trace: rm 101 hiện là `illegal 0x4205d553` (fail ở **decode**), rm=7+frm reserved thì decode được rồi mới trap ở execute.

### 6.2 Vì sao hai bên khớp (đọc source, đã kiểm chứng)

- Spike `riscv/insns/fcvt_d_s.h`: `softfloat_roundingMode = RM;` dù kết quả exact; `riscv/decode_macros.h:165-167`: `validate_rm(rm) ({ require(rm < 5); rm; })`, `RM (insn.rm()==7 ? VFP_RM : validate_rm(insn.rm()))`. Các file `fcvt_d_w.h`, `fcvt_d_wu.h`, `fcvt_d_h.h`, `fcvt_s_h.h`, `fcvt_s_bf16.h` đều có `softfloat_roundingMode = RM;`.
- Sail 0.16 `model/extensions/FD/dext_insts.sail:407-409`: encdec `F_UN_RM_FF_TYPE_D(rs1, rm, rd, FCVT_D_S)` dùng `encdec_rounding_mode(rm)` (chỉ map giá trị legal → 101/110 không decode); `:521-535` execute: `match (select_instr_or_fcsr_rm (rm)) { None() => Illegal_Instruction(), …}`. Tương tự `FCVT_D_W` ở `:476-489`.
- Dockerfile:24 `ARG SAIL_VERSION=0.16` → bản Sail CI dùng trùng bản đã thử.

→ "Sail support is a question" (#2644): **đã trả lời — Sail 0.16 chạy đúng mọi rm legal và trap mọi rm reserved.** Không có bug Spike/Sail cho nhóm lệnh này.

### 6.3 Prototype trong ACT4 (worktree riêng `~/work/act4-r-dS4` @ `70907fc67`)

Patch (script `scratchpad/r-dS4/proto/apply.py`):
1. `testplans/D.csv`: `fcvt.d.s`, `fcvt.d.w`, `fcvt.d.wu` → `cp_frm=2`, `cp_csr_frm=x`.
2. `generators/testgen/src/testgen/asm/helpers.py`: thêm `RM_INSENSITIVE_FP_OPS` (funct7, rs2), `FRM_ENCODING`, `fp_op_with_rm()` — trả về mnemonic bình thường nếu `frm is None` hoặc lệnh không thuộc nhóm exact; ngược lại trả `.insn` + comment mnemonic.
3. `formatters/types/fi_type.py`, `x2f_type.py`: thay dòng tạo lệnh bằng `fp_op_with_rm(...)`.

`make covergroupgen testgen EXTENSIONS=D JOBS=4` (8.7 s):
- Chỉ đổi: `D_coverage.svh` (+39: `cp_frm_2`, `cp_csr_frm` cho 3 covergroup), 6 file test (`tests/rv{32,64}i/D/D-fcvt.d.{s,w,wu}-00.S`), mỗi file **11 `.insn`** (6 cp_frm_2 + 5 cp_csr_frm). **Không file test nào khác thay đổi** → formatter refactor giữ nguyên hành vi với các lệnh khác (đã kiểm chứng bằng `git status`).
- Ví dụ sinh ra (`tests/rv64i/D/D-fcvt.d.s-00.S`):
  ```
    fsrmi 2
  D_fcvt_d_s_cg_cp_frm_2_bdyn:
    .insn 4, 0x4207f5d3 # perform operation: fcvt.d.s f11, f15, dyn
    RVTEST_SIGUPD_F(x2, x5, x4, f4, f11, ...)
    fsrmi 0x0
  ...
  D_fcvt_d_s_cg_cp_frm_2_brtz:
    .insn 4, 0x420b1f53 # perform operation: fcvt.d.s f30, f22, rtz
  ```

Chạy `make spike-rv64-max EXTENSIONS=D JOBS=4` và `spike-rv32-max`, rồi chạy ELF rv64 trên **mutant Spike** (`~/work/spike-mut-dS4`, thêm `require(insn.rm() == 0);` vào `fcvt_d_s.h`, `fcvt_d_w.h`, `fcvt_d_wu.h` — mô phỏng decoder kiểu mask binutils):

<!-- RESULTS_PLACEHOLDER -->

## 7. Thiết kế đề xuất

### 7.1 PR-A (suite D, "legal rm") — nửa được #2644 nêu, nhưng #2687 coi là thấp

| Việc | File | Ghi chú |
|---|---|---|
| Bật cột | `testplans/D.csv` (3 dòng) | `cp_frm=2`, `cp_csr_frm=x` |
| Emit `.insn` | `generators/testgen/src/testgen/asm/helpers.py` (hoặc module mới) + `formatters/types/fi_type.py`, `x2f_type.py` | Dùng dạng `.insn 0x…` cho clang; dict funct7/rs2; comment mnemonic |
| Regenerate | `coverpoints/unpriv/D_coverage.svh`, `tests/**/D-fcvt.d.{s,w,wu}-00.S` | `make covergroupgen testgen` |
| Norm | `coverpoints/norm/D.yaml` | thêm rule `roundingmode_unaffected_rm_decode` → `"{D_fcvt_d_s_cg, D_fcvt_d_w_cg, D_fcvt_d_wu_cg}/{cp_frm_2, cp_csr_frm}"`; bổ sung `cp_frm_2` vào `fcvt_float_rounding`; sửa comment `fcvt_round` (D.yaml:54) |
| CTP | `docs/ctp/src/f.adoc` (bin count nếu có) | kiểm tra lại |
| Mở rộng (tuỳ) | `testplans/Zfhmin.csv` (fcvt.s.h, fcvt.d.h), `testplans/Zfbfmin.csv` (fcvt.s.bf16) | Đóng luôn Zfhmin #2 và Zfbfmin #6; helper đã có sẵn entry |

Khối lượng: ~40 dòng code + regenerate; +33 testcase/XLEN cho D (+11 mỗi lệnh Zfh/Zfbfmin). Rủi ro: thấp (DUT đúng spec không thể fail); rủi ro chính là **maintainer từ chối vì giá trị thấp** (#2687 rev 7), và conflict với #2619.

Giá trị thực: bắt DUT có decoder chỉ nhận rm=000 cho lệnh exact (đúng mask binutils, §3.2). Nên nêu rõ điều này + kết quả mutant trong mô tả PR.

### 7.2 PR-B (suite Ssstrict, "reserved rm") — nửa #2687 coi là gap thật

| Việc | File | Ghi chú |
|---|---|---|
| Sweep static reserved rm | `generators/testgen/src/testgen/priv/extensions/Ssstrict.py` (nhóm FP, cạnh `cp_fcvtff` dòng ~398) | Thêm `RawSweep` với funct7/rs2 cố định cho từng lệnh exact, rm ∈ {101,110} (2 template hoặc E-bit + `exclusion`) |
| Coverpoint | `coverpoints/general/RISCV_coverage_instr.svh` + cross trong `coverpoints/priv/Ssstrict_coverage.svh` (M/S/U ~ dòng 111/308/484) | vd `fcvt_exact_rsvrm : coverpoint {insn[31:20], insn[14:12]} iff (opcode==OP-FP & ...)` với bins liệt kê |
| (Nếu được đồng ý) dyn + frm 5–7 | dùng `setup=` của `_emit_raw_words` để `fsrmi 5/6/7`; coverpoint cross với `get_csr_val(..., "frm", "frm")` | Mâu thuẫn với nhận định ZicsrF trong #2644 → hỏi trước |
| Norm | `coverpoints/norm/Ssstrict.yaml:43-47` thay `TODO` bằng coverpoint mới | |
| Gating | lệnh Zfh/Zfbfmin cần `#ifdef`/extension guard như các sweep khác | kiểm tra cách Ssstrict gate theo extension |

Khối lượng: trung bình (hiểu framework Ssstrict, coverage cross, gating). Rủi ro: định nghĩa "reserved" cho dyn; cần xác nhận các core trong `config/cores` không bị fail oan (DUT không có Ssstrict không chạy suite này).

### 7.3 Cách tự kiểm chứng test có thể FAIL

1. **Mutant Spike** (đã làm, §6.3): `require(insn.rm() == 0);` → test PR-A phải fail ở đúng các label `cp_frm_2_b{rtz,rdn,rup,rmm,dyn}` và `cp_csr_frm_*`.
2. Mutant ngược cho PR-B: xoá `softfloat_roundingMode = RM;` trong `fcvt_d_s.h` (Spike không trap rm reserved) → test Ssstrict phải fail.
3. Coverage: `make coverage EXTENSIONS=D` (cần Questa/VCS) hoặc backend mã nguồn mở của r-layers23 để xem `cp_frm_2`/`cp_csr_frm` đạt 100%.
4. Clang: chạy `make sail-rv64-max-clang EXTENSIONS=D` trên máy có clang (CI).

## 8. Câu hỏi mở và việc Quân nên tự làm

Câu hỏi cho maintainer (nên hỏi trên #2644 trước khi mở PR — Quân tự quyết, tôi không comment):
- [ ] Sau #2687 rev 7, D S4 (legal rm) có còn được nhận không, hay chỉ làm phần Ssstrict?
- [ ] Ssstrict có nên test 111 + frm∈{5,6,7} không? (#2644 ZicsrF nói "no suite may test it"; `Ssstrict.yaml:46` và #2687 nói nên.)
- [ ] PR-A nên base trên `act4` hay stack lên #2619?
- [ ] Gộp Zfhmin/ZfhminD/Zfbfmin vào cùng PR, hay mỗi suite một PR?

Thí nghiệm Quân nên tự chạy:
- [ ] Tái lập §3 (`asm/t1b.S`, `asm/t2.S`) và §6.1 (`sim/`), đọc `parse.py`.
- [ ] Đọc diff prototype: `git -C ~/work/act4-r-dS4 diff -- generators testplans`.
- [ ] Đổi prototype sang `.insn 0x…`, chạy lại `make spike-rv64-max EXTENSIONS=D`.
- [ ] Chạy ELF trên mutant Spike (`~/work/spike-mut-dS4/build/spike`), xác nhận fail đúng label.
- [ ] Nếu có clang: thử `.insn 0x…` và `.insn r OP_FP, …` với clang.
- [ ] Đọc `Ssstrict.py` đầy đủ (gating extension, cách đếm trap) trước khi làm PR-B.

## 9. Mức độ tự tin

| Kết luận | Mức |
|---|---|
| binutils 2.47 từ chối rm trên lệnh exact; `.insn` chạy | Cao (đã chạy) |
| Spike = Sail trên 105 case, không bug | Cao (đã chạy + đọc source) |
| #2619/#2620 không phủ D S4 | Cao (đọc diff file-level) |
| Prototype không làm đổi test khác | Cao (git status) |
| Clang chấp nhận `.insn 0x…` | Trung bình (tiền lệ CI, chưa chạy) |
| Maintainer sẽ nhận PR-A | Thấp–trung bình (#2687 rev 7) |
| Cách diễn giải "111+frm reserved" trong Ssstrict | Chưa rõ |

## Ghi chú cho team

- **r-zfbfmin**: `fcvt.s.bf16` (funct7 0100000, rs2 00110) có cùng vấn đề rm=000 (#2644 Zfbfmin #6). binutils từ chối `fcvt.s.bf16 fa0, fa1, rtz`. Spike/Sail đều chấp nhận rm legal, trap rm reserved. Helper `fp_op_with_rm()` trong prototype đã có entry `fcvt.s.bf16`; nếu ZfbfminD dùng FI formatter thì có thể tận dụng. Cẩn thận: #2619 sửa `testplans/Zfbfmin.csv` (thêm cột) → conflict.
- **r-framework**: coverage dùng disassembler SV (`framework/src/act/fcov/riscv_arch_test.sv:42`, `disassemble.svh`), không dùng chuỗi disasm của simulator; `get_frm()` (`RISCV_coverage_common.svh:441`) map chuỗi lạ (`rm5`) về `dyn`. Covergroup unpriv được sinh từ `testplans/*.csv` bằng `make covergroupgen`. `make covergroupgen testgen EXTENSIONS=D` chạy ~9 s.
- **r-layers23**: muốn kiểm coverage của prototype cần backend chạy `cp_frm_2`/`cp_csr_frm` cho `D_fcvt_d_{s,w,wu}_cg`; worktree `~/work/act4-r-dS4` có sẵn file `.svh` đã regenerate.
- Mọi người: `gh pr diff 2619` bị lỗi `stream error … CANCEL` vì diff quá lớn; dùng `gh api --paginate repos/riscv/riscv-arch-test/pulls/2619/files` thay thế.
