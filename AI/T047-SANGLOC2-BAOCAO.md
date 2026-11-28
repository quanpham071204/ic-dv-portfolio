# T047 — Báo cáo sàng lọc lần 2, Phụ lục A (Codex B)

KẾT QUẢ: **s1 FAIL; s2 FAIL**. Không sơ đồ nào được đề xuất mở flow đầy đủ.
Lập lúc 2026-11-20T11:50:59.190492Z. G2–G4 của s1 **CHƯA KIỂM / null**, không thay bằng số stage36; s1 vẫn FAIL vì G7 và G9 đã đo trượt.
Quy ước `R=SoC/reports/m6-l2/soc-T047/`, `D=SoC/openlane/soc/runs/soc-25mhz-T042-d/`.
Mỗi số lấy từ JSON/CSV nêu dưới; `R/evidence-manifest2.json` ghi SHA-256 đầy đủ của file báo cáo,
JSON đo có `source_sha256` cho DEF/LEF/resolved/neo/log gốc. Bảng làm tròn 3 chữ số thập phân, tỷ số 6 chữ số.

## B0 đã dùng lại và Phụ lục A

- B0.1: dùng lại kiểm máy/image/PDK và 8 hash nền; d23 DEF/ODB có thật; RAM đỉnh process tới 36 của d là 2 GiB, không vượt 7 GiB.
  Trước mỗi tag kiểm lại Docker rỗng, khóa chung, tag chưa tồn tại, digest/PDK/hash nền; `R/sX/preflight.json`.
- B0.2: introspection cũ xác nhận OpenLane 2.3.10, SoCT040, `--to`/`--run-tag`, GPL23/nguồn25/GRT34/repair36.
- B0.3: `FP_OBSTRUCTIONS` là placement blockage tại floorplan, không cấm kim loại tín hiệu; dùng lại `R/dryrun-final-audit.json` và trích mã Tcl/Python trong `R/dryrun-sources.json`.
- B0.4: hai tag nháp `dry-T047-s1/s2` đã tiêu ở lần 1, không dùng lại; resolved nhận đúng 16 macro, 10 hộp s1, die s1/s2.
- B0.5: parser ghim đã tự kiểm 1926/1926 chân d42, 51/51 mẫu macro; `R/selfcheck.json`. Không sửa parser.
- **B0.6 lần 1 dừng**: luật tâm chân cũ không xác định 196/250 liên kết vì chân SRAM nằm trong thân. Giữ báo cáo `AI/T047-SANGLOC-BAOCAO.md`.
- **Phụ lục A** được đăng ký trước số ứng viên: chiếu tâm chân macro lên đúng một cạnh mà bbox chạm; cell/IO vẫn dùng tâm, vật cản/ngưỡng giữ nguyên.
- **B0.6' PASS**: 12/12 selftest, hash parser đúng, ánh xạ/L=250/250, 54 L cũ và các số phụ không đổi; d23 N600=250≥200, vòng=230≥225.
  Chứng cứ FS bank2/din0[11] thoát Bắc (1859,63;536,22); nguồn `R/recalibration-b06-d23.json`, d36 ở file `-d36.json`.
- Nền phụ site/toàn chip d36 được đo offline sau đăng ký dự đoán; không sửa bảng dự đoán để thêm số đã thấy.

## B1 và tính hợp lệ lượt chạy

Prediction cùng hai recalibration JSON được commit **4a70bb9**, committer UTC **2026-11-20T11:08:49Z**, trước cả hai started.
Script recalibration đã ở commit tổ tiên `8f91846`, SHA-256 **bf4fdcddb31c7c4d463016f484fe10f97c321ab8b35f05c947b6516b62ee2c4c**.
Parser SHA-256 **0a0af973b0e053fe76ff0fd20bf82461ffc8c271b00f5d242d438ed23f8ebc1a**; cả hai không sửa.
Runner commit `862fd14`, sửa kiểm chuỗi digest trước chạy tại `3dccf9f`; `bash -n` và cú pháp Python nhúng đã qua.
Prediction chỉ được bổ sung sha/time/started ở phần hậu kiểm có giờ; audit kiểm toàn bộ byte bản đăng ký vẫn là tiền tố nguyên vẹn.

