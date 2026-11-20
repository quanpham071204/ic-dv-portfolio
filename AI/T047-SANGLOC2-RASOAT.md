**T047 — Rà soát độc lập sàng lọc lần 2, mục 10 và Phụ lục A**

Người rà: Codex A. Ngày 2026-11-20. HEAD lúc rà: 171ad961bb040d9bb6862c207bd90b47245d85dc.
Kết luận: **báo cáo khớp bằng chứng trong phạm vi rà bắt buộc; s1 FAIL, s2 FAIL**.
PASS ở cuối đánh giá tính đúng của báo cáo, không công nhận sơ đồ đạt hoặc đạt tiêu chí 10(e).

Phạm vi và phương pháp:

- Đã đọc /home/quanpham071204/soc-teleport/AI/AGENTS.md, /home/quanpham071204/soc-teleport/AI/T047-DE.md (mục 10, 5–6–9 và Phụ lục A), /home/quanpham071204/soc-teleport/AI/T047-SANGLOC2-BAOCAO.md và các chứng cứ liên quan.
- Chỉ chạy Python stdlib tự viết qua stdin và các lệnh đọc file/Git. Không import/chạy measure_t047.py, recalibrate_b06.py, collector/audit của người làm. Có đọc mã runner để kiểm cách giữ khóa.
- Không chạy docker/OpenLane/Magic; không commit/push; chỉ tạo file rà này. Không ghi NOTES vì giới hạn ghi của đề.
- Mã tính lõi độc lập đã chạy được lưu ở cuối file; các phép tính bổ sung cũng chỉ chạy qua stdin.
- Tiền tố tuyệt đối dùng để ghi file:dòng bên dưới:
  R = /home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-T047;
  U = /home/quanpham071204/soc-teleport/SoC/openlane/soc/runs;
  D = /home/quanpham071204/soc-teleport/SoC/openlane/soc/runs/soc-25mhz-T042-d;
  BC = /home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-T043/baseline;
  BC2 = /home/quanpham071204/soc-teleport/AI/T047-SANGLOC2-BAOCAO.md.

**1. Tập đo, ánh xạ và luật đầu mút tính lại độc lập**

Tự dựng hợp slew/cap trong BC/target-nets.json:324 net; lọc exempt=False và bỏ clock/from_macro trong BC/violations.csv:269 net; lọc tổng dây d42>600 µm:đúng **250**.
Dây d42 của tập này: min814,76; median1118,87; max1378,62; tổng278423,405 µm.
Không lấy danh sách liên kết trong kết quả của người làm làm nguồn chọn mẫu.

Tự đọc LEF/DEF, hợp bbox hình chân, biến đổi N/FS/FN/S, kiểm chữ ký chức năng bỏ hậu tố cỡ và hướng chân; duyệt kết nối qua buffer/inverter/delay với parity.
Các họ clkbuf/clkinv/clkinvlp/bufinv gặp ở stage36 được đối chiếu hàm A/!A từ Liberty TT trong PDK, không đoán parity từ chữ “buf”.
**250/250 liên kết ánh xạ đúng ở cả d23, s1/23, s2/23; cả ba stage36 cũng 250/250**.

123 chân tín hiệu SRAM đều chạm đúng một cạnh: Nam72/Bắc35/Tây10/Đông6; không có chân ngoài thân hoặc chạm0/2 cạnh.
Luật B tính từ bbox đã đặt và cạnh thật mà bbox chạm, không chọn cạnh gần nhất.
329 lượt đầu mút macro mỗi tập đều xác định, dịch tối đa0,53 µm; d23 có Bắc135/Nam184/Tây10.
Chứng cứ CPU bank2/din0[11] hướng FS: tâm **(1859,63;535,69)** → đầu mút **(1859,63;536,22)** ở cạnh Bắc.
Cell/IO giữ tâm, không chiếu ra biên khi tâm nằm trong macro.

Tự kiểm bộ biến đổi riêng trên d42: **1926/1926 bbox chân khớp chính xác** geometry lưu, sai số lớn nhất0 µm.
Tính lại **54/54 L đã xác định theo luật cũ** trên d23: không lệch quá1e-6 µm và cùng cờ vòng.
B0.6' được tái hiện độc lập: ánh xạ/L=250/250, N600=250≥200, vòng=230≥225.
12/12 selftest trong JSON là bằng chứng lưu đã kiểm hash; không chạy lại script ghim.

**2. Kết quả độc lập stage23**

