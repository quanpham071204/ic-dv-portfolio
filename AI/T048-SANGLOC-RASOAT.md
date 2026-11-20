# T048 — Rà soát độc lập sàng lọc phân cụm bank

Ngày 2026-11-20. Người rà: Codex, vai độc lập. HEAD: 5d47270b60f0882940349a0abb1f96a03d9a8507.

**Kết luận rà: FAIL.** Một lỗi chặn ở định nghĩa mức 2: người làm thêm luật loại cell có hàng xóm “chung”, làm thiếu 4 cell; K2 theo đề phải có **230**, bản đồ và DEF đã đo chỉ có **226**. Số đo trên những DEF thực sự đã lưu tái hiện đúng. Quyết định **dừng offline, giữ T042-d, không mở m1/c1** vẫn có căn cứ; chưa được coi K2 đã lưu là phép thử đúng toàn bộ mục 4.

Phạm vi: đọc AGENTS, đề T048 (đặc biệt 4/6/7/10), báo cáo, hồ sơ T048 và quy tắc Phụ lục A trong đề T047. Chỉ chạy Python stdlib tự viết qua stdin và lệnh đọc file/Git. Không import hay chạy bất kỳ script nào của người làm, kể cả ba script ghim. Không docker/OpenLane/Magic, không commit/push; chỉ ghi file rà này. Python độc lập đã thực thi được giữ ở phụ lục cuối file để có thể kiểm lại.

Quy ước đường dẫn tuyệt đối:
- R = /home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-T048
- O = /home/quanpham071204/soc-teleport/SoC/openlane/soc
- U = /home/quanpham071204/soc-teleport/SoC/openlane/soc/runs
- B = /home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-T043/baseline
- BC = /home/quanpham071204/soc-teleport/AI/T048-SANGLOC-BAOCAO.md

## 1. Lỗi chặn: mức 2 thêm điều kiện ngoài đề

[Đề:102](/home/quanpham071204/soc-teleport/AI/T048-DE.md:102) yêu cầu cell chưa gán có hàng xóm mức 1 và mọi hàng xóm **mức 1** thuộc cùng cụm, bỏ cạnh fanout>16/clock/reset/tie. [Đề:110](/home/quanpham071204/soc-teleport/AI/T048-DE.md:110) cấm thêm luật gán. Các cell “chung” ở mục 4 không được dời; đề không nói rằng mọi cell nối với chúng cũng bị cấm dời.

[cluster_t048.py:195](/home/quanpham071204/soc-teleport/SoC/openlane/soc/cluster_t048.py:195) tự đặt blocked=True khi gặp bất kỳ hàng xóm shared; [dòng 200](/home/quanpham071204/soc-teleport/SoC/openlane/soc/cluster_t048.py:200) thêm “and not blocked”; [dòng 204](/home/quanpham071204/soc-teleport/SoC/openlane/soc/cluster_t048.py:204) ghi nhầm lý do multi_level1_cluster dù tập cụm mức 1 chỉ có một. Chỉ đọc mã để định vị nguyên nhân sau khi dựng lại cụm độc lập, không dùng mã đó để tính kết quả rà.

| Cell bị bỏ sót | Cụm đúng | Toàn bộ hàng xóm mức 1 qua cạnh hợp lệ | Hàng xóm “chung” khiến script chặn |
|---|---|---|---|
| _28170_ | tensor-3 | _36736_, _36745_ | _36758_ qua _00034_, fanout 4 |
| _28172_ | tensor-3 | _36736_, _36745_ | _36758_ qua _00034_, fanout 4 |
| _36730_ | tensor-3 | _36736_, _36745_ | _36758_ qua _16848_/_16850_, fanout 4/3 |
| _36966_ | cpu-0 | _36965_ | _36964_ qua _17051_, fanout 1 |

Bốn cell không chạm trực tiếp chân macro, không phải tie, không đi qua clock/reset và các cạnh dẫn tới mức 1 đều có fanout≤16. _36758_ chung bốn cụm tensor; _36964_ chung cpu-1/cpu-2; chúng vẫn giữ nguyên, không bị gán lại theo cách dựng độc lập.

Nguồn netlist nguyên thủy: U/soc-T047-s2/02-yosys-synthesis/soc_top.nl.v:74394,74406,125207,126676. Sai lệch nằm ở R/cluster-map.json:1, khóa unassigned_by_reason.multi_level1_cluster; cả bốn không có trong assignments.

| Cụm | K1, tái hiện đúng | K2 đã lưu | K2 dựng đúng luật đề |
|---|---:|---:|---:|
| cpu-0 | 34 | 60 | **61** |
| cpu-1 | 15 | 15 | 15 |
| cpu-2 | 17 | 17 | 17 |
| cpu-3 | 15 | 15 | 15 |
| tensor-0 | 34 | 61 | 61 |
| tensor-1 | 16 | 17 | 17 |
| tensor-2 | 18 | 18 | 18 |
| tensor-3 | 20 | 23 | **26** |
| Tổng | **169** | **226** | **230** |
| Riêng mức 2 | — | **57** | **61** |

Ảnh hưởng cần sửa trong hồ sơ: BC:23,54,61,62,65; R/cluster-map.json:1; [ideal-K2-gates.json:3](/home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-T048/ideal-K2-gates.json:3); [b0-gate.json:30](/home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-T048/b0-gate.json:30). Con số 226 đúng cho DEF đã lưu nhưng sai khi gọi là K2 theo mục 4. Các số G2–G4/C1/T1/T2 của DEF 226 cell không tự trở thành số cho bản 230 cell. Người rà không sửa bản đồ/script hoặc tạo DEF thay thế.

## 2. Hợp lệ lượt, hash và đăng ký trước

- Băm trực tiếp 17/17 đầu vào trong preflight và postflight: khớp toàn bộ. Ba hash ghim khớp **đủ 64 ký tự**:
  - O/measure_t047.py: 0a0af973b0e053fe76ff0fd20bf82461ffc8c271b00f5d242d438ed23f8ebc1a
  - /home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-T047/recalibrate_b06.py: bf4fdcddb31c7c4d463016f484fe10f97c321ab8b35f05c947b6516b62ee2c4c
  - /home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-T047/collect_screen.py: 4c33463a27f4568e40b6da162026500e2c06c2c8c24e01f5f9ad5f3435628519
