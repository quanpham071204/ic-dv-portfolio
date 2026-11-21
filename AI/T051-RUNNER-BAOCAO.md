# T051 — Báo cáo sửa runner, codexB

Ngày 2026-11-21. KẾT QUẢ: PASS kiểm offline; chưa rà độc lập lại, chưa kiểm runtime.
Sửa `AI/run_t051_sangloc_all.sh`, báo cáo này; nối NOTES theo AI/AGENTS.md. Giữ nguyên đề và bản rà FAIL.
Không chạy Docker/OpenLane/OpenROAD/Magic, không tạo tag thật, không commit/push.

## Hành vi giữ theo đề

- B0 → dry → BASE → C600 → QS → QU → QC → G40; thiếu verdict/số/nguồn hoặc trượt cổng thì dừng.
- Mặc định codexA làm/codexB rà; đảo vai qua T051_WORKER. Không gọi agy; giữ d351/284 và quỹ2 full+1 Magic.
- Giữ commit/hash đăng ký trước dry, seal chứng cứ, quota chính chủ, cây sạch, tag một lần và khóa tới khi container dừng.
- Các lệnh commit/push trong runner dành cho phiên thực thi tương lai; phiên sửa này không gọi chúng.

## Sửa theo rà soát vòng 1

- Bản nhận đầu phiên có schema v2, kiểm đầy đủ phase/tail, deadline supervisor, checkpoint và mapping theo manifest.
- Bộ kiểm đầu phiên: `bash -n` PASS và275/275 fixture/mock PASS; dùng làm mốc hồi quy, không thay bằng số runtime.

## Sửa theo rà soát vòng 2

- **R1 — Kiểm plan:** dry/BASE phải đúng nguồn và phạm vi scratch/read-only STA, không có step flow;
  C600/mẫu/G40 phải khớp toàn bộ ID/thứ tự từ factory T047, đối chiếu cả mọi step d thực trong đoạn CTS→STA cuối.
  Giữ PostCTS, các STA, GRT, CheckAntennas và repair chuẩn; chặn thêm repair/CTS/synthesis/Magic hoặc thiếu/lặp/đảo ID.
  Bổ sung chặn JSON trùng khóa, CTS override không nguyên và trường hợp capture/plan cùng bỏ một step d.
- **R2 — Trần150 phút:** chốt đồng thời deadline wall/monotonic trước B0 và truyền nguyên qua Bash tới supervisor;
  không tính lại quỹ khi mở supervisor. Kiểm sau tiền kiểm chậm, sát mkdir/started/create/start; timeout theo quỹ còn lại.
  Kiểm lại trước công bố started sau ghi tệp tạm; quá giờ lúc reserve/create thì không mở start; ưu tiên deadline/C5 trước stats/RSS.
  Stop/kill/inspect vẫn được phép để xác nhận dừng sau deadline, giữ flock khi trạng thái container chưa rõ.
- **R3 — Đúng checkpoint36:** chỉ nhận state_out của duy nhất step RepairDesignPostGRT C600 sau CTS600;
  kiểm meta.step/version, config kế thừa d và đủ hash state/config/5view cùng step. Không khóa ordinal36.
  Bổ sung chặn symlink thư mục, step trùng, repair đứng trước CTS và khóa config lạ; final/d36/view khác step bị chặn.
  Gate C600/G40, dựng parent và seal đều dùng kiểm provenance; C600 không PASS thì không mở G40.
- **R4 — Đúng324 root:** so danh tính, nhóm250/19/51/4 và functional sinks với manifest gốc và B0;
  khóa file/hàm/SHA thuật toán mapping trước dry. Sink-map trên checkpoint C600 phải đủ324 neo,0 UNKNOWN, đúng sink→net DEF.
  Bổ sung kiểm tổng nhóm B0, schema đóng của map/row và số NETS khai báo/đã đọc; map/checkpoint được seal trước G40.
- Fixture mới: R1 thêm11, R2 thêm10, R3 thêm5, R4 thêm5; giữ mọi ca cũ, kể cả checkpoint dịch ordinal và tám phase hợp lệ.

## Đã kiểm

- `bash -n AI/run_t051_sangloc_all.sh`: PASS; compile cả4 khối Python nhúng: PASS.
- `bash AI/run_t051_sangloc_all.sh --self-test`: **306/306**; R1=141, R2=22, R3=22, R4=22, gate=90, plan=1, quota=8.
- Đối chiếu multiset nhãn fixture bản trước/sau: giữ đủ275 ca cũ, thêm31; các ca cũ đều chạy lại đạt.
- Mock nguyên khối supervisor: tiền kiểm chậm, biên deadline, wall rollback, lock/ghi tệp chậm, create quá giờ,
  deadline/C5 trước stats/RSS, trần40 phút và dừng bình thường. Bash mock kiểm remaining và truyền đúng hai deadline/REG_COMMIT/REG_SHA.