Dijkstra trên lưới Hanan gồm tọa độ chân và góc16 macro, cấm xuyên phần trong, cho đi trên biên; Kruskal dựng MST.
Vòng khi có cạnh dài hơn Manhattan>1 µm; p95 lấy hạng ceil(0,95×250)=238.
Đối chiếu từng liên kết với ba JSON recal-stage23/nền: **750/750 trạng thái L và cờ vòng khớp**, sai số L≤1e-6 µm.

| Đại lượng | d23 | s1/23 | s2/23 |
|---|---:|---:|---:|
| Ánh xạ / L xác định | 250/250 | 250/245 | 250/250 |
| N600 toàn250 | 250 | null, CHƯA KIỂM | 217 |
| Vòng toàn250 | 230 | null, CHƯA KIỂM | 110 |
| min L (µm) | 865,1775 | null | 15,4265 |
| median L (µm) | 1557,889 | null | 1361,92675 |
| p95 L (µm) | 3015,741 | null, CHƯA KIỂM | 2777,465 |
| max L (µm) | 5584,7005 | null | 5261,5025 |
| Tổng L (µm) | 436983,539 | null | 358310,188 |
| Straddle exit / center | 132/100 | null/63 | 106/104 |
| Cạnh vòng macro–macro / cell–macro / cell–cell | 126/56/50 | toàn tập null; tập245:2/30/35 | 2/61/48 |
| HPWL chip (µm) | 1523135,4235 | 1567808,7665 | 1624451,911 |
| HPWL/d23 | 1 | 1,029329856 | 1,066518371 |
| Clock MST (µm) | 49890,923 | 49049,231 | 50411,032 |
| Clock MST/d23 | 1 | 0,983129356 | 1,010424922 |
| clk→sink xa nhất (µm) | 5967,56 | 5967,56 | 6163,52 |
| dout0→site max/median (µm),512 chân | 10,88/10,69 | 10,88/10,69 | 10,88/10,69 |

HPWL tính tâm chân trên mọi net tín hiệu, bỏ VPWR/VGND và net clock gốc.
Clock dùng đúng3001 sink, đồ thị L1 k-nearest hợp hai chiều, k=10 liên thông rồi Kruskal.
Site dùng footprint unithd từ TECH_LEF và các đoạn row sau13; không đoạn row nào chồng hộp s1. Các chân dout0 có kết nối/tải trong DEF.
Các số làm tròn tại BC2:50–63 phù hợp bảng trên.

Năm liên kết s1 chưa xác định gồm **7 lượt chân của4 cell**, không phải5 chân:

- _17036_: _36946_/X, tâm(2022,267;126,946), trong CPU bank2.
- _17274_: _37231_/X, tâm(1724,610;127,054), trong CPU bank2.
- _17299_: _37261_/X, tâm(1125,038;126,305), trong CPU bank1.
- net4118: _36946_/A1, tâm(2020,912;126,566), trong CPU bank2.
- net10416: _36647_/B1(1064,5735;129,659), _37231_/B1(1722,5825;126,674), _37261_/B1(1123,0105;125,925), lần lượt trong CPU bank1/2/1.

Nguồn R/s1/recal-stage23.json:326,364,385,1267,2494; DEF cell tại U/soc-T047-s1/23-openroad-globalplacement/soc_top.def:74898,75197,75482,75512.
Khớp BC2:66–70; không bỏ5 liên kết khỏi mẫu số.
Riêng tập245 xác định: N600=198,vòng=66,p95=2744,235 µm,tổng333812,355 µm; đây là kiểm chéo, không thay số toàn250.

**3. Cấu hình, nguồn, tắc nghẽn, G9**

Diff JSON với config d chỉ có MACROS/FP_OBSTRUCTIONS ở s1, MACROS/DIE_AREA ở s2; thuộc tính MACROS ngoài instances giữ nguyên.
Tự dựng tọa độ/hướng từ bảng mục3 rồi so DEF: đủ16, đúng từng macro ở cả hai. Die và10 hộp s1 đúng đề.
1968 chân tín hiệu macro mỗi ứng viên nối cùng net d23, không khác biệt.
Ba netlist02-yosys-synthesis/soc_top.nl.v trùng byte, SHA256:
b2923de8e741a56a976ebcc1adfae06c02fdb8d516bf9772e432484d3b5c0ba4.