| Tag | started UTC | finished UTC | Phút | Exit / OOM | Stage cuối |
|---|---|---|---:|---|---|
| soc-T047-s1 | 11:11:12.733801 | 11:28:07.244757 | 16.909 | 0 / false | 36 |
| soc-T047-s2 | 11:28:50.920723 | 11:46:16.405945 | 17.425 | 0 / false | 36 |

`R/execution-audit2.json`, `sX/invocation.json`, `container-inspect-end.json`, `docker-events.jsonl` và marker là nguồn.
Đúng image digest ghim, network none/pull never/memory8g/user UID:GID/PYTHONDONTWRITEBYTECODE/nhãn tag; nguồn+PDK ro, chỉ mount runs rw.
Worker là session leader tách bằng setsid, giữ flock tới container thoát; mỗi tag đúng 1 create/start/die, không chồng container.
Event toàn khoảng từ prediction chỉ có 2 create, đúng hai tên (`R/all-docker-events2-summary.json`). Docker rỗng, flock trống sau cả hai.
Dmesg đọc được; ISO timestamp cũ của WSL dịch giữa hai lần đọc, nên raw-prefix=false. Bỏ riêng timestamp đầu dòng,
602/602 nội dung thông báo giống hệt nhau ở cả hai lượt, không có thông báo OOM mới; giữ nguyên snapshot thô và trạng thái raw trong audit.

## B3 — stage23, cạnh dự đoán đăng ký

Nguồn nền: `R/recalibration-b06-d23.json`; ứng viên: `R/sX/recal-stage23.json` cho luật A,
`R/sX/stage23-measure.json` và `R/sX/measure.json` cho phần còn lại. Dự đoán lấy nguyên `R/prediction.md`.

| Đại lượng | d23 | s1 dự đoán | s1 đo | s2 dự đoán | s2 đo |
|---|---|---|---|---|---|
| Ánh xạ / L xác định (/250) | 250 / 250 | 250 / 250 | 250 / 245 | 250 / 250 | 250 / 250 |
| N600 / vòng | 250 / 230 | 225 / 115 | null / null | 230 / 100 | 217 / 110 |
| Straddle exit / center | 132 / 100 | 50 / 40 | null / 63 | 40 / 30 | 106 / 104 |
| min / median / p95 / max / tổng L (µm) | 865.177 / 1557.889 / 3015.741 / 5584.700 / 436983.539 | 300 / 1100 / 2200 / 4800 / 325000 | null / null / null / null / null | 350 / 1150 / 2100 / 4700 / 330000 | 15.427 / 1361.927 / 2777.465 / 5261.502 / 358310.188 |
| Cạnh vòng macro–macro / cell–macro / cell–cell | 126 / 56 / 50 | 0 / 70 / 50 | null toàn tập; phần 245: 2 / 30 / 35 | 0 / 60 / 45 | 2 / 61 / 48 |
| HPWL chip (µm) | 1523135.424 | tỷ số 1,020 | 1567808.766 | tỷ số 1,040 | 1624451.911 |
| HPWL / d23 | 1,000000 | 1,020 | 1.029330 | 1,040 | 1.066518 |
| Clock MST (µm); tỷ số / d23 | 49890,923; 1,000000 | tỷ số 1,010 | 49049.231; 0.983129 | tỷ số 1,030 | 50411.032; 1.010425 |
| clk→sink max (µm) | 5967,560 | 6000 | 5967,560 | 6150 | 6163,520 |
| dout0→site max / median (µm), 512 chân | 10,880 / 10,690 | 12 / 10 | 10,880 / 10,690 | 12 / 10 | 10,880 / 10,690 |
| Cảnh báo PDN / lỗi lưới nguồn | 35 / 0 | 35 / 0 | 16 / 0 | 35 / 0 | 30 / 0 |
| Cell chồng obstruction s1 stage23 / stage36; row chồng hộp sau13 | — | 0 / 0; 0 | 95 / 0; 0 | không áp dụng | không áp dụng |
| Overflow GRT34 H/V/tổng | 0 / 0 / 0 | tổng 0 | 0 / 0 / 0 | tổng 0 | 0 / 0 / 0 |
| Phút tới36 / RAM RSS đỉnh process (GiB, số làm tròn native) | ~8,1 tổng runtime process / 2 | 10 / 3 | 16.909 / 2 | 10 / 3 | 17.425 / 2 |
| Kết luận | — | FAIL | FAIL | FAIL | FAIL |

