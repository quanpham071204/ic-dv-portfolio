from pathlib import Path
import json, sys
root=Path('/mnt/d/Hoc/261/Self-Project/.claude/worktrees/keen-ptolemy-87e1d3')
soc=root/'SoC'
tag=sys.argv[1]
last=json.loads((soc/f'reports/m6/run-{tag}/summary.json').read_text())
clean=last['signoff_metrics_clean'] and last['command_exit_code']==0
verdict='PASS' if clean else 'FAIL'
tags=list(dict.fromkeys(['10','11a','11b','12',tag]))
rows=[]
for t in tags:
 d=json.loads((soc/f'reports/m6/run-{t}/summary.json').read_text());v=d['violations']
 setup=min(c['timing__setup__ws'] for c in d['corners']);hold=min(c['timing__hold__ws'] for c in d['corners'])
 rows.append(f"| {t} | {setup:+.4f} | {hold:+.4f} | {v['design__max_slew_violation__count']} / {v['design__max_cap_violation__count']} | {v['antenna__violating__nets']} / {v['antenna__violating__pins']} | {d['cell_area_um2']} | {d['command_exit_code'] if d['command_exit_code'] is not None else 'không biết'} |")
table='| Lượt | Setup (ns) | Hold (ns) | Slew / cap | Antenna dây / chân | Cell (µm²) | Exit |\n|---|---:|---:|---:|---:|---:|---:|\n'+'\n'.join(rows)+'\n'
report=f'''# T031 — Tiếp nhận Claude và tiếp M6 Level 1 (2026-11-13)

KẾT QUẢ: {verdict} — kiểm tra vật lý lượt {tag} theo bộ metric hiện tại.
Nhận tại HEAD `8f2c25d`, nhánh `claude/keen-ptolemy-87e1d3`; giữ các file 11a/11b Claude chưa commit.
Đã đối chiếu 11a/11b, chạy 12/13 và thu kết quả cuối lượt {tag}; clock 20 ns, đủ 9 góc, không sửa RTL.
M6 toàn bộ chưa đóng: còn báo cáo power theo hoạt động MNIST, FPGA và phần Level 2 theo phạm vi được duyệt.
Chưa chạy: quét Fmax, gate-level simulation, tương đương netlist, silicon, Level 2.
Không chạy lại UVM/formal/1.000 ảnh vì RTL không đổi; không gọi các kết quả cũ là kiểm mới.
Chờ Claude duyệt; Codex không tự đánh dấu Đã duyệt.

{table}
Số setup/hold là xấu nhất trong 9 góc; DRC Magic/KLayout/routing và LVS
của các lượt trong bảng đều bằng 0 (kiểm trong summary.json).
Lượt 11a/11b là hai biến thể độc lập từ 10; xem EXPERIMENTS.md để biết
đúng cấu hình gốc. Lượt 11a exit 0 nhưng vẫn antenna 4 dây/6 chân.
Ước lượng Fmax từ slack không phải quét tần số; không dùng nó thay kết quả
STA đã kiểm ở 50 MHz. Số fanout được ghi riêng trong analysis.txt, không
nằm trong bộ metric chấp nhận hiện tại.

Đã làm:
- Nhận các script `analyze_run.py`, `run_variant.sh`, `test_analyze_run.py`
  Claude để lại; bổ sung kiểm đủ metric/góc/báo cáo, mã thoát và lỗi collector.
- Thêm test cho wrapper và các tình huống thiếu/mâu thuẫn bằng chứng.
- Cập nhật bảng so sánh, sổ L39–L42, nhật ký và tài liệu bàn giao.
- Lượt 12 lấy 11a làm nền: chỉ bật nhóm heuristic diode, ngưỡng 200 µm;
  giữ PNR 0,50 ns và signoff 0,75 ns. Không nới checker hay bỏ góc.
- Lượt 13 chỉ tăng GRT_ANTENNA_MARGIN từ 30% lên 60% so với 12.

Lệnh đã kiểm (từ SoC/):
- `make check lint`: mã 0, C ALL PASS, 300/300 so chéo, RV32 không thiếu
  symbol, spec/bài tập qua, lint NNA và SoC sạch.
- `python3 openlane/test_analyze_run.py`: 7 test methods PASS.
- `python3 openlane/test_collect_reports.py`: PASS.
- `python3 openlane/test_run_variant.py`: PASS (flow/collector/analyzer lỗi
  đều không trả thành công; tag cũ bị từ chối).
- `bash -n openlane/run_variant.sh openlane/run_nna.sh`: PASS.
- `python3 openlane/analyze_run.py openlane/nna/runs/m6-50mhz-{tag} --check`:
  xem `reports/m6/run-{tag}/analysis.txt`, không suy kết luận từ exit flow.

Lỗi gặp và xử lý:
- Git Linux không đọc được đường dẫn worktree Windows; dùng git.exe.
  Git Windows/Docker cần quyền ngoài sandbox; chạy sau khi được cấp quyền.
- Test thêm metric null phát hiện lỗi tính min() của analyzer; sửa để vẫn
  báo thiếu dữ liệu, không đổi giá trị thiếu thành 0.
- Collector hoặc bước lưu cấu hình lỗi phải dừng wrapper; bổ sung xử lý
  mã thoát, giữ riêng mã flow để không lẫn với mã phân tích.
- Lượt 12: Codex sửa shell script khi nó đang chờ Docker, khiến Bash lỗi
  khi đọc tiếp. Wrapper trả 2, mã Docker gốc không được lưu: summary để
  null. Thu lại từ final/; không suy mã 0 từ dòng Flow complete. Lượt 13
  giữ nguyên runner suốt thời gian chạy. Bài học L41.

Bằng chứng: `reports/m6/run-{tag}/summary.json`, `analysis.txt`, các báo cáo
STA, `resolved.json`, bản sao input/PNR/signoff, hash GDS trong artifacts.json.
Log đầy đủ và GDS nén giữ cục bộ (Git bỏ qua); không tuyên bố repo chứa GDS. Mã thoát lượt 12
không biết do lỗi wrapper, được giữ là null thay vì điền 0.
Trạng thái git workspace 261 trước/sau (file cục bộ, Git bỏ qua): `AI/T031-status-before.txt` và
`AI/T031-status-after.txt`; các thay đổi ngoài SoC/AI đã có sẵn, không sửa.
'''
(root/'AI/T031-M6-KETQUA.md').write_text(report)
for f in [soc/'CLOUD-HANDOFF.md',soc/'openlane/HANDOFF-M6.md']:
 old=f.read_text()
 f.write_text(f'> Cập nhật mới nhất: Codex đã tiếp nhận Claude và chạy lượt {tag}.\n> Kết quả vật lý lượt này: **{verdict}**; M6 toàn bộ chưa đóng.\n> Đọc [báo cáo T031]('+('../AI/T031-M6-KETQUA.md' if f.name=='CLOUD-HANDOFF.md' else '../../AI/T031-M6-KETQUA.md')+'). Các phần cũ bên dưới là lịch sử.\n\n'+old)