G5: log16 không ERROR; cảnh báo đều PDN-0110; d/s1/s2=35/16/30.
Dòng cảnh báo ở D/16-openroad-generatepdn/openroad-generatepdn.log:48–82; hai ứng viên cùng tên log, s1:48–63,s2:48–77.
Tính lại diff cảnh báo: s1 thêm4/bớt23,s2 thêm26/bớt31; từng dòng khớp R/pdn-warning-diff.json.
SPECIALNETS có wildcard(* vccd1) trên VPWR và(* vssd1) trên VGND; mở theo LEF được **16/16 macro mỗi nguồn**.
Checker25 có state_out; ba metric power_grid_violation tổng/VGND/VPWR đều0 thật tại
U/soc-T047-s1/25-checker-powergridviolations/state_out.json:122–124 và s2 cùng dòng.

G8: state_out34 tồn tại, không ERROR GRT; “Final congestion report / Total” có H/V/tổng=**0/0/0** ở cả ba:
D/34-openroad-globalrouting/openroad-globalrouting.log:64,
U/soc-T047-s1/34-openroad-globalrouting/openroad-globalrouting.log:64,
U/soc-T047-s2/34-openroad-globalrouting/openroad-globalrouting.log:64.
Không biến metric không tồn tại thành0; dùng cùng dòng final ở ba log.

GPL HPWL cuối đúng báo cáo: d1497962219 tại log23:527;s11572063817 tại log23:708;s21599208529 tại log23:486.
Chỉ dùng đối chiếu; G7 dùng HPWL tâm chân tính độc lập.

G9: tự tính bbox cell không kể tap/endcap: s1 stage23 đúng **95**, danh sách95 trùng hoàn toàn; stage36 đúng0.
_22476_ có bbox(2092,545;1760,571;2098,525;1763,291), chồng hộp bắt đầu y1762,56:
U/soc-T047-s1/23-openroad-globalplacement/soc_top.def:60727; kết quả R/s1/measure.json:2434.
Row sau13 chồng hộp=0 thật.

**4. Lượt chạy và đăng ký trước**

SHA256 recalibrate_b06.py trong worktree, commit8f91846, commit dự đoán4a70bb9 và HEAD đều đúng:
**bf4fdcddb31c7c4d463016f484fe10f97c321ab8b35f05c947b6516b62ee2c4c**.
Các JSON đo cũng ghim đúng script_sha256 này.
Parser hiện tại:0a0af973b0e053fe76ff0fd20bf82461ffc8c271b00f5d242d438ed23f8ebc1a.
Runner/flow hiện tại và bản Git ở HEAD lúc chạy khớp hash invocation.

Commit dự đoán **4a70bb9721fb1f2780c1f84eb00e200537ba6e1b**, committer time **2026-11-20T11:08:49Z**,
là tổ tiên HEAD lúc chạy3dccf9f29d925962eede50c5988002919feb22d5.
Commit chứa prediction và hai recalibration JSON; script đã có ở tổ tiên8f91846.
4391 byte prediction đăng ký là tiền tố nguyên vẹn của4987 byte hiện tại; chỉ bổ sung hậu kiểm.
Hai JSON recalibration hiện tại trùng hoàn toàn bản ở commit dự đoán.
Nguồn R/prediction.md:5,38–43; R/s1/invocation.json:88–90 và s2 cùng dòng.

| Tag | started UTC | finished UTC | Phút | Exit/OOM |
|---|---|---|---:|---|
| soc-T047-s1 | 11:11:12.733801 | 11:28:07.244757 | 16,908516 | 0/false |
| soc-T047-s2 | 11:28:50.920723 | 11:46:16.405945 | 17,424754 | 0/false |

Cả hai dùng digest ghim37c3bd4e…c62624e, network none/pull never/memory8GiB/user1000:1000,
PYTHONDONTWRITEBYTECODE=1, đúng nhãn; nguồn/PDK ro,chỉ runs rw; timeout90m; dừng ở OpenROAD.RepairDesignPostGRT.
Đã so invocation với container-inspect-end/image-inspect, không chỉ đọc summary.
Mỗi tag đúng1 create/start/die,RestartCount0; event toàn khoảng chỉ có hai container này; s1 kết thúc trước s2 bắt đầu.
Preflight lưu tag_absent=true,Docker rỗng,đúng PDK;8 hash nền hiện tại vẫn khớp cả hai preflight.
Không có thư mục stage sau36 ở ứng viên.
Runner dòng59–61 giữ flock trong Python cha chờ subprocess ở dòng125; setsid dòng13 và worker_pid=worker_sid trong invocation phù hợp.

Dmesg trước/sau mỗi tag đều602 dòng; raw khác timestamp ISO nhưng bỏ đúng timestamp đầu dòng thì
**602/602 nội dung và thứ tự giống nhau**, không có thông báo OOM mới. Đã đọc snapshot nguyên/gzip.