s1 có 5 link không xác định, không bỏ khỏi mẫu số 250. Lý do đều là tâm chân **cell** trong thân macro (không chiếu cell ra biên):
- `_17036_`: `_36946_/X` trong CPU bank2; `_17274_`: `_37231_/X` trong CPU bank2.
- `_17299_`: `_37261_/X` trong CPU bank1; `net4118`: `_36946_/A1` trong CPU bank2.
- `net10416`: `_36647_/B1` trong CPU bank1, `_37231_/B1` trong CPU bank2, `_37261_/B1` trong CPU bank1.
Chi tiết link/chân/lý do ở `s1/recal-stage23.json.links[*].undefined_terminals`, CSV `s1/links.csv`.
95 cell G9 có bbox chồng hộp ở GPL; ví dụ `_22476_` y1760,571..1763,291 chồng hộp bắt đầu1762,56.
Nguồn `s1/obstruction-witnesses.json`; row chồng hộp=0 và sau legalization/repair cell chồng=0 không cứu G9 stage23.

## G1–G9 theo đúng mục 6

| Cổng | s1 | s2 | Số đo / nguồn trong R |
|---|---|---|---|
| G1 ánh xạ + netlist | PASS | PASS | 250/250; hai netlist thô trùng d, SHA b2923de8e741a56a976ebcc1adfae06c02fdb8d516bf9772e432484d3b5c0ba4; sX/measure.json:auxiliary.netlist_equivalence |
| G2 N600≤50 | CHƯA KIỂM | FAIL | s1 null (245 L); s2 217>50; sX/recal-stage23.json |
| G3 vòng≤25 | CHƯA KIỂM | FAIL | s1 null; s2 110>25; cùng nguồn |
| G4 p95≤550µm | CHƯA KIỂM | FAIL | s1 null; s2 2777,465>550; cùng nguồn |
| G5 nguồn 16 macro | PASS | PASS | bước16 không ERROR, checker25 xong, metric tổng/VGND/VPWR=0; 16/16 mỗi nguồn, 16/30 cảnh báo≤35 |
| G6 macro/tên/kết nối | PASS | PASS | 16 tên/master, tọa độ/hướng đúng resolved; 1968 chân tín hiệu giống net d23; sX/measure.json:auxiliary.macro_connectivity |
| G7 HPWL và clock≤d23 | FAIL | FAIL | s1 1,029330 / 0,983129; s2 1,066518 / 1,010425; sX/stage23-measure.json |
| G8 GRT hoàn tất/overflow0 | PASS | PASS | state_out34 có, không ERROR GRT, final Total 0/0/0; sX/measure.json:auxiliary.grt |
| G9 s1: 0 cell trong hộp GPL | FAIL | không áp dụng | 95>0; s1/measure.json:auxiliary.obstruction_stage23 |

