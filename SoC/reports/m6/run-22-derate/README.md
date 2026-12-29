# Run 22: STA lại với derate 5% (2026-12-26)

Run 22 đặt `TIME_DERATING_CONSTRAINT: 5`, nhưng SDC tính `5 / 100` bằng số
nguyên nên derate thật là 0%. Thư mục này là STA sau routing chạy lại trên
đúng layout run 22, chỉ đổi `/ 100` thành `/ 100.0`. Báo cáo cũ ở `../run-22/`
giữ nguyên.

- Layout dựng lại bằng `run_nna.sh` từ cấu hình và SDC gốc. Netlist cuối có
  sha256 `8cf60acc68a7...`, trùng `../run-22/artifacts.json`.
- Đối chứng: STA với SDC cũ cho bảng trùng hệt `../run-22/timing-summary.rpt`
  (`timing-summary-old.rpt`).
- Lệnh: `python3 -m openlane.steps run --id OpenROAD.STAPostPNR --config CONFIG
  --state-in STATE --output OUT --pdk-root /pdk`, trong image đã ghim.
- `sta/<góc>/` giữ đường xấu nhất và dòng log derate.

| Chu kỳ | SDC | Setup xấu nhất | Hold xấu nhất | Endpoint vi phạm setup |
|---|---|---:|---:|---:|
| 20 ns (50 MHz) | cũ, derate 0% | +0,2807 ns | +0,0613 ns | 0 |
| 20 ns (50 MHz) | sửa, derate 5% | **-0,7987 ns** | +0,0465 ns | 8 (max_ss 6, nom_ss 2) |
| 20,8 ns (48,08 MHz) | sửa, derate 5% | +0,0013 ns | +0,0465 ns | 0 |
| 21 ns (47,62 MHz) | sửa, derate 5% | +0,2013 ns | +0,0465 ns | 0 |

Hai dòng 20,8 và 21 ns chỉ đổi chu kỳ trong STA; layout không tối ưu lại.

Lưu ý: SDC ở đây còn tính I/O delay bằng `/ 100` số nguyên. Ở 21 ns, I/O delay
thật là 4,0 ns, không phải 4,2 ns (đường vào-ra xấu nhất ở nom_tt đi
7,9054 → 8,3854 → 8,9054 ns). Kết luận không đổi: ở 20,8 ns, I/O delay đúng
4,16 ns và mọi đường đã đạt. Ở 20 ns, kể cả run 35, giá trị 4,0 ns là đúng.