p=soc/'openlane/README.md'
s=p.read_text();s=s[:s.index('## Kết luận sau lượt 03')]
s+=f'''## Kết quả mới nhất — lượt {tag}

{table}
Kết quả bộ kiểm vật lý lượt {tag}: **{verdict}**; M6 toàn bộ chưa đóng.
Đọc `../../AI/T031-M6-KETQUA.md` để biết phạm vi kiểm và phần chưa làm.

## Chạy một biến thể và kiểm kết quả

```sh
bash openlane/run_variant.sh TAG openlane/nna/variant-TAG.json
python3 openlane/analyze_run.py openlane/nna/runs/m6-50mhz-TAG --check
python3 openlane/test_analyze_run.py
python3 openlane/test_run_variant.py
```

Mỗi tag dùng một lần. Wrapper lưu cấu hình/SDC, log, mã thoát thật của flow,
thu báo cáo và phân tích từng dây. Thành công yêu cầu cả flow và bộ kiểm
đều qua; collector thất bại thì dừng. Lượt 11a chứng minh exit 0 của flow
không đủ: antenna vẫn có thể vi phạm. Analyzer kiểm đủ góc trong resolved.json
và từ chối PASS khi thiếu metric, báo cáo hoặc mã thoát.
`--slew-limit` chỉ để chẩn đoán số liệu cũ, luôn không chứng nhận signoff.

Variant và run trung gian bị Git bỏ qua. Khi tái lập một biến thể đã lưu,
chép `reports/m6/run-TAG/input-config.json` về cạnh `nna/config.json`, rồi
khôi phục các file SDC từ `pnr.sdc`/`signoff.sdc` của báo cáo vào đúng tên
`dir::...` mà cấu hình chỉ định. Chọn tag mới để giữ bằng chứng cũ.
Giới hạn slew PNR của 11a/12/13 là 0,50 ns; signoff vẫn 0,75 ns.
Lượt 09 lỡ dùng 0,60 ns ở signoff: số slew không so trực tiếp với các lượt khác.
'''
p.write_text(s)
with (root/'AI/NOTES.md').open('a') as f:
 f.write(f'\n- Lượt {tag} đã thu xong: bộ metric vật lý {verdict}; số chi tiết ở AI/T031-M6-KETQUA.md. M6 chưa tự đóng, chờ Claude duyệt.\n')