Mục 6 quy định có cổng đo được trượt là FAIL; các cổng chưa đo đủ vẫn ghi CHƯA KIỂM, không suy PASS/FAIL từ tập con.
G5: SPECIALNETS dùng `(* vccd1)`/`(* vssd1)`, mở wildcard theo chân LEF tới đủ16 macro; không nhầm wildcard thành mất kết nối.
Tên metric nguồn là `design__power_grid_violation__count` và hai khóa hậu tố `__net:VGND`/`__net:VPWR`.
Không có metric tên overflow trong d34; dùng dòng **Final congestion report / Total** ở cùng log cho d và hai tag.
Cảnh báo đều PDN-0110; mọi dòng thêm/bớt so d16 ở `R/pdn-warning-diff.json`, nguồn/hash log nằm trong đó.
GPL HPWL cuối (DBU, chỉ đối chiếu): d `[NesterovSolve] Iter: 1610 overflow: 0.101 HPWL: 1497962219`;
s1 `[NesterovSolve] Iter: 2120 overflow: 0.100 HPWL: 1572063817`; s2 `[NesterovSolve] Iter: 1460 overflow: 0.106 HPWL: 1599208529`. G7 dùng HPWL tâm chân từ parser.
Clock dùng L1 k-nearest-neighbor hợp hai chiều + Kruskal, k=10 liên thông, 3001 sink trước CTS ở cả ba.

## Stage36 — chỉ báo cáo, không thay stage23

Nguồn `R/recalibration-b06-d36.json`, `R/baseline-extra/measure.json`, `R/sX/recal-stage36.json`, `R/sX/measure.json`.

| Đại lượng | d36 | s1 dự đoán → đo | s2 dự đoán → đo |
|---|---|---|---|
| Liên kết chức năng N600 / vòng / p95(µm) | 250 / 230 / 3016,700 | 220 / 110 / 2150 → 203 / 66 / 2747,175 | 225 / 95 / 2050 → 217 / 110 / 2772,925 |
| min / median / max / tổng L (µm) | 867.085 / 1556.720 / 5579.047 / 437069.770 | 15.500 / 1411.336 / 4613.897 / 338796.055 | 15.077 / 1360.424 / 5260.887 / 358291.112 |
| Cạnh vòng macro–macro / cell–macro / cell–cell | 126 / 56 / 50 | 2 / 29 / 36 | 2 / 61 / 48 |
| Straddle exit / center | 132 / 100 | không đăng ký riêng → 62 / 62 | không đăng ký riêng → 106 / 104 |
| Toàn chip: net >600 / net vòng / buffer | 439 / 417 / 9304 | 600 / 350 / 9000 → 171 / 39 / 9057 | 650 / 320 / 9200 → 234 / 193 / 9525 |

Mỗi tập stage36 có 500 cạnh MST: macro–macro132, cell–macro198, cell–cell170, như d36.
Stage36 L xác định đủ250 ở cả hai; CSV riêng `sX/links-stage36.csv`, CSV stage23 là `sX/links.csv`.
250 liên kết chức năng xuyên buffer; số net toàn chip là từng đoạn điện giữa cell, nên hai loại N600/vòng không đồng nhất.
Net toàn chip dùng cùng luật A, chứng nhận MST Manhattan nếu mọi cạnh đã có L-bend tránh macro; nếu không gọi nguyên Hanan/Dijkstra/MST ghim.
Tự đối chiếu 78 trường hợp chứng nhận với hàm ghim, 0 sai (`R/all-net-certificate-check.json`); đây là tự kiểm, không là rà độc lập.
Thời gian/RAM **từng bước** và hash process_stats gốc: `R/step-resources.csv`; RSS native làm tròn, không phải peak chính xác của toàn container.

## Lỗi và cách xử lý

1. Preflight runner lần đầu so RepoDigests kèm `:2.3.10`, nhưng Docker trả dạng canonical bỏ tag: assert trước khi tạo container/tag/started.
   Giữ `s1/preflight-attempt1-error.txt` và diagnosis, sửa tại3dccf9f; gọi lại riêng worker chuẩn bị đã thông báo. Tag thực tế vẫn chỉ chạy1 lần.
