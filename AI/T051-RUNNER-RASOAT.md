# T051 — Rà lại runner sau sửa vòng 3, codexA

Ngày 2026-11-21. **KẾT QUẢ: PASS ở mức kiểm offline/mock. Đã xác nhận N1 và N2 sửa bằng fixture riêng; các ca hồi quy đã chạy qua. Không phát hiện lỗi chặn mới trong phạm vi rà này.**
Chỉ ghi đè báo cáo này; không sửa runner, đề, BAOCAO, NOTES hoặc nguồn thiết kế. Không Docker/OpenLane/OpenROAD/Magic, không tag thật, không commit/push.
Runner: `AI/run_t051_sangloc_all.sh`, 2.025 dòng, SHA-256:
`89bf9440a0d23d5eb05f5838471afaa78329697155590df734d64bfc3fcd39b5`.
Các số dòng bên dưới thuộc runner này. Đã đọc AI/AGENTS.md, đề runner, đề T051, bản rà FAIL trước và mục “Sửa theo rà soát vòng 3” của codexB.

## N1 — Đã xác nhận sửa

- Dòng 1010–1017 yêu cầu snapshot trước chạy là chuỗi không rỗng, lưu và đọc lại khớp, rồi kiểm lại deadline.
  Reservation nằm sau đó ở 1030; công bố started/create/start ở 1036–1041. Lỗi snapshot hoặc lưu/đọc lại không đi tới các thao tác này.
- Fixture riêng chạy **nguyên khối Python supervisor**, không thay mã xử lý. Chỉ mock subprocess, đồng hồ, signal, flock và đọc RAM; dữ liệu/tag giả nằm trong thư mục tạm.
  Thử tám đầu vào snapshot trước: lỗi đọc, timeout, null, chuỗi rỗng, whitespace, bool, số nguyên và list.
  Thử thêm năm lỗi lưu: lỗi write, lỗi read-back, đọc khác nội dung, ghi thiếu và ghi chậm hết quỹ.
  **Cả 13 ca đều không reserve thư mục tag, không started, không create/start**; trace chỉ `ps → ps → dmesg` giả.
- Đối chứng snapshot hợp lệ chạy hết supervisor giả: exit=0, RSS=10 MiB, kernel_oom=false, có reserve/started/create/start.
  Snapshot sau không đọc được cho kernel_oom=null; thêm dòng OOM sau snapshot trước cho kernel_oom=true (1118–1121).
  Cổng riêng chặn kernel_oom=null; không biến thiếu chứng cứ thành false.
- Thêm 24 biến thể lifecycle: exit/OOMKilled/kernel OOM/RSS/container_stopped/elapsed bị thiếu, null hoặc sai kiểu đều bị chặn (674–681).
  Kết luận: lỗi tiêu tag khi đã biết thiếu bằng chứng OOM trước chạy **đã bị chặn**.

## N2 — Đã xác nhận sửa

- Dòng 596–637 thu lỗi độc lập của đăng ký/plan/verdict/measurement và H1–H9; 638–652 duyệt mọi metric;
  653–698 tiếp tục lifecycle và kiểm G40. Chỉ tổng hợp và dừng ở 699–701. CLI trả exit2 cho FAIL, exit3 cho CANNOT-VERIFY (871–876).
- Fixture QS có plan/hash/nguồn/lifecycle hợp lệ, unknown=null và stub_um=30; đồng thời đặt thêm setup=3 ns, hold=0,01 ns, macro_cap=0,02 pF.
  CLI exit3, vẫn ghi riêng đầy đủ các lỗi số:
  `unknown=None eq 0` → CANNOT-VERIFY;
  `stub_um=30.0 le 25.0`, `setup_min_ns=3.0 ge 4.0`, `hold_min_ns=0.01 ge 0.02`, `macro_cap_pf=0.02 le 0.01` → FAIL.
- Ghép thêm hash đăng ký lệch, verdict FAIL/unknown=null, H1 sai trạng thái, H2 thiếu nguồn, exit=137 và kernel_oom=null:
  CLI vẫn báo các nhóm lỗi này **và cả bốn lỗi số trên**, exit3. Verdict thiếu/hỏng hoặc finished thiếu cũng không che stub_um vượt ngưỡng.
  Measure thiếu hoặc metrics sai kiểu dừng exit3; chỉ stub_um=30 với đủ chứng cứ dừng exit2.