print('Updated report, handoffs, OpenLane README, notes for run',tag)
p=soc/'README.md'
s=p.read_text()
a=s.index('## M6 physical-design result (NNA only)')
b=s.index('## Not done or not re-checked',a)
v=last['violations'];setup=min(c['timing__setup__ws'] for c in last['corners']);hold=min(c['timing__hold__ws'] for c in last['corners'])
s=s[:a]+f'''## M6 physical-design result (NNA only)

**Run {tag}: {verdict} under the current physical acceptance checks.**
Post-route STA is evaluated at 50 MHz across all nine corners: worst setup
{setup:+.4f} ns, hold {hold:+.4f} ns. Remaining violations: slew
{v['design__max_slew_violation__count']}, capacitance
{v['design__max_cap_violation__count']}, antenna
{v['antenna__violating__nets']} nets / {v['antenna__violating__pins']} pins.
Magic/KLayout/routing DRC and LVS are zero. Flow exit:
{last['command_exit_code']}. Cell area: {last['cell_area_um2']} µm².

Read `reports/m6/run-{tag}/summary.json` and `analysis.txt`, or regenerate
`reports/m6/comparison.md` with `python3 openlane/compare_reports.py`.
Runs 12/13 have unknown flow exits after wrapper loss; neither is recorded
as zero. GDS and complete compressed reports remain local; artifact hashes
and selected reports are versioned. The learning notebook records the
constraint inheritance and wrapper errors (L39–L42).

The complete M6 milestone is still open: activity-based power and FPGA
reports are pending, and Level 2 requires a separate scope decision.
Reproduction: [OpenLane](openlane/README.md).

'''+s[b:]
p.write_text(s)
p=soc/'SO-TAY-HOC.md';s=p.read_text();a=s.index('Cập nhật lần cuối:');b=s.index('\n',a)
s=s[:a]+f'Cập nhật lần cuối: 2026-11-13, sau lượt {tag}: bộ kiểm vật lý {verdict}. M6 toàn bộ chưa đóng; kết quả mới chờ Claude duyệt (L39–L42).'+s[b:]
entry=f'''### T031 — Chốt lượt {tag} theo yêu cầu Quân (Codex, chờ Claude duyệt)

{table}
DRC Magic/KLayout/routing và LVS bằng 0 ở các lượt trên; setup/hold qua đủ
9 góc. Mã lượt 12/13 không biết, không điền 0. Lượt 12 lỗi wrapper ở L41;\nlượt 13 mất wrapper khi bàn giao (L42).
Lệnh xem kết quả: `python3 openlane/analyze_run.py openlane/nna/runs/m6-50mhz-{tag} --check`.
Báo cáo chi tiết: `../AI/T031-M6-KETQUA.md`. Lượt 13 chỉ tăng dự phòng sửa
antenna 30% lên 60% so với 12, giữ PNR 0,50 ns và signoff 0,75 ns.
Kết quả bộ kiểm hiện tại: **{verdict}**. M6 toàn bộ chưa đóng; không tự
đánh dấu Đã duyệt. Không mở lượt thử tiếp theo sau yêu cầu chốt của Quân.

'''
s=s.replace('## 2. Nhật ký tiến độ\n\n','## 2. Nhật ký tiến độ\n\n'+entry,1)
s=s.replace('Lượt 12 lấy nền 11a, bật heuristic ở ngưỡng 200 µm; dự đoán và lệnh chạy\nở `openlane/EXPERIMENTS.md`. Chưa kết luận trước khi có báo cáo cuối.', 'Lượt 12 lấy nền 11a, bật heuristic ở ngưỡng 200 µm; dự đoán và lệnh chạy\nở `openlane/EXPERIMENTS.md`. Kết quả cuối xem bảng chốt mới ở đầu mục 2.')
p.write_text(s)