2. Collector phụ thử trên d bị `KeyError unithd`: site nằm trong TECH_LEFS. Giữ nguồn attempt1/stderr, đọc techlef ghim; dùng lại số script ghim đã chạy sau kiểm source hash.
3. Audit phụ nguồn ban đầu không mở wildcard SPECIALNETS nên false; giữ bản trước sửa, mở theo LEF. Không sửa hai script ghim, không chạy lại EDA.
4. Tổng hợp event host nhầm top-level `id`: schema thật là `Actor.ID`; đọc lại JSONL đã lưu, không gọi lại Docker/EDA.
Kiểm whitespace Git phát hiện dấu cách cuối dòng trong dmesg native: giữ raw trên host, commit gzip nguyên byte và hash, audit hỗ trợ đọc gzip.
`R/collector-diagnostics.txt`, các file `collector-baseline*.stderr.txt` và nguồn collector attempt1/2 giữ bằng chứng.
Không có flow nào gãy; không chạy lại tag, không tự đổi luật/ngưỡng để có số. Hai placeholder measure cũ giữ tại `sX/pre-appendix-a-measure.json`.

## Đã kiểm

- B0.6' và byte/hash script ghim; dự đoán commit trước started; config chỉ khác MACROS/FP_OBSTRUCTIONS (s1), MACROS/DIE_AREA (s2).
- Hai lượt đúng image/PDK/mount/lock/timeout/tag/marker/exit/OOM, không chồng container, không bước sau36; snapshot dmesg và event đã đối chiếu.
- Ánh xạ/function/direction/parity, SHA netlist tổng hợp, HPWL/clock/site, nguồn/kết nối16 macro, overflow và G9 theo đúng nguồn nêu trên.
- 8 hash nền sau mỗi lượt giữ nguyên; diff từ8f91846 không sửa RTL/firmware/model/SPEC/SDC/flow_t040/config nền. Không ghi vào runtime/run cũ.
- Parser/script/runner/audit đã chạy lệnh thật; số stage36/toàn chip và resource có nguồn/hash; log console/kernel gzip khôi phục đúng byte gốc.

## Chưa kiểm

- N600/vòng/p95 và thống kê L **toàn250 ở stage23 s1**: null vì5 link chưa xác định; không suy từ245 hoặc stage36.
- Rà độc lập lần2 của Codex A; audit hiện tại là người làm tự kiểm.
- RTL/chức năng make test mới, DRT, RCX, STA signoff9 góc, setup/hold ký duyệt, antenna sau DRT, LVS, KLayout DRC và Magic ứng viên.
- Không có bằng chứng ứng viên đạt(a)–(e), không báo đạt10(e).

## Ngân sách và đề xuất

Đã tiêu **soc-T047-s1:1 lần; soc-T047-s2:1 lần; 0 flow đầy đủ; 0 Magic; 0 tag khác**, không push.
Sau hai sàng lọc: **dừng**. Cả hai FAIL, giữ T042-d. Đề xuất Quân chốt T042-d và ghi(e) chưa đạt theo quyền của Quân;
nếu muốn tiếp tục hướng vùng phục vụ bank/hook thì mở đề riêng, không dùng lại tag, không mở full từ kết quả này.
Cặp macro đối mặt giảm cạnh vòng macro–macro từ126 xuống2, nhưng cell–macro và cell–cell vẫn còn29/36 (s1 stage36),61/48 (s2).
Sàng lọc ở GPL còn cho thấy L không xác định/cell chồng hộp trước legalization; mọi đổi cách sàng lọc cho lần sau cần đăng ký riêng.
Ngân sách bước sau còn **2 flow đầy đủ +1 Magic**, chưa dùng; không tự tiêu tiếp.

SANGLOC-BAOCAO: DONE
