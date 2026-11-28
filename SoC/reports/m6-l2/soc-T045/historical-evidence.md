# Nhãn hồ sơ T045 cũ

Các file `parent-integrity.json`, `parent-site-screen.json`, `analysis-summary.json`,
`gate-replay.json`, `set-differences.json`, `new-pins.csv`, `new-violation-trace.json`,
`spef-trace.json`, `verification.json`, `final-verification.json`, `input-hashes.json`
và các script phân tích cũ giữ nguyên làm bằng chứng **Probe 2 sau filler lịch sử**.
Chúng không là manifest/số điện cha T045 mới. Không dùng lại script
`screen_parent_sites.py` làm tiền kiểm cha mới: script đó cố ý đọc stage 13.

Hồ sơ hiện hành: `parent-stage07.json`, `parent-stage07-sites.json`, `selector.json`,
`forest-stage07.json`, `initial-state.json`, `manifest.json`. `historical-metrics.json`
chỉ dùng tính delta đối chứng, không làm oracle điện stage 07. Điện cha mới chưa đo.