- Netlist d/s2 trùng byte, SHA b2923de8e741a56a976ebcc1adfae06c02fdb8d516bf9772e432484d3b5c0ba4. Hash nguồn trong 8 JSON bản đồ/trần/ngữ cảnh đều khớp.
- Manifest B0: 39/40 file khớp hiện tại; NOTES khác do B4 nối sau, bản NOTES tại commit ef3c5cfe19290e15c6a6cb378178058a85a0bf97 khớp hash snapshot. Không diễn giải việc này thành 40/40 hash worktree hiện tại.
- [preflight-b0.json:5](/home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-T048/preflight-b0.json:5): image đúng ghcr.io/efabless/openlane2:2.3.10@sha256:37c3bd4ea0534a276cb2deb88d601044857bad2807b9bc5b36efe9d02c62624e; đọc RepoDigests trong stdout inspect đã lưu, không chỉ tin cờ true. PDK đúng 0fe599b2afb6708d281543108caf8310912f54af. Snapshot docker_ps rỗng và khóa trống trước/sau B0.
- Không có U/dry-T048-c1, U/soc-T048-m1, U/soc-T048-c1; không có R/m1, R/c1, started, prediction.md, hai config T048 hoặc flow_t048.py. [postflight-b0.json:58](/home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-T048/postflight-b0.json:58) và /home/quanpham071204/t048-sangloc.log:8–12 nhất quán với dừng trước B1.
- git log --all theo đúng đường dẫn R/prediction.md không có commit. **So commit dự đoán < started: null / CHƯA KIỂM**, vì cả hai chưa tồn tại; không lấy commit B0/B4 làm commit dự đoán.
- Diff config chỉ hai khóa, tham số container --network/--pull/--memory/--user/mount/label, khóa suốt đời container, exit/OOM, tính “mỗi tag một lần” của lượt thật: **null / CHƯA KIỂM, chưa phát sinh lượt ứng viên**. Snapshot khóa trống không chứng minh cơ chế giữ khóa khi chạy. Các invocation ideal là lệnh Python host, không phải container.
- Hồ sơ và cây file ủng hộ số lượt T048 bằng 0; không có Docker event/inspect của lượt T048 để kiểm độc lập lịch sử container đã bị xóa. Người rà không gọi Docker để bù bằng chứng thiếu.
- Diff commit từ đề 54f3db5 tới HEAD không chạm RTL/SPEC/SDC, config nền, flow_t040 hoặc soc-T047. Hai DEF scratch chỉ đổi placement của đúng 169/226 cell, tọa độ/hướng khớp bản đồ; nội dung còn lại giữ nguyên. Bản sao s2-23 trùng byte DEF gốc.
- Hash scratch K1: 416a3c41b659281c748acd5bd40c2685ecc8dca22cf87c1fc2edcaeca3e39b8a; K2: d8784a22036b48213e3595297b4b0224aff5cad11e6d853d5d3b542c77ee3da9. Nguồn R/ideal-K{1,2}-def-audit.json:1.

## 3. Kiểm còn lại của định nghĩa cụm và tác dụng cơ chế

Đọc lại netlist tổng hợp, 442 model LEF, DEF s2-23 (110987 component, 23744 net), 3707 row sau cutrows. Xét đúng 22718 cell chuẩn tổng hợp, 160 tie, 518 cell chung; K1 khớp từng thành viên/cụm và toàn bộ tập cell chung. Không cell nào hai cụm. Partition đã lưu phủ đủ 22718 cell ở cả K; phân loại đủ 250/250 liên kết khớp bản đồ **đã lưu**.

Đối với cả 169 đích K1 và 226 đích K2 hiện có: tính lại macro pin/đích mong muốn, kiểm cửa sổ, lưới 0,46×2,72, row còn lại, hướng row, bề rộng nằm trọn row/cửa sổ, không trùng gốc site, không chồng bbox của 88269 instance cố định: **0 sai lệch**. Không biến kết quả này thành xác nhận đủ cell K2 hoặc placement hợp lệ sau DPL. Bản đồ K1 chọn cpu-1 cho m1, đúng 7 liên kết đủ neo, cao nhất; chưa phải m1 đã chạy.

Cận dưới bố cục d: 122/122 liên kết hai bank >600, min 834,06, max 1149,58 µm; khớp từng bound đã lưu. Neo flop của 43 liên kết chung 4 cụm CPU, 79 liên kết chung 8 cụm CPU/tensor; cả 122 không được dời theo K1 hoặc K2 đúng luật.

| Stage/kiểm mục 10(3) | Bằng chứng thật | Kết quả cơ chế |
|---|---|---|
| 23: đối chứng mọi cell m1/c1 so s2 | Chỉ có DEF nền d/s2; không DEF T048 | null — CHƯA KIỂM |
| 24: M-a bước chạy/số instance, M-b ≥99% đúng đích | Không flow/log/DEF T048, chưa chọn builtin/fallback | null — CHƯA KIỂM |
| 29: M-a/M-c DPL, giữ ≥95%, median dịch≤10; M-d giảm L; M-e net nối cell dời | Có nền và **DEF trần offline**, không có m1/c1 đã legalize | null — CHƯA KIỂM |
| 29/36: M1 giữ ≥95%/≥90% trong cửa sổ nới 20 µm | Không placement ứng viên hai stage | null — CHƯA KIỂM |

Không áp ngoại lệ “bước không xuất DEF” của M-b, vì B0.5 chưa xác nhận bước đã chạy hoặc khả năng xuất DEF. Không lấy cell đúng tọa độ trong scratch để chứng minh hook/DPL có tác dụng. Nguồn trạng thái: BC:27,40–45,94–100; R/b0-gate.json:3–4,70–76.

## 4. Đo độc lập Phụ lục A, HPWL, clock và toàn chip

Tự chọn mẫu từ B/target-nets.json + violations.csv (exempt=False, bỏ clock/from_macro), rồi lọc tổng wire_um_by_layer d42>600: đúng 250; không lấy danh sách từ JSON kết quả để làm mẫu. Tự kiểm chữ ký/hướng, duyệt buf/inv/dly có parity; ánh xạ và L xác định đều **250/250** trên d23/d29/d36, s2-23/s2-29/s2-36 và hai scratch.

Đầu mút macro là tâm bbox chiếu lên **đúng một cạnh bbox chạm**, không chọn cạnh gần nhất; cell/IO giữ tâm, nằm trong macro thì undefined. Vật cản là 16 thân macro; đường được đi trên biên. Tính đường ngắn nhất bằng Hanan/Dijkstra, MST bằng Kruskal; dùng chứng nhận L1 chỉ khi mọi cạnh của một MST Manhattan có L-bend thông thoáng. Vòng khi cạnh MST dài hơn Manhattan>1 µm; p95 hạng ceil(0,95×250)=238. HPWL dùng **tâm chân**, bỏ net nguồn/clock gốc; không dùng đầu mút chiếu để tính HPWL.