- Tám phase đều có đối chứng hợp lệ qua CLI. Mỗi phase có ca nhiều lỗi thiếu/trượt; chẩn đoán vẫn giữ tên số, giá trị, phép so và ngưỡng.
  Kết luận: lỗi dừng sớm làm mất chẩn đoán số **đã sửa**; phần chưa kiểm và phần FAIL số được giữ riêng.

## Hồi quy và lệnh đã chạy

- `bash -n AI/run_t051_sangloc_all.sh`: PASS; compile cả **4 khối Python** nhúng: PASS. Shellcheck chưa chạy vì không có executable; không cài thêm.
- `timeout 60s bash AI/run_t051_sangloc_all.sh --self-test`: **367/367 PASS**.
  Nhóm cũ: R1=141, R2=22, R3=22, R4=22, gate=90, plan=1, quota=8 (tổng306); nhóm mới N1=31, N2=30.
  Đây là chạy lại suite của người sửa; không dùng nó thay fixture độc lập.
- `python3 /tmp/t051-review4-kjz7pvue/independent.py`: **exit0**, 79 mục kiểm có nhãn; một mục trong đó chạy **186 biến thể số**
  (31 metric QS × thiếu key/null/false/chuỗi/NaN/+∞), tất cả bị chặn. Fixture tự dựng, không gọi rules()/contract() để sinh số hợp lệ và không lấy bộ dựng từ self-test/bản rà trước.
- R1 riêng: BASE có Magic, dry có synthesis, C600 thiếu CheckAntennas, QS thêm RepairDesignPostGPL đều bị chặn; plan đúng đủ bảy phase qua.
- R2 riêng: preflight chậm quá deadline, wall rollback trong khi monotonic hết quỹ đều không reserve/start;
  ghi started tạm quá giờ không công bố started/create/start. Reservation đã tạo ở ca cuối được giữ lại, không tái dùng.
- R3 riêng: checkpoint đúng RepairDesignPostGRT ở ordinal86, CTS ở79 qua; state final hoặc ResizerTimingPostGRT có tệp thật trong fixture vẫn bị chặn.
- R4 riêng: đúng324 neo gốc và DEF giả phủ869 chân chức năng qua; unknown=null, sai net của sink hoặc neo lạ đều bị chặn.
  Sau toàn bộ mutation, **cả tám phase hợp lệ vẫn qua CLI lần nữa**.
- Lỗi dựng fixture đầu tiên: thiếu thư mục cha runs trong cây tạm; đã bổ sung riêng trong /tmp và chạy lại toàn bộ thành công. Không sửa runner để làm fixture qua.
- Harness SHA-256: `37c2546c3d26031bddc17b3a6ff4618268ec4b748216135120b3d6feed05430e`.
  Bằng chứng: `independent.out`, `supervisor.jsonl`, `n2-original.out`, `n2-multiple.out`, `self-test.out`, `summary.json` cùng thư mục tạm trên.
  Mọi lệnh Docker/dmesg trong supervisor là mock trong RAM; PATH có stub chặn executable ngoài phạm vi, không có lần gọi bị chặn nào.

## Giới hạn và phạm vi thay đổi

PASS này xác nhận hai bản sửa và hồi quy validator/supervisor mock đã kiểm, không xác nhận runtime hoặc kết quả sàng lọc vật lý.
Chưa kiểm Docker/setsid/flock/signal/RSS thật; flow/binding/STA/RCX/bank5/site/topology/equivalence, parser/plan/đăng ký/quota T051 thực hoặc mô hình phần dư.
Không mở main runner, không tag thật/full/Magic; giữ T042-d 351/284 và quỹ2 full+1 Magic, chưa kết luận10(e) đạt.
Nhánh trước/sau `claude/keen-ptolemy-87e1d3`; trạng thái git trước/sau giữ nguyên: NOTES đã M; runner/BAOCAO/RASOAT đã ??, cùng các dữ liệu cũ khác.
Đã so hash trước/sau: runner, T051-DE, T051-RUNNER-DE, BAOCAO và NOTES giữ nguyên; chỉ nội dung RASOAT này đổi trong repo. Không cập nhật hồ sơ nhóm ngoài phạm vi chỉ đọc được giao.

T051-RUNNER-REVIEW: PASS