**5. Stage36, số0 và hash chứng cứ**

Tính lại độc lập250 liên kết trên cả d36/s1/36/s2/36: ánh xạ/L đủ250; từng L/cờ vòng khớp≤1e-6 µm.
N600/vòng/p95 lần lượt **250/230/3016,700**, **203/66/2747,175**, **217/110/2772,925**.
Min/median/max/tổng,straddle và cạnh vòng theo loại cũng khớp BC2:103–109.
Không dùng stage36 cứu G2–G4 stage23.

Không thấy số0 thay phần chưa đo trong dữ liệu hiện hành thuộc phạm vi bắt buộc:

- R/s1/recal-stage23.json:110–120 có245 xác định,5 chưa xác định; N600/vòng/straddle_exit/thống kê L toàn250 là **null**; gates_G2_G4=null.
- R/s1/measure.json giữ cùng null; BC2:4,79–81,137 ghi CHƯA KIỂM.
- Hai pre-appendix-a-measure.json là lịch sử có stage/G1–G9=null; attempts=0 là số lượt thực tế lúc đó.
- Các số0 nguồn/overflow/row/G9 stage36 có bằng chứng raw đã kiểm.
- Điểm dễ hiểu nhầm: R/s1/measure.json:230,R/s2/measure.json:230 và stage36-measure.json:32 có clock MST=0.
  Tự đọc DEF36 thấy net gốc clk chỉ còn **một sink wire3/A** ở cả hai (sink_count=1); MST tập singleton đúng bằng0.
  Đây không phải độ dài toàn cây clock sau CTS và không dùng cho G7; G7 dùng3001 sink stage23.
- stage23/stage36-measure.json dùng luật tâm cũ có status CANNOT-VERIFY; báo cáo chỉ lấy HPWL/clock từ đó, lấy L/vòng từ recal luật A.

Đã kiểm150 mục hash/size trong evidence-manifest2, không lệch;236 đường dẫn nguồn/hash duy nhất trong các JSON chứng cứ được đọc, không lệch/thiếu.
SHA256 DEF23:

- d:306e687ebe52ab839cce9f944bc9363a68f536f71e1a21a6e62647e09b1cc342.
- s1:fde6f71e039c79843d3da740e14d0eba8ddfcb7512d7ffddd72d7ca64b33a03c.
- s2:12008b3ce4ead2772f5d2ad27dcc2e96a390eb53ddae24d84b061d970e7c55f8.

LEF SRAM:e35072ac14a991285619477f13c80fd3837e76ef7ed354ae6ab80d9232ce7a2e.
Bản báo cáo được rà:SHA256 5a4f45e475d39e649c4dfa372fd6ffece8d404413aeed0ca77a18b6952d93630.

**6. Sai lệch, lỗi chặn, chưa kiểm**

**Sai lệch cần sửa:** không phát hiện trong phép đo bắt buộc/kết luận.
BC2:50–59,78–86 khớp số độc lập; chữ số cuối do float/làm tròn3 chữ số nằm trong0,0005 µm.
Không coi stage36clock=0 hay tập245 là phép đo toàn250.

**Lỗi chặn sơ đồ:** s1 G7 FAIL vì HPWL/d23>1,G9 FAIL vì95>0;G2–G4 CHƯA KIỂM vì5 liên kết không xác định.
s2 G2/G3/G4 FAIL vì217>50,110>25,2777,465>550;G7 FAIL vì HPWL và clock đều tăng.
G1/G5/G6/G8 PASS cho cả hai;G9 s2 không áp dụng.
Theo mục6 “có cổng đo được mà trượt”, cả hai **FAIL**; phần chưa đo của s1 không xóa các cổng đã trượt.
Đề xuất dừng,giữ T042-d,không mở flow đầy đủ tại BC2:144–149 đúng mục9.
Không có lỗi chặn việc duyệt tính đúng của báo cáo.

**CHƯA KIỂM độc lập:**

