# Ghi chú project: Self-Project

File này là nguồn bối cảnh chung cho mọi trợ lý AI (Claude Code, Codex, ChatGPT). Chỉ sửa ở đây (`AI/AGENTS.md`); `CLAUDE.md` và `AGENTS.md` ở gốc project chỉ trỏ tới file này.
Quy tắc làm việc chung nằm riêng theo từng công cụ: `~/.claude/CLAUDE.md` (Claude), AGENTS.md toàn máy (Codex).
Thông tin chung về người dùng (ngành học, mục tiêu, cách làm việc) nằm trong `D:\Hoc\261\AI\MEMORY-CHUNG.md`; đọc file đó khi cần.
Làm việc nhóm với trợ lý AI khác: đọc `D:\Hoc\261\AI\_nhom\README.md`, `TASKS.md` và `LOCK.md` trong thư mục đó trước khi sửa file.

- Mục đích: 
- Lệnh chạy:
- Lệnh test:
- File quan trọng: 

## Dự án SoC (thư mục `SoC/`)

SoC PicoRV32 + bộ tăng tốc CNN cho hồ sơ thạc sĩ. Đặc tả: `SoC/SPEC.md`. Sổ tay học: `SoC/SO-TAY-HOC.md`.

- **AI giảng bài (GPT):** khi người dùng hỏi về dự án này, giảng từ `SoC/SO-TAY-HOC.md` theo quy tắc ở mục 0 của sổ (từ cơ bản, theo khuôn hiện tượng → nguyên nhân → xung đột → lý thuyết → ví dụ → cách sửa → bài học). Không bịa số liệu ngoài sổ và đặc tả.
- **Claude:** chỉ giám sát. Viết đề bài cho Gemini/GPT qua `AI/_nhom`, duyệt bằng lệnh thật, và **cập nhật `SoC/SO-TAY-HOC.md`** mỗi khi duyệt một việc, một AI rà soát tìm ra lỗi, một lệnh thất bại vì lý do đáng học, hoặc xong một mốc.
- **AI làm việc (Gemini/GPT):** báo cáo phải nêu lỗi đã gặp và cách xử lý, để Claude ghi vào sổ.
- Ưu tiên của người dùng: học được gì quan trọng hơn tiến độ.
