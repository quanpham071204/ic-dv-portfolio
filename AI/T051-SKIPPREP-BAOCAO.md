# T051 — tiếp tục sau PREP bằng T051_SKIP_PREP=1

Ngày: 2026-11-22. KẾT QUẢ: PASS kiểm tra offline; CHƯA hoàn tất push.
Đã đọc AI/AGENTS.md, đoạn scope 830–870 và main 1884–1990 bản đầu phiên.
Nhánh đầu phiên: claude/keen-ptolemy-87e1d3, HEAD 771c2d6.
Chín file PREP ban đầu đều untracked; không thay đổi nội dung của chúng.

## Thay đổi

- Chỉ giá trị `T051_SKIP_PREP=1` bật chế độ mới. Bỏ điều kiện REP chưa tồn tại,
  lệnh agent PREP và phần chỉ phục vụ PREP (mkdir REP, kiểm scope sau PREP).
- Vẫn chặn `AI/T051-BAOCAO.md` và `AI/T051-RASOAT.md`. REP chỉ được chứa
  prediction.md, gates.json, plan.json; BAOCAO/RASOAT, thư mục B0 hoặc hồ sơ
  khác còn sót đều STOP, kể cả đã commit.
- Kiểm đủ sáu file mã: config-T051.json, dryrun_t051.py, flow_t051.py,
  insert_t051.py, measure_t051.py, run_t051_tag.sh trong SoC/openlane/soc;
  cùng ba file trên trong SoC/reports/m6-l2/soc-T051.
- Mỗi file phải có thật, không rỗng/symlink, là blob thường tại HEAD;
  index, nội dung và quyền executable phải khớp HEAD. So hash blob trực tiếp
  để không bỏ lọt thay đổi bị assume-unchanged che khỏi git status.
- Kiểm trước cây sạch để báo tên file lỗi, rồi kiểm lại sau fast-forward và
  preflight, ngay trước bỏ PREP. Không tự stage/commit/sửa file để vượt cổng.
- Giữ cây sạch trước/sau merge, nhánh, tag chưa dùng, image/input/kernel,
  idle/RAM/quota trước bỏ PREP, no_later_tags và hai deadline 9000 giây.
  Nhánh skip kiểm lại idle/RAM trước B0; quota trước B0 vẫn dùng cổng cũ.
  Nhánh cờ không đặt/0/giá trị khác 1 giữ luồng PREP cũ.
- Shellcheck ban đầu báo SC2034 ở DRUN và LOCK_OWNED có sẵn trong bản cũ:
  bỏ DRUN không được dùng; chú thích chính xác LOCK_OWNED được đọc bởi EXIT trap.

## Đã kiểm bằng lệnh thật

- `bash -n AI/run_t051_sangloc_all.sh`: exit 0.
- `shellcheck -S warning AI/run_t051_sangloc_all.sh` (0.9.0): exit 0, không cảnh báo sau sửa.
- `bash AI/run_t051_sangloc_all.sh --self-test`: exit 0, 418 ca qua,
  gồm 367 ca cũ + 51 ca skip-prep. Giữ nguyên toàn bộ khối 367 ca cũ.
- Ca mới dùng Git thật trong thư mục tạm, mock dịch vụ/agent: từng file trong
  chín file lần lượt thiếu hoặc dirty đều STOP; staged/index-only/untracked/
  không có ở HEAD/rỗng/đổi mode/symlink/assume-unchanged dirty đều bị chặn.
  REP có BAOCAO/RASOAT/B0 cũ và hai báo cáo AI cũ đều bị chặn.
- Ca sạch bỏ đúng PREP, kiểm thứ tự các cổng trước skip và B0, hai deadline;
  ca cờ không đặt/0/2 giữ hành vi cũ; cây bẩn ngoài PREP và đổi file trong
  preflight bị chặn. Các cổng idle/RAM/quota/tag/input lần lượt lỗi đều chặn B0.
- `git diff --check`: exit 0. Python so SHA-256 xác nhận chín file PREP không đổi;
  đối chiếu nguyên văn xác nhận khối tự kiểm cũ và chuỗi sau B0/dispatch giữ nguyên.
- Gọi trực tiếp helper `py prep-check` mới trên chín file PREP thật trong clone
  sau commit riêng: exit 0, `nine PREP files match HEAD and index`; không gọi main.

## Commit, push và giới hạn môi trường

- `git add` tại repo gốc thất bại: `.git/index.lock: Read-only file system`.
  Không cập nhật được HEAD/index gốc; các file PREP tại đó vẫn untracked.
- Tạo clone độc lập `/tmp/soc-teleport-t051-skipprep` từ đúng HEAD đầu phiên.
  Commit riêng chín file PREP: `f7a7fd2`, thông điệp
  `T051: lưu chín file PREP chưa được rà soát`. Commit kế tiếp chứa runner,
  báo cáo này và phần nối AI/NOTES.md. Không thêm dòng ghi công AI.
- Đã thử `git ls-remote` và `git push origin HEAD:refs/heads/claude/keen-ptolemy-87e1d3`
  từ clone: exit 128, `Could not resolve host: github.com`. Chưa push thành công.
- Đã đọc hồ sơ nhóm tại /mnt/d/Hoc/261/AI/_nhom; không có khóa đang giữ.
  Không ghi TASKS/LOCK ngoài các thư mục được phép ghi của môi trường này.

## Chưa kiểm

Chưa rà độc lập chín file PREP; chưa chạy runner thật, B0, agent PREP/collector,
Docker/OpenLane/EDA, quota chính chủ mới, RAM/idle thật hoặc bất kỳ tag nào.
Fixture chỉ chứng minh luồng kiểm và STOP, không chứng minh PREP/runtime/signoff.
Không sửa SoC/rtl/nna*.sv hoặc picorv32.v; không tạo tag, không ghi khóa.
Không kết luận T051 đạt sàng lọc hay 10(e); chưa cập nhật HEAD gốc hoặc xác nhận remote.