- Nguồn thật chỉ đọc:6 hash T050/d36 khớp,76 đường dẫn mandatory tồn tại, đoạn factory25 ID khớp d;
  DEF d36 khai báo/đọc đủ34.994 NETS, phủ869 functional sink gốc. Hash T051-DE và T051-RUNNER-RASOAT giữ nguyên.

## Chưa kiểm

- Shellcheck chưa chạy vì thiếu executable; không cài thêm. Chưa rà độc lập bản sửa.
- Docker/setsid/flock/kill/RSS thực; flow/binding/STA/RCX/bank5/site/topology/equivalence/điện và mô hình ứng viên thật.
- Plan/parser/đăng ký T051 thực, quota mới và commit/push chưa kiểm. Fixture PASS không chứng minh ứng viên hay10(e) đạt.

## Sửa theo rà soát vòng 3

- **N1:** snapshot kernel OOM trước chạy phải là chuỗi không rỗng, lưu và đọc lại khớp trước reserve tag/started/create/start;
  lỗi đọc/timeout/null/rỗng/sai kiểu hoặc lỗi lưu thì dừng CHƯA KIỂM, không tiêu tag. Snapshot sau bị thiếu vẫn cho kernel_oom=null.
  Giữ chặn mọi bằng chứng exit/OOMKilled/kernel OOM/RSS thiếu, null, sai kiểu hoặc không đọc được; không thay bằng0/False (L54).
- **N2:** thu chẩn đoán độc lập của verdict, H1–H9, metric, nguồn và lifecycle trước khi dừng; lỗi sớm không che lỗi phía sau.
  Mỗi lỗi số có tên, giá trị, phép so và ngưỡng; ghi riêng FAIL/CANNOT-VERIFY. Có phần chưa kiểm thì exit3, chỉ trượt số thì exit2.
  Không đổi ngưỡng, hợp đồng, thứ tự chạy, tag hoặc bổ sung tính năng ngoài hai lỗi này.

### Đã kiểm

- `bash -n AI/run_t051_sangloc_all.sh` và compile4 khối Python: PASS; `--self-test`: **367/367**.
  Giữ đủ306 nhãn ca cũ (đối chiếu multiset, không mất ca); thêm61: N1=31, N2=30; các nhóm cũ giữ nguyên số lượng.
- N1 mock nguyên supervisor: snapshot lỗi/timeout/null/rỗng/whitespace/bool, lỗi lưu/đọc lại hoặc lưu thiếu đều không reserve/started/create/start;
  đối chứng đủ bằng chứng qua, snapshot sau thiếu giữ null. Gate chặn exit/OOM/RSS thiếu/null/sai kiểu và finished thiếu/hỏng/không đọc được.
- N2 CLI kiểm đủ tám phase, nhiều số trượt cùng lúc, dữ liệu thiếu/sai kiểu, verdict/cổng/lifecycle lỗi và mã thoát2/3.
- Tái chạy bản sao harness rà trước ở `/tmp/t051-fix3-y7nfe14e/review-independent-fix3.py`: exit0,44 probe +186 biến thể số bị chặn;
  chỉ đổi hai assertion lỗi cũ sang hành vi phải sửa. Đây là hồi quy fixture cũ do người sửa chạy, chưa phải lượt rà độc lập mới.
  Ca unknown=null và stub_um=30 báo cả CANNOT-VERIFY lẫn FAIL stub_um30>25; N1 chỉ có ps→ps,0 tag/started/create/start.
- AST xác nhận mọi hàm helper ngoài gate (gồm rules/contract) và khối RAM giữ nguyên; SHA đề và bản rà giữ nguyên.

### Chưa kiểm

- Shellcheck thiếu executable, không cài thêm; chưa có người rà độc lập lại bản sửa vòng3.
- Chưa kiểm Docker/setsid/flock/kill/RSS thực, flow/binding/STA/RCX/site/topology/equivalence/mô hình, plan/parser/đăng ký và quota thực.
  Không Docker/OpenLane/OpenROAD/Magic, không tag thật/full/commit/push; giữ T042-d351/284 và quỹ2full+1Magic.

T051-RUNNER: DONE