| Dữ liệu | N600 | Vòng | p95 L (µm) | Tổng L (µm) | HPWL chip (µm) |
|---|---:|---:|---:|---:|---:|
| d23 | 250 | 230 | 3015,741 | 436983,539 | 1523135,4235 |
| d29 | 250 | 230 | 3019,08 | 437045,85 | 1993760,55 |
| d36 | 250 | 230 | 3016,7 | 437069,77 | 2144871,5825 |
| s2-23 | 217 | 110 | 2777,465 | 358310,188 | 1624451,911 |
| s2-29 | 217 | 110 | 2775,0025 | 358278,39 | 2049816,4825 |
| s2-36 | 217 | 110 | 2772,925 | 358291,1125 | 2192027,3475 |
| Scratch K1, 169 cell | 207 | 93 | 2779,7225 | 356527,385 | 2616156,32 |
| Scratch K2 đã lưu, 226 cell | 207 | 84 | 2779,7225 | 379114,78 | 2709254,1425 |

Từng L/cờ vòng so JSON tương ứng: 0 sai lệch trên 7 tập có kết quả lưu (1750/1750); sai số số thực≤1e-6 µm. d29 là số người rà mới tính, không sửa trạng thái B0.4 của người làm. d29 cũng tái hiện điều kiện hiệu chuẩn ≥225 vòng và ≥200 net dài; sáu baseline B0.4 của người làm vẫn chưa hoàn thành.

Nguồn: R/calibration-s2-23.json:1; R/ideal-context-s2-29.json:1; R/ideal-K{1,2}.json:1; R/ideal-context-d29.json:2; /home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-T047/recalibration-b06-d{23,36}.json:1 và s2/recal-stage36.json:1; DEF gốc từng stage dưới U. Các số báo cáo tại BC:24,80–88 khớp **DEF hiện có**.

| Trước CTS | Số sink | k | MST clock (µm) | clk→sink max (µm) |
|---|---:|---:|---:|---:|
| d29 | 3001 | 10 | 47933,415 | 5967,56 |
| s2-23 | 3001 | 10 | 50411,032 | 6163,52 |
| s2-29; scratch K1/K2 | 3001 | 10 | 48611,125 | 6163,52 |

Clock tính đồ thị k láng giềng L1 hợp hai chiều rồi Kruskal, k=10 đã liên thông. Tỷ số s2-29/d29 và hai scratch: MST 1,014138571; sink xa nhất 1,032837542. Đây là số nền/trần; **C3 c1 thật còn null**.

| Toàn chip stage29 | Net tín hiệu đo đủ | Undefined | N600 | Net vòng |
|---|---:|---:|---:|---:|
| s2-29 | 30035 | 0 | 744 | 288 |
| Scratch K1 | 30035 | 0 | 1167 | 334 |
| Scratch K2 đã lưu | 30035 | 0 | 1223 | 333 |

Không chỉ đo net trong 250 hoặc net chạm cell dời. 512 net một chân cũng được đo với cây độ dài 0; đây là số 0 có định nghĩa, không thay cho phép đo thiếu. Nguồn đối chiếu: [ideal-context-s2-29.json:181](/home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-T048/ideal-context-s2-29.json:181), [ideal-K1-allnet.json:184](/home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-T048/ideal-K1-allnet.json:184), [ideal-K2-allnet.json:184](/home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-T048/ideal-K2-allnet.json:184).

T2 tính lại: 744−0,5×(217−207)=**739**; 1167/1223 đều trượt, tăng 423/479 so nền. T1: 334/333>288, không đạt bất đẳng thức, chỉ báo cáo ở B0. HPWL K1/d29=1,312171775, K2/d29=1,358866361, đều>1,080; HPWL K1/s2=1,276288069, K2/s2=1,321705707, đều>1,015. Nền s2-29/d29=1,028115679≤1,080, bản thân nền không chạm điều kiện dừng chi phí.

## 5. Số 0, lỗi phép đo, kết luận mục 6–7 và chưa kiểm

Tự đo toàn chip s2-23 xác nhận đúng 2 net undefined:
- _19448_: _42166_/HI nằm trong tensor bank0.
- _19454_: _42172_/HI nằm trong tensor bank6.

Đo được 23741/23743 net tín hiệu; số trên tập con là 916 dài/283 vòng. Kết quả toàn tập vẫn **null / CHƯA KIỂM**, đúng [calibration-s2-23-allnet.json:184](/home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-T048/calibration-s2-23-allnet.json:184), diagnosis và invocation exit=2; BC:30–35 ghi đúng, không chiếu chân cell ra biên hoặc dùng tập con chấm cổng. Hiệu chuẩn 250 liên kết vẫn đầy đủ, phép đo toàn chip stage29 cũng đầy đủ nên lỗi bổ sung stage23 không xóa bằng chứng FAIL hình học.

Không thấy số 0 thay cho trường chưa đo trong b0-gate, bảng cổng/trần và phần ứng viên ở BC:92–111. Các số 0 site trùng/chồng fixed/undefined stage29 là kiểm thật; số lượt 0 phù hợp hồ sơ dừng, có giới hạn lịch sử đã nêu. baseline_d29_calibration và mechanism của **người làm** vẫn null, không được “điền hộ” bằng phép đo của người rà.

G2/G3/G4/C1/T2 của hai scratch đã đo đều trượt ngưỡng mục 6; stage36 không cứu stage29. Tuy nhiên K2 có lỗi chặn mục 1 nên không chấp nhận câu “K2 đã thử đúng luật đăng ký” hoặc bộ số hiện tại là trần K2 230 cell. Có thể giữ quyết định dừng ngay: cả 122 liên kết có flop chung đều giữ nguyên neo theo luật đúng, vẫn L>600, nên riêng nhóm này đã vượt G2≤50 ở cả K. Không cần mở tag để chứng minh bất đẳng thức này.

**CHƯA KIỂM:** trần đủ 230 cell, B0.5/introspection/binding/SoCT048, dự đoán trước started, cấu hình và tham số/khóa/exit/OOM lượt thật, M-a…M-e/M1 và đối chứng GPL T048, nguồn/G5/G6/G8 ứng viên, G1–G4/C1–C3/T1/T2 của c1 thật; hành vi DPL/CTS/resizer, điện slew/cap, DRT/RCX/STA/signoff/LVS/DRC/Magic. DEF trần không thay các kiểm này. Không gọi FAIL rà vì các bước sau dừng chưa chạy; lỗi chặn của rà là **luật K2 bị đổi**.

Giữ dừng theo mục 7. Chuyển lỗi cụ thể và bằng chứng này cho Claude + Quân qua file rà; người rà không sửa harness, không nới luật hoặc mở lượt nào. Việc chuẩn hóa hồ sơ K2 cần xử lý lỗi chặn trước khi công nhận báo cáo tuân thủ đề.

## Phụ lục — Python độc lập đã chạy

Mã dưới đây chỉ đọc, dùng Python 3 stdlib; đã chạy qua stdin với python3 -B trong thư mục tuyệt đối của project, exit 0. Không có import/runpy/exec/subprocess để gọi script người làm. subprocess duy nhất đọc Git history của prediction. Có đọc JSON của người làm để so kết quả sau khi tự tính. Stage13 còn cell UNPLACED nên chỉ đọc riêng các ROW; không giả vị trí cell bằng 0. Các trường “comparison_difference_count” là so L/cờ vòng, còn diff membership được in riêng để không che lỗi K2.