- Chưa tái tính số net tín hiệu toàn chip stage36>600/vòng(439/417,171/39,234/193),chưa chạy lại chứng nhận78 ca collector; mới kiểm nguồn/hash và phân biệt với250 liên kết. Không dùng các số này quyết định G1–G9.
- Không đo lại thời gian/RAM từng process hoặc toàn container; đã kiểm marker thời gian,artifact/hash và exit/OOM lưu.
- Không chạy lại B0 Docker/image/CLI; không lấy khóa hoặc kiểm Docker hiện tại. Lịch sử giữ khóa được đánh giá qua artifact và runner đã commit, không quan sát trực tiếp ngoài bằng chứng đó.
- Không làm DRT/RCX/STA9 góc/LVS/DRC/Magic/RTL test hoặc xác nhận đạt(a)–(e).
- Không chứng minh mọi thao tác lịch sử không ghi ngoài mount; diff Git không có thay đổi file cấm từ8f91846 và8 hash nền còn nguyên.

Các giới hạn trên không thiếu phép rà tối thiểu mục10.

**Phụ lục — mã tính lõi độc lập đã chạy (Python stdlib,chỉ đọc)**

Mã đọc trực tiếp DEF/LEF/neo; JSON recal chỉ dùng ở bước so kết quả, không làm nguồn tọa độ/độ dài.
Chạy qua stdin với PYTHONDONTWRITEBYTECODE=1,không tạo file phụ. Các phép bổ sung đã mô tả được chạy riêng qua stdin.

<details>
<summary>Mã Python tính lại stage23</summary>

