# T052-fix4-I4code — codexA, 2026-11-29

- Gốc `fe418632`, nhánh `t052-fix4-I4/20261129`; chỉ Python chuẩn để đánh giá, không Docker/OpenROAD/OpenLane.
- Kết quả và lệnh tái lập: `/home/quanpham071204/t052-fix4-I4-scratch/recheck_i4.py`; stdout: `recheck_i4.stdout.log`.
- L70 nghiêm: `SoC/openlane/soc/t052fix4/evaluate_fix4_i4.py:409`, áp dụng tại `:503`; kiểm mọi cell nền/ECO/clock qua từng biên có audit, kể cả thêm/xóa/master/XY/hướng/trạng thái.
- Chỉ miễn bản ghi `l70_post_insert_allowlist` tường minh trong pre-spec đã kiểm SHA, khớp chính xác step/tên/before/after; không suy miễn từ loại diode/hold. I3 không khai báo nên allowlist rỗng.
- Delta đầy đủ: `evaluate_fix4_i4.py:325`; không cắt 20 tên, mỗi cell có master/position_dbu/orient/status trước và sau; cell thêm/xóa dùng null ở phía không tồn tại.
- Self-test production: `evaluate_fix4_i4.py:753`, `:780`; đọc TSV/report thật rồi gọi hàm production, 0.0300004 và −0.0300004 FAIL, 0.03 PASS.
- Monkeypatch đưa rounding vào cổng production khiến chính self-test FAIL; kiểm cả từ bên trong và bên ngoài suite (`i4_selftest.json`).
- L70 self-test gọi production: dịch cell nền 460 DBU = 0,46 µm FAIL; master/XY/hướng/trạng thái cell nền/ECO/clock FAIL; diode ngoài allowlist FAIL; miễn chính xác PASS, sai master FAIL; dịch rồi trả chỗ cũ vẫn FAIL.
- BypassSandbox: `SoC/openlane/soc/t052fix4/insert_fix4_i4.py:1190`; từ chối dấu rút gọn và lỗi thiếu nguyên văn; không tự xác nhận nguồn gốc nhật ký.
- Pin-access: `insert_fix4_i4.py:999`, `:1016`; tách chân A/X buffer khỏi SRAM đối ứng; API macro rỗng ghi access/count=null, CHƯA KIỂM, giữ quan sát thô riêng.
- Tách input/output và kiểm pre-spec trước L70: `evaluate_fix4_i4.py:540`; kiểm hash bằng Python tại `:36`.

Đã chạy: evaluator self-test **22/22**, worker **17/17**, monkeypatch bị bắt; `py_compile` **2/2**; `git diff --cached --check` qua trong kho commit dự phòng.

| Bộ dữ liệu | I3 A/B/C | I4 A/B/C | I3 tổng | I4 tổng |
|---|---|---|---|---|
| J2-STD | F/F/F | F/F/F | FAIL | FAIL |
| J3-STD | F/F/F | F/F/F | FAIL | FAIL |
| J4A | T/T/T | T/T/T | PASS offline | PASS offline |
| J4A-STD | F/F/F | F/F/F | FAIL | FAIL |
| J3_repro | T/T/T | T/T/T | PASS offline | PASS offline |

- Hai công thức latency đều cho cùng verdict trên; `verdict_i3_vs_i4.json` xác nhận không khác biệt ở mọi khóa verdict/metric và các khối clock/GRT/cận zero-margin/marker/hash/pre-spec SHA.
- STD vốn đã FAIL A/B/C trong I3; L70 mới đếm thêm thay đổi từng cell ngoài allowlist, không đảo verdict. J4A/J3_repro chỉ có biên chèn, không có thay đổi STD.
- J2/J3/J4A-STD: tổng cell đổi 2096/2052/2148; thêm 1474/1443/1511 (= diode 1472/1441/1509 + 2 hold); dịch XY 442/449/454; đổi hướng 293/272/298; đổi trạng thái 78/57/75; xóa/resize đều 0.
- Ba báo cáo pin J2-STD/J3-STD/J3_repro: mỗi bộ 102 chân buffer PASS, 0 FAIL; SRAM 0 PASS/0 FAIL/51 CHƯA KIỂM, verdict=null; thay kết luận lỗi gộp 51 chân của I3.
- Nhật ký I3 bị từ chối tại mục 5/6/17 vì lệnh rút gọn, thay kết luận OK của validator I3; lưu `bypass_log_validation.json`, giữ nguyên bản gốc, không bịa phần bị thiếu.
- Chỉ đọc I3: audit hook chặn write-open đã thử; 1041 file giữ size/mtime/ctime, không thêm file (`read_only_check.json`). Hash protected 4/4, evidence 9/9 khớp ở cả năm lượt.
- Lỗi môi trường: thiếu các tệp điều phối `AI/_nhom`; `git add` gốc thất bại vì `.git/.../index.lock: Read-only file system`.
- Commit dự phòng trên nhánh cùng tên, parent fe418632, trong scratch `commit.git`; xuất `I4code.bundle` và `I4code.patch`. Ref/HEAD worktree gốc chưa cập nhật được vì Git metadata chỉ đọc; không push, không dòng ghi công AI.
- Đã kiểm: bốn sửa lỗi bằng code/self-test và đánh giá lại dữ liệu có sẵn; mọi file cấm và *_i3.py giữ nguyên so HEAD.
- Chưa kiểm: runtime EDA I4/flow/signoff; pin SRAM vật lý khi API rỗng; pin-access J4A/J4A-STD không có báo cáo; tính xác thực BypassSandbox ngoài nhật ký. PASS offline không xác nhận các mục này.

DONE-codexA-I4code