```python
import pathlib, re, json, csv, hashlib, math, heapq, statistics, collections, time, copy
BASE = pathlib.Path('/home/quanpham071204/soc-teleport')
SOC = BASE/'SoC'
R = SOC/'reports/m6-l2/soc-T048'
RUNS = SOC/'openlane/soc/runs'
REF = SOC/'reports/m6-l2/soc-T043/baseline'
EPS=1e-7
def load(p): return json.loads(pathlib.Path(p).read_text())
def sha(p): return hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()
def norm(s): return s.replace('\\','')
def section(s,k):
    m=re.search(r'^'+k+r'\s+\d+\s*;(.*?)^END '+k+r'\s*$',s,re.M|re.S)
    assert m,k
    return m.group(1)
def records(s):
    return re.findall(r'^\s*-\s+(.*?);',s,re.M|re.S)
def parse_def(p):
    s=pathlib.Path(p).read_text()
    dbu=int(re.search(r'UNITS DISTANCE MICRONS (\d+)',s).group(1))
    comps={}
    for z in records(section(s,'COMPONENTS')):
        head=z.split()
        m=re.search(r'\+\s+(PLACED|FIXED|COVER)\s+\(\s*(-?\d+)\s+(-?\d+)\s*\)\s+(\w+)',z)
        assert m,head[:2]
        st,x,y,o=m.groups()
        comps[norm(head[0])]={'master':head[1],'xy':(int(x)/dbu,int(y)/dbu),'o':o,'st':st}
    nets={}; uses={}
    for z in records(section(s,'NETS')):
        name=norm(z.split()[0]); conns=z.split('+')[0]
        nets[name]=[(norm(a),norm(b)) for a,b in re.findall(r'\(\s*(\S+)\s+(\S+)\s*\)',conns)]
        u=re.search(r'\+\s+USE\s+(\w+)',z)
        uses[name]=u.group(1) if u else 'SIGNAL'
    pins={}
    for z in records(section(s,'PINS')):
        name=norm(z.split()[0]);m=re.search(r'\+\s+(?:PLACED|FIXED)\s+\(\s*(-?\d+)\s+(-?\d+)\s*\)\s+(\w+)',z)
        if not m: continue
        x,y,o=m.groups();x=int(x)/dbu;y=int(y)/dbu
        rs=[tuple(int(v)/dbu for v in t) for t in re.findall(r'\+\s+LAYER\s+\S+\s+\(\s*(-?\d+)\s+(-?\d+)\s*\)\s+\(\s*(-?\d+)\s+(-?\d+)\s*\)',z)]
        if rs:
            a=min(t[0] for t in rs);b=min(t[1] for t in rs);c=max(t[2] for t in rs);d=max(t[3] for t in rs)
            # DEF BPin geometry is local relative to its placement transform.
            pts=[(a,b),(a,d),(c,b),(c,d)]
            def turn(u,v):
                return {'N':(u,v),'S':(-u,-v),'E':(v,-u),'W':(-v,u),'FN':(-u,v),'FS':(u,-v),'FE':(v,u),'FW':(-v,-u)}[o]
            pts=[turn(u,v) for u,v in pts]
            pins[name]=(x+(min(t[0] for t in pts)+max(t[0] for t in pts))/2,y+(min(t[1] for t in pts)+max(t[1] for t in pts))/2)
    rows=[]
    for m in re.finditer(r'^ROW\s+(\S+)\s+\S+\s+(-?\d+)\s+(-?\d+)\s+(\w+)\s+DO\s+(\d+)\s+BY\s+(\d+)\s+STEP\s+(\d+)\s+(\d+)\s*;',s,re.M):
        n,x,y,o,nx,ny,dx,dy=m.groups()
        rows.append({'name':n,'x':int(x)/dbu,'y':int(y)/dbu,'o':o,'nx':int(nx),'dx':int(dx)/dbu,'ny':int(ny),'dy':int(dy)/dbu})
    assert len(comps)==int(re.search(r'^COMPONENTS (\d+)',s,re.M).group(1))
    assert len(nets)==int(re.search(r'^NETS (\d+)',s,re.M).group(1))
    return {'path':str(p),'s':s,'c':comps,'n':nets,'use':uses,'io':pins,'rows':rows}
def parse_lefs(resolved):
    d=load(resolved);paths=list(d['CELL_LEFS'])
    for v in d['MACROS'].values():paths+=v['lef']
    lib={}
    for name in paths:
        p=pathlib.Path(name.replace('/pdk/','/home/quanpham071204/m6-pdk/'))
        s=p.read_text()
        for m in re.finditer(r'^MACRO\s+(\S+)\s*\n(.*?)^END\s+\1\s*$',s,re.M|re.S):
            name,body=m.groups();w,h=map(float,re.search(r'\bSIZE\s+([\d.]+)\s+BY\s+([\d.]+)',body).groups()); ps={}
            for pm in re.finditer(r'^\s+PIN\s+(\S+)\s*\n(.*?)^\s+END\s+\1\s*$',body,re.M|re.S):
                pn,pb=pm.groups();rs=[tuple(map(float,t)) for t in re.findall(r'\bRECT\s+(-?[\d.]+)\s+(-?[\d.]+)\s+(-?[\d.]+)\s+(-?[\d.]+)',pb)]
                if not rs:continue
                bb=(min(t[0] for t in rs),min(t[1] for t in rs),max(t[2] for t in rs),max(t[3] for t in rs))
                dr=re.search(r'\bDIRECTION\s+(\w+)',pb)
                ps[norm(pn)]={'bb':bb,'dir':dr.group(1) if dr else None}
            lib[name]={'w':w,'h':h,'pins':ps}
    return lib
def trans(u,v,c,lib):
    m=lib[c['master']];w,h=m['w'],m['h'];x,y=c['xy'];o=c['o']
    u,v={'N':(u,v),'S':(w-u,h-v),'FS':(u,h-v),'FN':(w-u,v),'E':(v,w-u),'W':(h-v,u),'FE':(v,u),'FW':(h-v,w-u)}[o]
    return (round(x+u,8),round(y+v,8))
def box(c,lib):
    w,h=lib[c['master']]['w'],lib[c['master']]['h']
    if c['o'] in ['E','W','FE','FW']:w,h=h,w
    x,y=c['xy'];return (x,y,round(x+w,8),round(y+h,8))
def pinbox(db,lib,i,p):
    c=db['c'][i];a,b,d,e=lib[c['master']]['pins'][p]['bb']
    pts=[trans(u,v,c,lib) for u in [a,d] for v in [b,e]]
    return (min(t[0] for t in pts),min(t[1] for t in pts),max(t[0] for t in pts),max(t[1] for t in pts))
def inside(p,r):return r[0]+EPS<p[0]<r[2]-EPS and r[1]+EPS<p[1]<r[3]-EPS
def obstacles(db,lib):
    return {i:box(c,lib) for i,c in db['c'].items() if c['master'].startswith('sky130_sram')}
def terminal(db,lib,obs,i,p,exit=True):
    if i=='PIN':pt=db['io'][p]
    else:
        bb=pinbox(db,lib,i,p);pt=((bb[0]+bb[2])/2,(bb[1]+bb[3])/2)
        if exit and i in obs:
            r=obs[i]
            assert bb[0]>=r[0]-EPS and bb[1]>=r[1]-EPS and bb[2]<=r[2]+EPS and bb[3]<=r[3]+EPS
            edges=[j for j in range(4) if abs(bb[j]-r[j])<EPS]
            assert len(edges)==1,(i,p,bb,r,edges)
            j=edges[0];pt=(r[j],pt[1]) if j in [0,2] else (pt[0],r[j])
    if exit and any(inside(pt,r) for r in obs.values()):return None
    return tuple(round(v,8) for v in pt)
def parse_nl(p):
    s=pathlib.Path(p).read_text();inst={};nets=collections.defaultdict(list)
    for m in re.finditer(r'\b(sky130_\w+)\s+(\\\S+|_\d+_)\s+\((.*?)\)\s*;',s,re.S):
        master,name,body=m.groups();name=norm(name);pins={}
        for pin,expr in re.findall(r'\.(\w+)\s*\((.*?)\)',body,re.S):
            expr=expr.strip()
            if expr.startswith('{'):
                vals=[norm(x.strip()) for x in expr[1:-1].split(',')][::-1]
                for j,v in enumerate(vals):pins[f'{pin}[{j}]']=v
            else:pins[pin]=norm(expr)
        inst[name]={'master':master,'pins':pins}
        for pn,nt in pins.items():nets[nt].append((name,pn))
    assert not re.search(r'\bassign\b',s)
    return inst,dict(nets)
def targets():
    d=load(REF/'target-nets.json')
    union=set().union(*(set(v) for v in d['checks'].values()))
    v=list(csv.DictReader((REF/'violations.csv').open()))
    bad={r['net'] for r in v if r['exempt']=='False' and r['net_group'] not in ['clock','from_macro']}
    geo=load(REF/'42-soc-repairantennaspostdrt-geometry.json')['nets']
    names=sorted(n for n in union&bad if sum(geo[n]['route']['wire_um_by_layer'].values())>600)
    an=load(REF/'target-anchors.json')
    assert len(names)==250
    return {n:an[n] for n in names}

def l1(p,q):return abs(p[0]-q[0])+abs(p[1]-q[1])
def segment_clear(p,q,rs):
    if abs(p[0]-q[0])<EPS:
        x=p[0];lo,hi=sorted((p[1],q[1]))
        return not any(a+EPS<x<c-EPS and min(hi,d)-max(lo,b)>EPS for a,b,c,d in rs)
    assert abs(p[1]-q[1])<EPS
    y=p[1];lo,hi=sorted((p[0],q[0]))
    return not any(b+EPS<y<d-EPS and min(hi,c)-max(lo,a)>EPS for a,b,c,d in rs)
def bend_clear(p,q,rs):
    a=(p[0],q[1]);b=(q[0],p[1])
    return (segment_clear(p,a,rs) and segment_clear(a,q,rs)) or (segment_clear(p,b,rs) and segment_clear(b,q,rs))
def kruskal(n,edges):
    par=list(range(n));siz=[1]*n
    def root(a):
        while par[a]!=a:par[a]=par[par[a]];a=par[a]
        return a
    result=[]
    for w,i,j in sorted(edges):
        a,b=root(i),root(j)
        if a==b:continue
        if siz[a]<siz[b]:a,b=b,a
        par[b]=a;siz[a]+=siz[b];result.append((w,i,j))
        if len(result)==n-1:return result
    assert n<=1 or len(result)==n-1,('disconnected',n,len(result))
    return result
def manhattan_tree(pts):
    # Dense Prim: exact L1 MST; quadratic work, linear memory.
    n=len(pts)
    if n<2:return []
    best=[math.inf]*n;prev=[0]*n;used=[False]*n;best[0]=0;res=[]
    for step in range(n):
        i=min((j for j in range(n) if not used[j]),key=lambda j:(best[j],j))
        used[i]=True
        if step:res.append((best[i],prev[i],i))
        for j in range(n):
            if not used[j]:
                w=l1(pts[i],pts[j])
                if w<best[j]-EPS:best[j]=w;prev[j]=i
    return res
def hanan_distances(pts,rs):
    xs=sorted(set([p[0] for p in pts]+[r[j] for r in rs for j in [0,2]]))
    ys=sorted(set([p[1] for p in pts]+[r[j] for r in rs for j in [1,3]]))
    nx,ny=len(xs),len(ys); index={}
    for x in xs:
        for y in ys:
            p=(x,y)
            if not any(inside(p,r) for r in rs):index[p]=len(index)
    graph=[[] for _ in index]
    for ix,x in enumerate(xs):
        for iy,y in enumerate(ys):
            a=index.get((x,y))
            if a is None:continue
            for q in ([(xs[ix+1],y)] if ix+1<nx else [])+([(x,ys[iy+1])] if iy+1<ny else []):
                b=index.get(q)
                if b is not None and segment_clear((x,y),q,rs):
                    w=l1((x,y),q);graph[a].append((b,w));graph[b].append((a,w))
    idx=[index.get(p) for p in pts]
    assert None not in idx
    dist=[]
    for src in idx:
        d=[math.inf]*len(graph);d[src]=0;hp=[(0,src)]
        while hp:
            w,a=heapq.heappop(hp)
            if w>d[a]+EPS:continue
            for b,c in graph[a]:
                if w+c<d[b]-EPS:d[b]=w+c;heapq.heappush(hp,(w+c,b))
        dist.append([d[j] for j in idx])
    return dist
def tree_length(pts,rs):
    if any(p is None for p in pts):return None,None
    if len(pts)<2:return 0.0,False
    plain=manhattan_tree(pts)
    if all(bend_clear(pts[i],pts[j],rs) for w,i,j in plain):return sum(w for w,i,j in plain),False
    ds=hanan_distances(pts,rs)
    tr=kruskal(len(pts),[(ds[i][j],i,j) for i in range(len(pts)) for j in range(i+1,len(pts))])
    return sum(w for w,i,j in tr),any(w-l1(pts[i],pts[j])>1.0+EPS for w,i,j in tr)
def mapping(db,lib,an):
    pn={}
    for n,ts in db['n'].items():
        for t in ts:pn[t]=n
    def check(a):
        anchors=[a['source']]+a['sinks']
        for p in anchors:
            i,z=p.rsplit('/',1)
            if i not in db['c'] or z not in lib[db['c'][i]['master']]['pins'] or (i,z) not in pn:return False
            sg=a['signatures'][p];master=db['c'][i]['master']
            if re.sub(r'_\d+$','',master)!=sg['function'] or lib[master]['pins'][z]['dir']!=sg['direction']:return False
        src=tuple(a['source'].rsplit('/',1));q=[(pn[src],0)];seen=set();reachable=set()
        while q:
            net,par=q.pop()
            if (net,par) in seen:continue
            seen.add((net,par))
            for i,p in db['n'][net]:
                reachable.add((i+'/'+p,par))
                if i=='PIN':continue
                master=db['c'][i]['master'];fn=re.sub(r'_\d+$','',master).split('__')[-1]
                if not (fn in ['buf','inv','clkbuf','clkinv'] or fn.startswith('dly')):continue
                md=lib[master]['pins']
                if md[p]['dir']!='INPUT':continue
                for z,v in md.items():
                    if v['dir']=='OUTPUT' and (i,z) in pn:q.append((pn[i,z],par^(fn.endswith('inv'))))
        return all((p,a['parity'][p]) in reachable for p in a['sinks'])
    return {n:check(a) for n,a in an.items()}
def link_metrics(db,lib,anc,compare=None):
    obs=obstacles(db,lib);rs=list(obs.values());out={};mapped=mapping(db,lib,anc)
    for n,a in anc.items():
        pins=list(dict.fromkeys([a['source']]+a['sinks']))
        pts=[terminal(db,lib,obs,*p.rsplit('/',1)) for p in pins]
        out[n]=tree_length(pts,rs)
    vals=[v[0] for v in out.values() if v[0] is not None]
    result={'mapped':sum(mapped.values()),'defined':len(vals),'N600':sum(v>600+EPS for v in vals),'detour':sum(v[1] is True for v in out.values()),'p95':sorted(vals)[math.ceil(.95*len(vals))-1],'median':statistics.median(vals),'sum':sum(vals)}
    if compare:
        ref={v['link']:v for v in load(compare)['links']}
        diff=[(n,v,ref[n].get('L_um'),ref[n].get('detour')) for n,v in out.items() if abs(v[0]-ref[n]['L_um'])>1e-6 or v[1]!=ref[n]['detour']]
        result['comparison_difference_count']=len(diff);result['comparison_sample']=diff[:5]
    return result,out
def chip_hpwl(db,lib):
    obs=obstacles(db,lib);total=0;nt=0
    for n,ts in db['n'].items():
        if n=='clk' or db['use'][n] in ['POWER','GROUND']:continue
        pts=[terminal(db,lib,obs,i,p,exit=False) for i,p in ts]
        if not pts:continue
        total+=max(p[0] for p in pts)-min(p[0] for p in pts)+max(p[1] for p in pts)-min(p[1] for p in pts);nt+=1
    return total,nt
def clock_metric(db,lib):
    obs=obstacles(db,lib);pts=[terminal(db,lib,obs,i,p,exit=False) for i,p in db['n']['clk'] if i!='PIN']
    pts=sorted(set(pts));k=10
    while True:
        edge={}
        for i,p in enumerate(pts):
            nn=heapq.nsmallest(k,((l1(p,q),j) for j,q in enumerate(pts) if i!=j))
            for w,j in nn:edge[min(i,j),max(i,j)]=w
        try:tr=kruskal(len(pts),[(w,i,j) for (i,j),w in edge.items()]);break
        except AssertionError:k*=2
    return {'sink_count':len(pts),'k':k,'mst':sum(w for w,i,j in tr),'max':max(l1(db['io']['clk'],p) for p in pts)}
def allnet(db,lib):
    obs=obstacles(db,lib);rs=list(obs.values());nc=nv=nm=0;undefined=[];details={};cache={}
    for n,ts in db['n'].items():
        if n=='clk' or db['use'][n] in ['POWER','GROUND']:continue
        pts=[]
        for i,p in ts:
            if (i,p) not in cache:cache[i,p]=terminal(db,lib,obs,i,p)
            pts.append(cache[i,p])
        if len(pts)==0:continue
        length,det=tree_length(pts,rs)
        if length is None:undefined.append((n,[t for t,p in zip(ts,pts) if p is None]));continue
        nm+=1;nc+=length>600+EPS;nv+=det;details[n]=(length,det)
    return {'measured':nm,'N600':nc if not undefined else None,'detour':nv if not undefined else None,'subset_N600':nc,'subset_detour':nv,'undefined':undefined},details

lib=parse_lefs(RUNS/'soc-T047-s2/resolved.json')
db=parse_def(RUNS/'soc-T047-s2/23-openroad-globalplacement/soc_top.def')
synth, nets=parse_nl(RUNS/'soc-T047-s2/02-yosys-synthesis/soc_top.nl.v')
obs=obstacles(db,lib)
anc=targets()
print('parser counts',len(lib),len(db['c']),len(db['n']),len(synth),len(obs),len(anc),flush=True)
macro_cluster={}
for i in obs:
    j=int(re.search(r'\[(\d+)\]',i).group(1))%4
    macro_cluster[i]=('cpu-' if i.startswith('g_cpu') else 'tensor-')+str(j)
tie={i for i,c in synth.items() if 'conb' in c['master']}
standard={i for i in synth if i not in obs}
touch=collections.defaultdict(set)
for nt,ts in nets.items():
    ms=[(i,p) for i,p in ts if i in obs and re.fullmatch(r'(?:din0|dout0|wmask0|addr0)(?:\[\d+\])?|csb0|web0',p)]
    for i,p in ts:
        if i not in standard or i in tie or p in ['CLK','GATE','CLK_N']:continue
        touch[i].update(ms)
shared={i:sorted({macro_cluster[m] for m,p in ts}) for i,ts in touch.items() if len({macro_cluster[m] for m,p in ts})>1}
first={i:next(iter({macro_cluster[m] for m,p in ts})) for i,ts in touch.items() if len({macro_cluster[m] for m,p in ts})==1}
# Expansion uses only unique level-1 cells, never traverses clocks/reset/ties or high fanout.
net_allowed={n for n,ts in nets.items() if n not in ['clk','resetn'] and sum(lib[synth[i]['master']]['pins'][p]['dir']=='INPUT' for i,p in ts)<=16 and not any(i in tie for i,p in ts)}
neighbors=collections.defaultdict(set)
for n in net_allowed:
    ts=[i for i,p in nets[n] if i in standard and p not in ['CLK','GATE','CLK_N']]
    levels={i for i in ts if i in first}
    for i in ts:
        if i not in first and i not in shared and i not in tie:neighbors[i].update(levels)
second={i:next(iter({first[j] for j in ns})) for i,ns in neighbors.items() if len({first[j] for j in ns})==1}
windows={typ+'-'+str(j):(x,y,x+683.10,y+284.26) for typ,y in [('cpu',546.22),('tensor',2267.98)] for j,x in enumerate([119.60,965.08,1810.56,2656.04])}
print('reconstructed',len(standard),len(tie),len(shared),len(first),len(second),collections.Counter(first.values()),collections.Counter(second.values()),flush=True)
for k in [1,2]:
    actual=load(R/('cluster-map-K1.json' if k==1 else 'cluster-map.json'))
    expected={i:(c,1) for i,c in first.items()}
    if k==2:expected.update({i:(c,2) for i,c in second.items()})
    got={i:(v['cluster'],v['level']) for i,v in actual['assignments'].items()}
    diff=[(i,expected.get(i),got.get(i)) for i in sorted(set(expected)|set(got)) if expected.get(i)!=got.get(i)]
    print('K',k,'assignment differences',len(diff),diff[:8],'shared diff',sum(shared.get(i)!=actual['shared_cells'].get(i) for i in set(shared)|set(actual['shared_cells'])),flush=True)
    print('partition',len(set(got)|set(actual['shared_cells'])|set().union(*map(set,actual['unassigned_by_reason'].values()))), {x:len(y) for x,y in actual['unassigned_by_reason'].items()},flush=True)

# Independently verify every saved assignment and target, without trusting checks flags.
rowtext=(RUNS/'soc-T047-s2/13-openroad-cutrows/soc_top.def').read_text()
rows=[]
for t in re.findall(r'^ROW\s+(\S+)\s+\S+\s+(-?\d+)\s+(-?\d+)\s+(\w+)\s+DO\s+(\d+)\s+BY\s+(\d+)\s+STEP\s+(\d+)\s+(\d+)\s*;',rowtext,re.M):
    n,x,y,o,nx,ny,dx,dy=t
    rows.append({'name':n,'x':int(x)/1000,'y':int(y)/1000,'o':o,'nx':int(nx),'dx':int(dx)/1000})
fixed=[(i,box(c,lib)) for i,c in db['c'].items() if c['st'] in ['FIXED','COVER']]
fixed_by_y=collections.defaultdict(list)
for i,r in fixed:
    if i not in obs:fixed_by_y[round(r[1]*1000)].append(r)
print('rows and fixed',len(rows),len(fixed),flush=True)
for k in [1,2]:
    data=load(R/('cluster-map-K1.json' if k==1 else 'cluster-map.json'))
    assigned=data['assignments'];desired={};bad=[];locs=[];links_bad=[]
    for i in sorted(assigned,key=lambda n:(assigned[n]['level'],n)):
        a=assigned[i];cluster=a['cluster'];w=windows[cluster]
        if a['level']==1:
            pts=[terminal(db,lib,obs,m,p) for m,p in touch[i]]
            if sorted(m+'/'+p for m,p in touch[i])!=a['macro_pins']:bad.append((i,'macro_pins'))
        else:
            ns=sorted(neighbors[i])
            if ns!=a['level1_neighbors']:bad.append((i,'level1_neighbors',ns,a['level1_neighbors']))
            pts=[desired[j] for j in ns]
        xy=tuple(min(w[d+2],max(w[d],sum(p[d] for p in pts)/len(pts))) for d in range(2));desired[i]=xy
        if any(abs(xy[j]-a['desired_um'][j])>1e-6 for j in range(2)):bad.append((i,'desired',xy,a['desired_um']))
        x,y=a['target']['location'];locs.append((x,y));ww,hh=lib[db['c'][i]['master']]['w'],lib[db['c'][i]['master']]['h']
        rr=[r for r in rows if r['name']==a['target']['row']]
        if not rr:bad.append((i,'missing row'));continue
        rr=rr[0]
        if not(w[0]-EPS<=x and x+ww<=w[2]+EPS and w[1]-EPS<=y and y+hh<=w[3]+EPS):bad.append((i,'window'))
        if abs(y-rr['y'])>EPS or abs((x-rr['x'])/rr['dx']-round((x-rr['x'])/rr['dx']))>1e-6 or x<rr['x']-EPS or x+ww>rr['x']+rr['nx']*rr['dx']+EPS:bad.append((i,'row or grid'))
        if a['target']['orientation']!=rr['o']:bad.append((i,'orientation'))
        if any(min(x+ww,r[2])-max(x,r[0])>EPS and min(y+hh,r[3])-max(y,r[1])>EPS for _,r in fixed):bad.append((i,'fixed overlap'))
    for n,a in anc.items():
        cells=sorted({p.rsplit('/',1)[0] for p in [a['source']]+a['sinks'] if p.rsplit('/',1)[0] not in obs})
        mem={i:assigned[i]['cluster'] if i in assigned else 'chung' if i in shared else 'không gán' for i in cells}
        clusters=set(mem.values());cl=next(iter(clusters)) if len(clusters)==1 and clusters<=set(windows) else None
        if data['links'][n]!={'cell_anchors':mem,'cluster':cl}:links_bad.append(n)
    print('geometry K',k,'bad',len(bad),bad[:8],'unique',len(set(locs)),'link classification diffs',links_bad,flush=True)
# Geometric lower bound on the locked d layout, recalculated from LEF.
d=parse_def(RUNS/'soc-25mhz-T042-d/23-openroad-globalplacement/soc_top.def');dobs=obstacles(d,lib)
bounds={};sharing=collections.Counter()
for n,a in anc.items():
    ps=list(dict.fromkeys([a['source']]+a['sinks']))
    macro=[p for p in ps if p.rsplit('/',1)[0] in obs];cell=[p for p in ps if p.rsplit('/',1)[0] not in obs]
    if len(macro)==2 and len(cell)==1:
        points=[terminal(d,lib,dobs,*p.rsplit('/',1)) for p in macro];r=dobs[macro[0].rsplit('/',1)[0]]
        assert abs(points[0][0]-points[1][0])<EPS
        bounds[n]=abs(points[0][1]-points[1][1])+2*min(points[0][0]-r[0],r[2]-points[0][0])
        sharing[len(shared[cell[0].rsplit('/',1)[0]])]+=1
print('d lower bounds',len(bounds),sum(x>600 for x in bounds.values()),min(bounds.values()),max(bounds.values()),'sharing',sharing,flush=True)
for k in [1,2]:
    a=load(R/('cluster-map-K1.json' if k==1 else 'cluster-map.json'))
    print('bound diffs',k,[(v['link'],bounds[v['link']],v['bound_um']) for v in a['d_two_bank_lower_bounds']['links'] if abs(v['bound_um']-bounds[v['link']])>1e-6],flush=True)

for i in ['_28170_','_28172_','_36730_','_36966_']:
    print('OMITTED',i,'cluster',second.get(i),'level1',sorted(neighbors[i]),flush=True)
    for pn,n in synth[i]['pins'].items():
        common=[x for x,p in nets[n] if x in shared]
        if n in net_allowed and common:print('shared adjacency',i,pn,n,[(x,shared[x]) for x in common],flush=True)
original=parse_def(RUNS/'soc-T047-s2/29-openroad-detailedplacement/soc_top.def')
placement_rx=r'\+\s+(PLACED|FIXED|COVER)\s+\(\s*-?\d+\s+-?\d+\s*\)\s+\w+'
for k in [1,2]:
    p=pathlib.Path('/home/quanpham071204/t048-scratch')/f'ideal-K{k}-s2-29.def'
    candidate=parse_def(p)
    saved=load(R/('cluster-map-K1.json' if k==1 else 'cluster-map.json'))['assignments']
    changed={i for i,c in original['c'].items() if c!=candidate['c'].get(i)}
    assert changed==set(saved)
    assert all(candidate['c'][i]['xy']==tuple(v['target']['location']) and candidate['c'][i]['o']==v['target']['orientation'] for i,v in saved.items())
    assert re.sub(placement_rx,'PLACEMENT',original['s'])==re.sub(placement_rx,'PLACEMENT',candidate['s'])
    assert sha(p)==load(R/f'ideal-K{k}-def-audit.json')['scratch_sha256']
    print('scratch placement-only',k,len(changed),sha(p),flush=True)
assert sha('/home/quanpham071204/t048-scratch/s2-23-unmodified.def')==sha(RUNS/'soc-T047-s2/23-openroad-globalplacement/soc_top.def')

import subprocess
pre=load(R/'preflight-b0.json')
for f in ['preflight-b0.json','postflight-b0.json']:
 d=load(R/f);print(f,'hashes',len(d['hashes']),'match',all(sha(p)==h for p,h in d['hashes'].items()))
for f in ['cluster-map-K1.json','cluster-map.json','ideal-K1.json','ideal-K2.json','ideal-K1-allnet.json','ideal-K2-allnet.json','ideal-context-s2-29.json','ideal-context-d29.json']:
 d=load(R/f);diff=[p for p,h in d.get('source_sha256',{}).items() if sha(p)!=h];print('sources',f,len(d.get('source_sha256',{})),diff)
# Describe genuinely unmeasured fields and numerical zeros with full JSON field paths.
def zeros(v,path=''):
 if isinstance(v,dict):
  for k,x in v.items():yield from zeros(x,path+'.'+k)
 elif isinstance(v,list):
  if len(v)<30:
   for i,x in enumerate(v):yield from zeros(x,path+f'[{i}]')
 elif type(v) in [int,float] and v==0:yield path
for f in ['b0-gate.json','ideal-K1-gates.json','ideal-K2-gates.json','calibration-s2-23-allnet.json']:
 d=load(R/f);print('zero numeric fields',f,list(zeros(d))[:35])
for p in [R/'m1',R/'c1',R/'prediction.md',SOC/'openlane/soc/config-T048-m1.json',SOC/'openlane/soc/config-T048-c1.json']:
 print('exists',str(p),p.exists())
hist=subprocess.run(['git','-C',str(BASE),'log','--all','--format=%H %cI','--',str(R/'prediction.md')],capture_output=True,text=True)
print('prediction committed history',repr(hist.stdout))
for n in ['dry-T048-c1','soc-T048-m1','soc-T048-c1']:print('run exists',n,(RUNS/n).exists())

for label,p,compare in [
    ('s2-23',RUNS/'soc-T047-s2/23-openroad-globalplacement/soc_top.def',R/'calibration-s2-23.json'),
    ('s2-29',RUNS/'soc-T047-s2/29-openroad-detailedplacement/soc_top.def',R/'ideal-context-s2-29.json'),
    ('K1',pathlib.Path('/home/quanpham071204/t048-scratch/ideal-K1-s2-29.def'),R/'ideal-K1.json'),
    ('K2',pathlib.Path('/home/quanpham071204/t048-scratch/ideal-K2-s2-29.def'),R/'ideal-K2.json')]:
    design=parse_def(p)
    print('MEASURE',label,link_metrics(design,lib,anc,compare)[0],flush=True)
    print('HPWL',label,chip_hpwl(design,lib),flush=True)
    print('ALLNET',label,allnet(design,lib)[0],flush=True)
    print('CLOCK',label,clock_metric(design,lib),flush=True)

lib=parse_lefs(RUNS/'soc-T047-s2/resolved.json');anc=targets()
for name,tag,stage,comp in [
('d23','soc-25mhz-T042-d','23-openroad-globalplacement',SOC/'reports/m6-l2/soc-T047/recalibration-b06-d23.json'),
('d29','soc-25mhz-T042-d','29-openroad-detailedplacement',None),
('d36','soc-25mhz-T042-d','36-openroad-repairdesignpostgrt',SOC/'reports/m6-l2/soc-T047/recalibration-b06-d36.json'),
('s2-36','soc-T047-s2','36-openroad-repairdesignpostgrt',SOC/'reports/m6-l2/soc-T047/s2/recal-stage36.json')]:
 d=parse_def(RUNS/tag/stage/'soc_top.def')
 print(name,link_metrics(d,lib,anc,comp)[0],flush=True)
 print(name,'HPWL',chip_hpwl(d,lib),flush=True)
 if name=='d29':print(name,'CLOCK',clock_metric(d,lib),flush=True)

expected_image='ghcr.io/efabless/openlane2:2.3.10@sha256:37c3bd4ea0534a276cb2deb88d601044857bad2807b9bc5b36efe9d02c62624e'
pre=load(R/'preflight-b0.json');post=load(R/'postflight-b0.json')
inspect=json.loads(pre['commands']['image_inspect']['stdout'])
expected_repo_digest=expected_image.replace(':2.3.10@','@')
assert pre['image']==expected_image and any(expected_repo_digest in x['RepoDigests'] for x in inspect)
assert pre['pdk_resolved'].endswith('/0fe599b2afb6708d281543108caf8310912f54af/sky130A')
assert all(not v['exists'] for v in pre['tags'].values())
assert not any(post['tag_directories_exist'].values()) and not post['started_markers'] and post['prediction_exists'] is False
assert pre['commands']['docker_ps']['stdout']==post['docker_ps']['stdout']==''
assert pre['lock_free'] is True and post['lock_free'] is True
print('stored image, PDK, idle, tags and markers verified')
# Independently count eligible links using reconstructed memberships.
for k in [1,2]:
    data=load(R/('cluster-map-K1.json' if k==1 else 'cluster-map.json'))
    count=collections.Counter(v['cluster'] for v in data['links'].values() if v['cluster'])
    assert dict(count)==data['eligible_links_per_cluster']
    selected=min(data['windows_um'],key=lambda c:(-count[c],not c.startswith('cpu'),int(c[-1])))
    assert selected==data['m1_cluster']=='cpu-1' and count[selected]==7
    print('eligible cluster counts',k,dict(count),'selected',selected)

```

SANGLOC-REVIEW: FAIL