```python
import pathlib,re,json,hashlib,csv,math,heapq,statistics,collections,functools
ROOT=pathlib.Path('/home/quanpham071204/soc-teleport')
R=ROOT/'SoC/reports/m6-l2/soc-T047'
B=ROOT/'SoC/reports/m6-l2/soc-T043/baseline'
RUNS=ROOT/'SoC/openlane/soc/runs'
def readj(p): return json.loads(p.read_text())
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def clean(s): return re.sub(r'\\(.)',r'\1',s)
def section(t,n):
    m=re.search(r'^'+n+r'\s+\d+\s*;(.*?)^END '+n+r'\s*$',t,re.M|re.S)
    assert m,n
    return m.group(1)
def entries(t): return re.findall(r'(?:^|\n)\s*-\s+(.*?);',t,re.S)
num=r'[-+]?(?:\d+(?:\.\d*)?|\.\d+)'
lefs={}; lef_hashes={}
def loadlef(p):
    if str(p) in lef_hashes:return
    lef_hashes[str(p)]=sha(p)
    t=p.read_text()
    for m in re.finditer(r'^MACRO\s+(\S+)\s*\n(.*?)^END\s+\1\s*$',t,re.M|re.S):
        name,body=m.groups(); size=re.search(r'\bSIZE\s+('+num+r')\s+BY\s+('+num+r')',body);assert size
        pins={}
        for q in re.finditer(r'^\s+PIN\s+(\S+)\s*\n(.*?)^\s+END\s+\1\s*$',body,re.M|re.S):
            pn,pb=q.groups(); d=re.search(r'\bDIRECTION\s+(\S+)',pb)
            rects=[list(map(float,v)) for v in re.findall(r'\bRECT\s+('+num+r')\s+('+num+r')\s+('+num+r')\s+('+num+r')\s*;',pb)]
            assert 'POLYGON' not in pb,(name,pn)
            pins[pn]={'dir':d.group(1) if d else None,'rects':rects}
        lefs[name]={'size':tuple(map(float,size.groups())),'pins':pins}
def pdkpath(s): return pathlib.Path(s.replace('/pdk/', '/home/quanpham071204/m6-pdk/'))
def bbox(points):return (min(x for x,y in points),min(y for x,y in points),max(x for x,y in points),max(y for x,y in points))
def transform(x,y,w,h,o):
    if o=='N':return x,y
    if o=='S':return w-x,h-y
    if o=='FN':return w-x,y
    if o=='FS':return x,h-y
    if o=='E':return y,w-x
    if o=='W':return h-y,x
    if o=='FE':return y,x
    if o=='FW':return h-y,w-x
    raise ValueError(o)
def overlap(a,b):return min(a[2],b[2])-max(a[0],b[0])>1e-7 and min(a[3],b[3])-max(a[1],b[1])>1e-7
def inside(p,b):return b[0]+1e-7<p[0]<b[2]-1e-7 and b[1]+1e-7<p[1]<b[3]-1e-7
def center(b):return ((b[0]+b[2])/2,(b[1]+b[3])/2)
def dist(a,b):return abs(a[0]-b[0])+abs(a[1]-b[1])
class Design:
    def __init__(self,run,stage):
        self.run=run;self.stage=stage;self.cfg=readj(run/'resolved.json')
        for f in self.cfg['CELL_LEFS']:loadlef(pdkpath(f))
        for v in self.cfg['MACROS'].values():
            for f in v['lef']:loadlef(pdkpath(f))
        self.path=next(run.glob(f'{stage:02d}-*/soc_top.def'));t=self.path.read_text()
        self.unit=int(re.search(r'UNITS DISTANCE MICRONS (\d+)',t)[1])
        self.components={}
        for e in entries(section(t,'COMPONENTS')):
            n,m=e.split()[:2];q=re.search(r'\+\s+(?:PLACED|FIXED|COVER)\s*\(\s*(-?\d+)\s+(-?\d+)\s*\)\s+(\S+)',e);assert q,(n,m)
            self.components[clean(n)]=(m,int(q[1])/self.unit,int(q[2])/self.unit,q[3])
        self.io={}
        for e in entries(section(t,'PINS')):
            n=clean(e.split()[0]); q=re.search(r'\+\s+(?:PLACED|FIXED)\s*\(\s*(-?\d+)\s+(-?\d+)\s*\)\s+(\S+)',e);assert q,n
            x,y=int(q[1])/self.unit,int(q[2])/self.unit;o=q[3]
            rs=re.findall(r'\+\s+LAYER\s+\S+\s+\(\s*(-?\d+)\s+(-?\d+)\s*\)\s+\(\s*(-?\d+)\s+(-?\d+)\s*\)',e)
            pts=[]
            for v in rs:
                a,b,c,d=[int(z)/self.unit for z in v]
                for u,vv in [(a,b),(a,d),(c,b),(c,d)]:
                    u,vv=transform(u,vv,0,0,o);pts.append((x+u,y+vv))
            self.io[n]=(bbox(pts),re.search(r'DIRECTION\s+(\S+)',e)[1],clean(re.search(r'\+\s+NET\s+(\S+)',e)[1]))
        self.nets={};self.pin_net={}
        for e in entries(section(t,'NETS')):
            name=clean(e.split()[0]);conn=[]
            for a,b in re.findall(r'\(\s*(\S+)\s+(\S+)\s*\)',e.split('+')[0]):
                a,b=clean(a),clean(b);pin=b if a=='PIN' else a+'/'+b
                conn.append(pin);self.pin_net[pin]=name
            self.nets[name]=conn
        self.macros={i:self.box(i) for i,c in self.components.items() if c[0] in self.cfg['MACROS']}
        self.special=entries(section(t,'SPECIALNETS'))
        self.text=t
    def box(self,inst):
        m,x,y,o=self.components[inst];w,h=lefs[m]['size']
        return bbox([(x+u,y+v) for u,v in [transform(a,b,w,h,o) for a,b in [(0,0),(w,0),(w,h),(0,h)]]])
    @functools.lru_cache(None)
    def pin(self,p):
        if p in self.io:return self.io[p][0]
        i,pn=p.rsplit('/',1);m,x,y,o=self.components[i];w,h=lefs[m]['size'];rs=lefs[m]['pins'][pn]['rects'];assert rs,(m,pn)
        points=[]
        for a,b,c,d in rs:
            for u,v in [(a,b),(a,d),(c,b),(c,d)]:
                u,v=transform(u,v,w,h,o);points.append((x+u,y+v))
        return tuple(round(v,9) for v in bbox(points))
    def sig(self,p):
        if p in self.io:return {'function':'PORT','direction':self.io[p][1]}
        i,pn=p.rsplit('/',1);m=self.components[i][0]
        return {'function':re.sub(r'_\d+$','',m),'direction':lefs[m]['pins'][pn]['dir']}
    def terminal(self,p):
        b=self.pin(p);c=center(b);i=p.rsplit('/',1)[0] if '/' in p else ''
        if i in self.macros:
            a=self.macros[i]
            assert all(b[j]>=a[j]-1e-6 for j in (0,1)) and all(b[j]<=a[j]+1e-6 for j in (2,3)),p
            sides=[j for j in range(4) if abs(b[j]-a[j])<=1e-6]
            assert len(sides)==1,(p,b,a,sides)
            j=sides[0];v=list(c);v[j%2]=a[j];out=tuple(v)
            assert not any(inside(out,v) for v in self.macros.values()),p
            return out,'macro',dist(c,out),['W','S','E','N'][j]
        bad=[i for i,b in self.macros.items() if inside(c,b)]
        return (None,'cell',0,bad) if bad else (c,'cell',0,None)
    def mapping(self,a):
        errs=[]
        for p,s in a['signatures'].items():
            try:
                if self.sig(p)!=s:errs.append((p,'signature',self.sig(p),s))
            except KeyError:errs.append((p,'missing'))
        if errs:return errs
        start=self.pin_net[a['source']];seen={(start,0)};queue=collections.deque(seen)
        while queue:
            n,par=queue.popleft()
            for p in self.nets[n]:
                if '/' not in p:continue
                i,pn=p.rsplit('/',1);m=self.components[i][0];f=re.sub(r'_\d+$','',m).split('__')[-1]
                if not (f in ('buf','clkbuf','inv','bufinv','clkinv','clkinvlp') or f.startswith('dly')):continue
                if lefs[m]['pins'][pn]['dir']!='INPUT':continue
                for op,info in lefs[m]['pins'].items():
                    if info['dir']!='OUTPUT':continue
                    key=(self.pin_net.get(i+'/'+op),par^int(f in ('inv','bufinv','clkinv','clkinvlp')))
                    if key[0] is not None and key not in seen:seen.add(key);queue.append(key)
        return [(p,'parity/path') for p in a['sinks'] if (self.pin_net[p],a['parity'][p]) not in seen]
def mst(points,weights):
    parent=list(range(len(points)))
    def find(i):
        while parent[i]!=i:parent[i]=parent[parent[i]];i=parent[i]
        return i
    edges=[]
    for w,i,j in sorted(weights):
        a,b=find(i),find(j)
        if a!=b:parent[b]=a;edges.append((w,i,j))
        if len(edges)==len(points)-1:break
    return edges
def hanan(points,obstacles):
    xs=sorted(set(round(x,8) for x,y in points)|{round(b[j],8) for b in obstacles for j in (0,2)})
    ys=sorted(set(round(y,8) for x,y in points)|{round(b[j],8) for b in obstacles for j in (1,3)})
    nodes=[(x,y) for x in xs for y in ys if not any(inside((x,y),b) for b in obstacles)]
    index={p:i for i,p in enumerate(nodes)};adj=[[] for p in nodes]
    for axis in (0,1):
        groups=collections.defaultdict(list)
        for i,p in enumerate(nodes):groups[p[1-axis]].append(i)
        for ids in groups.values():
            ids.sort(key=lambda i:nodes[i][axis])
            for i,j in zip(ids,ids[1:]):
                p,q=nodes[i],nodes[j]
                if axis==0:
                    blocked=any(b[1]+1e-7<p[1]<b[3]-1e-7 and max(min(p[0],q[0]),b[0])<min(max(p[0],q[0]),b[2])-1e-7 for b in obstacles)
                else:
                    blocked=any(b[0]+1e-7<p[0]<b[2]-1e-7 and max(min(p[1],q[1]),b[1])<min(max(p[1],q[1]),b[3])-1e-7 for b in obstacles)
                if not blocked:
                    w=dist(p,q);adj[i].append((j,w));adj[j].append((i,w))
    pi=[index[(round(x,8),round(y,8))] for x,y in points];weights=[]
    for a,src in enumerate(pi):
        ds=[math.inf]*len(nodes);ds[src]=0;h=[(0,src)]
        while h:
            d,u=heapq.heappop(h)
            if d>ds[u]+1e-8:continue
            for v,w in adj[u]:
                nd=d+w
                if nd<ds[v]-1e-8:ds[v]=nd;heapq.heappush(h,(nd,v))
        for j in range(a+1,len(pi)):weights.append((ds[pi[j]],a,j))
    edges=mst(points,weights);assert len(edges)==len(points)-1 and all(math.isfinite(w) for w,i,j in edges)
    return edges
def straddle(ps,obs):
    return any(all(b[0]-1e-6<=p[0]<=b[2]+1e-6 for p in ps) and min(p[1] for p in ps)<=b[1]+1e-6 and max(p[1] for p in ps)>=b[3]-1e-6 for b in obs)
def stats(v):
    if not v:return None
    v=sorted(v)
    return {'min':v[0],'median':statistics.median(v),'p95':v[math.ceil(.95*len(v))-1],'max':v[-1],'sum':sum(v)}
anchors=readj(B/'target-anchors.json')
targets=set().union(*map(set,readj(B/'target-nets.json')['checks'].values()))
geom=readj(B/'42-soc-repairantennaspostdrt-geometry.json')['nets']
with (B/'violations.csv').open() as f:
    allowed={q['net'] for q in csv.DictReader(f) if q['exempt']=='False' and q['net_group'] not in ['clock','from_macro']}
candidate=targets&allowed
lengths={n:sum(geom[n]['route']['wire_um_by_layer'].values()) for n in candidate}
selected=sorted(n for n in candidate if lengths[n]>600)
assert len(selected)==250
print('SELECTION',len(targets),len(candidate),len(selected),stats([lengths[n] for n in selected]),flush=True)
def analyze(d,report):
    obs=list(d.macros.values());data={};undefined={};mapping_errors={};shift=[];side=collections.Counter();detedges=collections.Counter();alledges=collections.Counter()
    for n in selected:
        a=anchors[n];errors=d.mapping(a)
        if errors:mapping_errors[n]=errors
        pins=[a['source']]+a['sinks'];ts=[d.terminal(p) for p in pins]
        for p,t in zip(pins,ts):
            if t[1]=='macro':shift.append(t[2]);side[t[3]]+=1
        bad=[(p,t[3],center(d.pin(p))) for p,t in zip(pins,ts) if t[0] is None]
        if bad:undefined[n]=bad;data[n]={'L_um':None};continue
        ps=[t[0] for t in ts];es=hanan(ps,obs);det=False;de=collections.Counter();ee=collections.Counter()
        for w,i,j in es:
            typ='–'.join(sorted([ts[i][1],ts[j][1]]));ee[typ]+=1
            if w-dist(ps[i],ps[j])>1+1e-7:det=True;de[typ]+=1
        data[n]={'L_um':sum(w for w,i,j in es),'detour':det,'straddle_exit':straddle(ps,obs),'detour_edges':dict(de),'mst_edges':dict(ee)}
        detedges.update(de);alledges.update(ee)
    expected={a['link']:a for a in report['links']};mismatches=[]
    for n,a in data.items():
        b=expected[n]
        if (a['L_um'] is None)!=(b['L_um'] is None) or (a['L_um'] is not None and (abs(a['L_um']-b['L_um'])>1e-6 or a['detour']!=b['detour'])):mismatches.append((n,a,b))
    vals=[a['L_um'] for a in data.values() if a['L_um'] is not None]
    print('LINKS',d.run.name,d.stage,json.dumps({'mapped':250-len(mapping_errors),'mapping_error_count':len(mapping_errors),'mapping_error_sample':list(mapping_errors.items())[:2],'defined':len(vals),'undefined':undefined,'N600_subset':sum(v>600 for v in vals),'detour_subset':sum(a.get('detour',False) for a in data.values()),'L_subset':stats(vals),'macro_occurrences':len(shift),'shift_max':max(shift),'side':side,'straddle_exit_subset':sum(a.get('straddle_exit',False) for a in data.values()),'straddle_center':sum(straddle([center(d.pin(p)) for p in [anchors[n]['source']]+anchors[n]['sinks']],obs) for n in selected),'detour_edges':detedges,'mst_edges':alledges,'link_mismatches':mismatches},ensure_ascii=False),flush=True)
    return data
def hpwl_clock(d):
    clocknet=d.pin_net['clk'];total=0
    for n,pins in d.nets.items():
        if n in ['VGND','VPWR',clocknet]:continue
        ps=[center(d.pin(p)) for p in pins]
        if ps:
            b=bbox(ps);total+=b[2]-b[0]+b[3]-b[1]
    sinks=[p for p in d.nets[clocknet] if p!='clk' and d.sig(p)['direction']=='INPUT'];ps=[center(d.pin(p)) for p in sinks]
    edges={}
    for i,p in enumerate(ps):
        for w,j in heapq.nsmallest(10,((dist(p,q),j) for j,q in enumerate(ps) if i!=j)):
            edges[min(i,j),max(i,j)]=w
    es=mst(ps,[(w,i,j) for (i,j),w in edges.items()]);assert len(es)==len(ps)-1
    print('HPWL_CLOCK',d.run.name,total,len(sinks),sum(w for w,i,j in es),max(dist(center(d.pin('clk')),q) for q in ps),flush=True)
designs={}
for name,run,report in [('d',RUNS/'soc-25mhz-T042-d',R/'recalibration-b06-d23.json'),('s1',RUNS/'soc-T047-s1',R/'s1/recal-stage23.json'),('s2',RUNS/'soc-T047-s2',R/'s2/recal-stage23.json')]:
    d=Design(run,23);designs[name]=d
    print('INPUT',name,sha(d.path),len(d.components),len(d.nets),collections.Counter(c[3] for c in d.components.values()),flush=True)
    analyze(d,readj(report));hpwl_clock(d)
print('LEF_HASHES',json.dumps(lef_hashes),flush=True)

```

</details>

SANGLOC-REVIEW: PASS
