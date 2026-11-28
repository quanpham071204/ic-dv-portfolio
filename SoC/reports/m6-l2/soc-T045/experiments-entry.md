## T045 — ECO 1 trên Probe 2 trước FillInsertion (chuẩn bị, chưa chạy)

- Tag duy nhất `soc-T045-1`; ngân sách1 ECO/0 full, đã tiêu0. ECO2 chưa cấp.
- Cha `soc-T044-H1-2/07-odb-reportdisconnectedpins/soc_top.odb`, SHA-256
  `88777821912b86c65e7b8db3897f50a8a66b0ab1985dd5f2c7edb49448090835`.
- Can thiệp duy nhất: selector269 root +46 net con `net10849`…`net10894` =315;
  margin40/40, length0, displacement225µm, placement parasitics, seed42/64 giữ nguyên.
- Số nền điện cha mới chưa đo; một RCX3RC/STA9góc đối chứng bắt buộc trước mutation;
  số296/285 và2.563 bộ của Probe2 sau filler chỉ lịch sử. Kết thúc bằng FillInsertion chuẩn.
- Source/config/allocation/prediction/manifest ở `SoC/reports/m6-l2/soc-T045/`.
  **Chặn rà độc lập và DUYỆT thực thi còn bật**, không EDA trong phiên chuẩn bị.
- Dự báo max/SS180–340 slew/180–310 cap: ngay cận dưới cũng chưa <150; chủ yếu mua thông tin, chưa biết hội tụ.
- Supervisor setsid/PID/start-time; guardian giữ cùng fd flock tới cleanup owner;
  host regression không chứng minh Docker/container thật. Báo cáo `AI/T045-BAOCAO.md`.
