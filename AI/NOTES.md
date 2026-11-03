
## Kiểm tra đồng bộ 2026-11-03
- main local và GitHub đều ở 6e33305692d6ffb058592f44a95c0fad7f92db8a (đối chiếu git ls-remote).
- Chưa đồng bộ đầy đủ: commit 74873da (Study 6; 16 file thay đổi) đã có trên nhánh remote claude/project-thread-j6rgrn nhưng chưa vào main.
- File chưa được Git quản lý: 4 file ở thư mục chính (AGENTS.md, CLAUDE.md, hai comment Study 4); 5 file ghi chú Study 6 trong worktree festive-moser-1c460d.
- Worktree busy-ellis-bcd251 và ecstatic-nobel-393068 sạch; ecstatic-nobel-393068 còn ở df65255.
- Chỉ kiểm tra; chưa merge, commit, push hoặc chạy lại mô phỏng. Chưa đối chiếu các repo WSL.
- Quota đầu kiểm tra: còn 52% cửa sổ 5 giờ, 92% tuần. Quota cuối: xem kết quả usage trong chat; không suy đoán mức tiết kiệm.
- Quota cuối đã đo: còn 47% cửa sổ 5 giờ, 92% tuần (quota chung tài khoản).

## 2026-11-03 — Công cụ Codex local
- Đã kiểm kê và nạp tools qua `.codex/setup.ps1`; hướng dẫn/bằng chứng ở `D:/Hoc/261/_tools/README.md` và `_tools/smoke/projects-check.txt`. Công cụ chung dùng một bản, venv DADN/ĐAKTMT/IoT tách riêng. Checker đường dẫn project: OK.
- Quota trước/sau còn68%/53% cửa sổ5giờ,85%/82% tuần (toàn tài khoản). Không sửa cấu hình Claude, không push/upload. Chi tiết kết quả và giới hạn ở NOTES.md gốc workspace.
