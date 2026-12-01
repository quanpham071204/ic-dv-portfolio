## 24/10/2026: ZfbfminD (làm trên cloud, máy cá nhân hết quota)
- Viết testplan ZfbfminD: thêm cột `ExtraExtensions` + 6 dòng `D` vào `testplans/Zfbfmin.csv`, map coverpoint vào `coverpoints/norm/Zfbfmin.yaml`. Còn lại do `make tests` sinh (12 test + 6 covergroup).
- Kết quả: Sail rv64/rv32-max 12/12 PASS, Spike rv64/rv32-max 12/12 PASS, prek sạch.
- Mutation test (Spike cài 2 lỗi NaN-boxing 64-bit): suite cũ Zfbfmin 6/6 PASS (bỏ sót), ZfbfminD bắt cả 2 lỗi (fcvt.s.bf16, fmv.h.x FAIL).
- File: `zfbfmind/0001-ZfbfminD.patch` (đã gỡ khỏi `main`, còn ở [nhánh lưu trữ](https://github.com/quanpham071204/ic-dv-portfolio/blob/archive/dev-logs-20261201/Riscv/zfbfmind/0001-ZfbfminD.patch)), `zfbfmind/GIAI_THICH.md`.
- Việc tiếp: (1) đọc GIAI_THICH.md, (2) `git am` patch trên WSL và chạy lại, (3) comment nhận mục trên #2644, (4) fork + mở PR vào `act4`, (5) cân nhắc mở rộng: thêm giá trị bad-box có 16 bit thấp là sNaN BF16.
