**Báo cáo đóng I5–I7: chưa có ứng viên đạt đầy đủ luật sàng lọc đã đăng ký.** H-A2 có FAIL clock theo phép đo hiện hành; H-B vẫn FAIL antenna. B600-ARE chưa có verdict hoàn chỉnh: probe 6 dừng vì annotation STA, đồng thời quan sát overflow sau ghép bằng 720. Không kết quả nào trong báo cáo này được gọi là PASS theo `gates.json`.

Phiên này chỉ đọc và phân tích bằng Python; không sửa/tạo file, không chạy Docker, OpenROAD, flow, Magic, tag hoặc commit.

Quy ước đường dẫn, với `~ = /home/quanpham071204`:

```text
R   = ~/t052-fix4-R-scratch
A5  = ~/t052-fix4-I5A-scratch
B5  = ~/t052-fix4-I5B-scratch
B6  = ~/t052-fix4-I6B-scratch
A7  = ~/t052-fix4-I7A-scratch/attempts/attempt-3
B7  = ~/t052-fix4-I7B-scratch/probe-container/probe
WA  = ~/soc-teleport-agy-t052-fix4-I4
W7A = ~/soc-teleport-agy-t052-fix4-I7A
W   = ~/soc-teleport-agy-t052-fix4-I4B
```

Đã chạy:

```bash
sha256sum ~/t052-fix4-rules-v2.md ~/t052-fix4-rules-v3.md
```

Kết quả khớp đề:

```text
efb08d2c8a96bb2eff708e975efc41c05d60a5ca988549e2d5be23499abcc06d  t052-fix4-rules-v2.md
6ce8d95c6fc7a4449052dcb33e8d2764dba7d1abde625456208ee5c4c3b35c47  t052-fix4-rules-v3.md
```

**1. Verdict và số liệu chính**

Bảng sau giữ nguyên kết quả đã đăng ký/chấm lại hợp lệ. Dấu `—` nghĩa là mục được thay thế bởi luật phiên đó.

| Ứng viên, phiên | Luật | R1 | R2 | R3 | R4 | R4′ | R5 | R6 | Tổng |
|---|---|---|---|---|---|---|---|---|---|
| A600, I5A rescore | v2/v3 | FAIL | PASS | FAIL | FAIL | FAIL | PASS | CHƯA KIỂM | FAIL |
| A560, I5A rescore | v2/v3 | FAIL | PASS | FAIL | FAIL | FAIL | PASS | CHƯA KIỂM | FAIL |
| B600, I5B | v2 | PASS | PASS | PASS | FAIL | — | PASS | PASS* | FAIL |
| B560, I5B | v2 | PASS | PASS | PASS | FAIL | — | PASS | PASS* | FAIL |
| B600, I6B | v3 | PASS | PASS | PASS | — | FAIL | PASS | PASS* | FAIL |
| B560, I6B | v3 | PASS | PASS | PASS | — | FAIL | PASS | PASS* | FAIL |
| B600-AR, I5B | v2 | PASS | PASS | PASS | FAIL | — | PASS | FAIL | FAIL |
| B600-ARE, I7B | v3; có báo cáo v2 theo thiết kế | CHƯA KIỂM | CHƯA KIỂM | CHƯA KIỂM | CHƯA KIỂM | CHƯA KIỂM | CHƯA KIỂM | CHƯA KIỂM | Chưa có verdict hoàn chỉnh |

Nguồn bảng: `A5/rescore-1/results.md:9`; `B5/results.md:5`; `B6/results.md:5`. Với ARE, các archive ghi lỗi thực thi, còn probe không chấm luật: `~/t052-fix4-I7B-attempt-1/archive.json:7`, `attempt-2/archive.json:7`, `attempt-3/archive.json:7`, `attempt-4/archive.json:7`, `attempt-5/archive.json:7`; `W/AI/T052-fix4-I7B-FIX4-OUT.md:38`.

`PASS*` là nhãn R6 lịch sử theo bộ đo lúc đó. Phát hiện dbWire sau này làm lộ giới hạn của số stub; không sửa ngược kết quả lịch sử và không dùng nhãn này để xác nhận closure hiện tại.

Đối với H-A2:

| Mục | A600 | A560 | Nguồn |
|---|---|---|---|
| R1 | 2010 khác biệt ngoài miễn trừ | 2033 khác biệt ngoài miễn trừ | `A5/rescore-1/results/A600.json:5926`; `A560.json:5940` |
| R2 | 631 cell thêm so C, đều buffer ECO; không diode clock | 717 cell thêm so C, đều buffer ECO; không diode clock | `A600.json:79450`; `A560.json:81342` |
| R3 | max\|Δ ngoài root clock\| = **0.03420330685344197 ns** | **0.03728928277269006 ns** | `A600.json:87047`; `A560.json:89971` |
| R4 v2 | 182 net vi phạm; 150 mới, 179 hết so C có 211 net vi phạm | 177 net vi phạm; 143 mới, 177 hết so C có 211 net vi phạm | `A600.json:249679`; `A560.json:252504` |
| R4′ v3 | đo 848/984; thiếu 136; vi phạm 38 | đo 934/1070; thiếu 136; vi phạm 39 | `A600.json:501837`; `A560.json:507803` |
| R5 | lỗi ECO = 0; khác biệt K1 so C = 0 | tương tự | `A600.json:250413`; `A560.json:253224` |
| R6 | coverage chiều dài 941/951, thiếu 10 | 1027/1037, thiếu 10 | `A600.json:252331`; `A560.json:255228` |

Ngưỡng R3 là **0.03 ns**, kiểm đủ **3001 lá × 3 góc × 2 cạnh**; không làm tròn trước so sánh (`~/t052-fix4-rules-v2.md:19`). Các số clock của H-A2 vượt ngưỡng thật trong phép đo đã đăng ký, không phải lỗi evaluator đã phát hiện. Điều đó chưa phải xác nhận bằng RCX.

R1 của H-A2 cần đọc đúng bản chất: Python đếm lại toàn bộ danh sách vi phạm cho thấy tất cả khác biệt ngoài miễn trừ đều mang master `sky130_fd_sc_hd__diode_2`. Diode do hai lượt repair sinh ra trùng tên tuần tự nhưng không nhất thiết là cùng cell. Đây là **artifact của việc nhận diện cell sinh tự động bằng tên**, không chứng minh cell logic nền bị dịch; tuy nhiên **R1 vẫn FAIL theo nguyên văn luật**, không được tự miễn. Sự phân biệt này đã có trong `~/ic-dv-portfolio/SoC/SO-TAY-HOC.md:3691`.

R6 của H-A2 **CHƯA KIỂM**, vì thiếu chiều dài hợp lệ làm các cận phụ thuộc còn null; không được gọi là PASS chỉ vì các subcheck khác không báo lỗi. Nguồn: `A5/rescore-1/results.md:16`; `WA/AI/T052-fix4-I5A-FIX3-OUT.md:34`.

Đối với H-B:

| Ứng viên | R1/R2/R5 | R3 | Antenna | R6 lịch sử |
|---|---|---|---|---|
| B600, I5B | không khác biệt nền ngoài 15 swap; thêm 642 buffer; R5 kiểm 642 buffer và 11 cell K1 | Δ ngoài root = 0 ns | 198 net vi phạm; 129 mới / 116 hết so C có 185 | overflow 0; cận 54S/0C; macro đạt 51/51 theo guide |
| B560, I5B | tương tự; thêm và kiểm 723 buffer | 0 ns | 210; 140 mới / 115 hết | tương tự B600 |
| B600-AR, I5B | thêm 642 buffer và 116 diode đã đăng ký; không diode clock | 0 ns | 174; 107 mới / 118 hết | FAIL hội tụ data_long; max chiều dài 641.7 µm |
| B600, I6B | giữ kết quả R1–R3/R5/R6 từ audit/STA đã niêm phong | 0 ns | R4′: đo 867/995; thiếu 128; vi phạm 39 | giữ nhãn PASS lịch sử |
| B560, I6B | tương tự | 0 ns | R4′: đo 948/1076; thiếu 128; vi phạm 45 | giữ nhãn PASS lịch sử |

Nguồn:

- B600: `B5/evaluation/B600.v2.json:6`, `:327`, `:6755`, `:6786`, `:7367`, `:7373`.
- B560: `B5/evaluation/B560.v2.json:6`, `:327`, `:7565`, `:7596`, `:8187`, `:8193`.
- AR: `B5/evaluation/B600-AR.v2.json:327`, `:7799`, `:7830`, `:8391`, `:8422`, `:8584`.
- I6B: `B6/results.md:10`, `:16`.

R4/v2 của H-B bị trộn với nhiễu do phiên GRT phụ định tuyến lại toàn chip. Không thể coi mọi net mới vi phạm là tác động của ECO; cũng không thể coi toàn bộ FAIL là giả, vì phép đo v3 trên guide giữ nguyên vẫn tìm thấy vi phạm trong tập ECO. **I5B/v2 giữ nguyên FAIL**, còn v3 chỉ áp dụng cho phép đo mới sau đăng ký (`~/t052-fix4-rules-v3.md:3`).

B600-AR giảm số net antenna nhưng làm điều kiện hội tụ data_long không đạt theo phép đo GRT của biến thể. Đây là FAIL hội tụ đã quan sát, khác với nhiễu so tập antenna. Nguồn: `B5/evaluation/B600-AR.v2.json:8422`.

Với B600-ARE, **probe 6 chỉ là probe**:

- Sau ghép guide, overflow toàn chip là **720**: met1 **521**, met2 **199** (`B7/mutation/empty-report.log:6`, `:7`, `:12`).
- STA SS báo **1059 unannotated drivers**, **7504 partially unannotated drivers** (`B7/end-to-end/sta/nom_ss_100C_1v60/annotation.rpt:1`, `:1061`).
- Guard dừng với `Probe STA annotation incomplete/invalid` (`B7/end-to-end/probe.stderr.log:14`).
- Không nâng các kiểm nội bộ đã đi qua thành PASS R1–R6. Không suy ra ARE sửa hết antenna, cũng không suy ra đã có verdict lượt thật.

**2. Bốn giới hạn của hạ tầng đo offline**

| Giới hạn | Bằng chứng và ảnh hưởng đến verdict | Phép đo cần có sau này |
|---|---|---|
| **Thiếu model antenna SRAM** | Chẩn đoán B600 tách 128 net thiếu thành **125 net thiếu gate area SRAM + 3 net local chỉ via**. A600 tương ứng **125 + 11**. Đây là giới hạn dữ liệu đầu vào; theo R4′, thiếu số vẫn khiến FAIL. Nguồn: `W7A/AI/T052-fix4-I7A-OUT.md:11`. | Cần model gate area có thẩm quyền, đúng macro/phiên bản, rồi đăng ký lại bộ đo và kiểm coverage từng pin. DRT không tự bổ sung mẫu số gate area; antenna sau DRT cũng cần model này. |
| **Chiều dài guide có độ phân giải GCell** | Footprint GCell **6.9 µm** làm số guide cũ của cả **51 nhánh macro_output** bằng **20.7 µm**. dbWire cho **21.447–32.447 µm**, **35/51** nhánh vượt **25 µm**. R6 lịch sử chưa dùng phép đo mới này. Nguồn: `W7A/AI/T052-fix4-I7A-OUT.md:23`; `A7/rescore-1/results.json:1276`. | Đo chiều dài từ hình học dây sau DRT; đo cap bằng RCX trên đúng topology cuối. dbWire dựng từ GRT hữu ích để phát hiện sai lệch nhưng chưa thay dây DRT toàn chip. |
| **STA dựng từ guide còn thiếu ký sinh** | ARE probe 6 có **1059/7504**; C/SS của attempt 4 cũng có **1059/7115**, dù C đã chạy xong. Đây là lỗi toàn vẹn phép đo, không đủ cơ sở quy suy giảm timing cho ECO. Nguồn: hai `annotation.rpt:1`, `:1061` ở B7 và `~/t052-fix4-I7B-attempt-4/raw/outputs/C/sta/nom_ss_100C_1v60/`. | Phải xử lý nguyên nhân annotation trên cả C và ứng viên, giữ đúng exemption có chứng cứ; sau DRT chạy RCX và STA với SPEF khớp topology, kiểm annotation/coverage trước khi dùng timing. |
| **Route riêng không thấy demand nền** | Child của attempt 4 route **39 net**, demand **2319**, overflow **0**, nhưng đó là trạng thái cô lập. Sau ghép trong probe 6, overflow toàn chip thành **720**. Đây là vi phạm congestion của guide ghép quan sát được; chưa phải verdict đăng ký ARE. Nguồn: `W/AI/T052-fix4-I7B-FIX4-OUT.md:17`, `:29`; `B7/mutation/empty-report.log:12`. | Cần route ECO với trạng thái capacity/usage nền được bảo toàn và kiểm toàn chip sau ghép; tiếp đó DRT, kiểm DRC/connectivity và antenna sau DRT. Overflow child không thay được overflow toàn chip. |

Đã đọc trực tiếp LEF:

```text
~/m6-pdk/volare/sky130/versions/0fe599b2afb6708d281543108caf8310912f54af/
sky130A/libs.ref/sky130_sram_macros/lef/sky130_sram_2kbyte_1rw1r_32x512_8.lef
```

Python đếm được **0 từ khóa `ANTENNA`**; SHA là `e35072ac14a991285619477f13c80fd3837e76ef7ed354ae6ab80d9232ce7a2e`. Chân `din0[11]` tại dòng **89** có `DIRECTION INPUT`, layer và rectangle, không có gate area. Diện tích kim loại pin không được dùng thay diện tích gate.

Cận zero-margin cập nhật của **B600** là **54S/35C**, trong ngưỡng **60/60** (`A7/rescore-1/results.json:1270`, `:4070`). Đây là rescore chiều dài với cap/slew lịch sử, không phải STA mới. Việc cận tổng còn trong ngưỡng **không xóa vi phạm stub**.

Tôi đã đối chiếu độc lập `A7/rescore-1/measured-lengths.json` với các `input_net` của buffer `root_group == "macro_output"` trong `~/t052-fix4-I4B-scratch/outputs/B600/40-soc-insertchannelwaypoints/insertion.json`, chuẩn hóa escape trước tra tên. Kết quả đúng **51 nhánh, min 21.447, max 32.447 µm, 35 nhánh >25 µm**. Seal của rescore kiểm lại khớp **5/5 file** theo `A7/rescore-1/output-seal.json`.

Không áp số đo I7A của B600 thành phép đo mới cho B560 hoặc B600-AR. Cũng chưa có bằng chứng để áp các số annotation của ARE/C nêu trên sang mọi phiên STA I5A/I5B.

**3. Lỗi đã gặp và cách xử lý**

Dưới đây là tiến trình sửa lỗi; các nhánh I7A/I7B chạy xen kẽ. Kết quả lượt lỗi được giữ nguyên, bản sửa dùng đăng ký mới hoặc rescore riêng.

| Mốc | Hiện tượng → nguyên nhân | Xử lý và bài học |
|---|---|---|
| **I5A-FIX2** | Resizer không ngắt được pin `_41477_/D`, lỗi `ODB-0370`: wrapper đặt blanket `dont_touch`, chặn luôn thao tác chèn hold buffer hợp lệ. | Bỏ blanket mới tạo, giữ cờ gốc; khóa placement theo status gốc và audit master/XY/orient sau lệnh. Resume repair đã niêm phong. Bài học: bảo vệ thuộc tính cần giữ, không khóa rộng hơn hợp đồng. Nguồn: `R/codexA-I5A-FIX2-OUT.md:7`, `:14`. |
| **I5A-FIX3** | `strict_segments` gặp chiều dài GRT bằng 0 rồi exception làm mất kết quả toàn ca. Lỗi thuộc coverage R6, không phải R5. | Ghi gate thiếu số là null/CHƯA KIỂM, vẫn chấm các rule khác; tổng không được PASS. Chấm vào `rescore-1`, kiểm SHA nguồn, không ước lượng thay số 0. Nguồn: `WA/AI/T052-fix4-I5A-FIX3-OUT.md:7`, `:34`. |
| **I7A-FIX1** | Hiệu chuẩn C lệch ở `rdata[3]`, `rdata[9]`: khóa tên escaped và normalized không thống nhất giữa parser. | Chuẩn hóa khóa tên net, chặn alias; giữ tolerance **0**, giữ tập hiệu chuẩn. Attempt cũ vẫn FAIL. Nguồn: `W7A/AI/T052-fix4-I7A-FIX1-OUT.md:18`, `:26`. |
| **I7B-FIX1** | Guard từ chối anchor hợp lệ `wire5099/A` trên `T052_buf_119_out`: `==` so hai SWIG proxy, không xác nhận được cùng net. | Dùng `same_net`, giữ predicate và ghi rõ anchor khi lỗi. Rà đủ **49/49 anchor**; attempt 1 giữ `FAIL_MUTATION`. Nguồn: `W/AI/T052-fix4-I7B-FIX1-OUT.md:7`, `:10`. |
| **I7A-FIX2** | Local DRT không hoàn tất; đánh SPECIAL ngoài subset nhưng vẫn giữ guide toàn chip, wrapper gom stdout nên không biết đang ở pha nào. Chưa chứng minh deadlock. | Tạm bỏ guide ngoài subset trong RAM rồi khôi phục/đối chiếu; đặt lớp routing, deadline cứng và log trực tiếp. Seed cố định chưa chứng minh tính tất định nhiều luồng. Nguồn: `W7A/AI/T052-fix4-I7A-FIX2-OUT.md:11`, `:19`, `:25`. |
| **I7B-FIX2** | `GRT-0226 Type2 ripup not type L` khi incremental từ guide nhập. Guide không đại diện đầy đủ vòng đời trạng thái FastRoute đã route xong. | Chuyển selected-route sang process mới rồi ghép với guide nguồn, kiểm nền; thêm deadline/log. Pending-ID trùng là suy luận từ source, chưa có backtrace native để khẳng định nguyên nhân sâu nhất. Nguồn: `W/AI/T052-fix4-I7B-FIX2-OUT.md:7`, `:10`, `:16`. |
| **I7A-FIX3** | Sau đo, cận vẫn null do **74 khóa tên** không khớp escape; các chiều dài thực có số dương. | Chuẩn hóa tên trong đường evaluate riêng, kiểm alias/geometry/seal; ghi rescore mới, giữ output cũ. Cận mới **54S/35C**. Nguồn: `W7A/AI/T052-fix4-I7A-FIX3-OUT.md:13`, `:17`. |
| **I7B-FIX3** | C/STA dừng vì `getDirtyNets()` trả `SwigPyObject` không iterable; ứng viên chưa chạy. | Bỏ giả định STL của Python binding; dùng Tcl/lifecycle và log native để kiểm phạm vi, thêm probe. Không biến đối tượng opaque thành tập rỗng. Attempt 3 giữ `FAIL_BINDING`. Nguồn: `W/AI/T052-fix4-I7B-FIX3-OUT.md:9`, `:20`. |
| **I7B-FIX4** | Chỉ route **39 net** nhưng export có **35133 block**. Ngoài tập chọn, rectangle giữ nguyên nhưng thứ tự đảo; không phải bằng chứng reroute nền. | Trích đúng block được chọn, giữ byte nền từ guide nguồn, kiểm extraction và splice độc lập; mở rộng probe tới mutation→route→merge→STA. Bài học: phạm vi export khác phạm vi route. Nguồn: `W/AI/T052-fix4-I7B-FIX4-OUT.md:9`, `:17`, `:25`. |
| **I7B-FIX5** | Probe ghi `write_db` vào `/proc/.../fd/...` thất bại: writer tạo file cạnh đích `.1` rồi rename, memfd không hỗ trợ hợp đồng đó. | Dùng file thường trong `/out`, kiểm SHA trước/sau handoff, giữ artifact khi lỗi. Attempt 5 giữ `NOT_EXECUTED`, probe FAIL. Nguồn: `~/t052-fix4-I7B-attempt-5/archive.json:7`; `W/AI/T052-fix4-I7B-FIX5-OUT.md:5`, `:9`. |

Sau FIX5, probe 6 đã vượt lỗi handoff và tới guard annotation; lỗi mới được giữ nguyên tại `B7/end-to-end/probe.stderr.log:14`. Không bỏ guard để chạy tiếp lượt thật.

**4. Điều đã kiểm và điều CHƯA KIỂM**

Đã kiểm trong phiên này:

- SHA luật; bảng verdict và số liệu trong JSON/Markdown; phân biệt kết quả lịch sử, rescore và probe.
- Đếm lại các loại vi phạm R1 của H-A2, phần thêm R2, các tập antenna và số clock.
- Đọc trực tiếp LEF SRAM; đối chiếu dbWire của macro_output và seal rescore như nêu trên.
- Đọc archive I7B, log tổng, annotation thô và congestion sau splice.
- Đối chiếu plan, hook hiện thực và dự đoán đóng băng.
- Đọc các mốc gốc T042-d: `29-openroad-detailedplacement/state_out.json:6`, `36-openroad-repairdesignpostgrt/state_out.json:6`, `42-soc-repairantennaspostdrt/state_out.json:6`, dưới `~/soc-teleport/SoC/openlane/soc/runs/soc-25mhz-T042-d/`. Đây là bằng chứng nền, không phải kết quả DRT của ứng viên mới.

Bằng chứng EDA đã có từ lượt trước: local DRT giới hạn của I7A attempt 3 hoàn tất, hiệu chuẩn C **29/29**, B600 **32/32**, hai `local.drc` rỗng. Nguồn: `A7/outputs/C/calibration.json:2`, `A7/outputs/B600/calibration.json:2`; đã kiểm kích thước trực tiếp của hai file DRC. Kết quả local này không thay DRT toàn chip.

**CHƯA KIỂM:**

- DRT toàn chip và closure DRC/connectivity của ứng viên cuối.
- RCX và STA trên ký sinh đã trích, khớp topology cuối.
- Magic.
- Antenna sau DRT với coverage đầy đủ, gồm các chân SRAM thiếu model.
- Pin access của SRAM và closure kết nối macro.
- STA hợp lệ đầy đủ của ARE trên các góc đã đăng ký; probe hiện dừng ở annotation.
- Verdict hoàn chỉnh B600-ARE của lượt thật.
- Mô hình hiệu chuẩn GRT→RCX và **PASS theo `gates.json`**.

Chính sách gates yêu cầu thiếu mẫu/biên hiệu chuẩn thì giữ UNKNOWN và chặn full1; không thể thay bằng cận zero-margin offline (`W/SoC/reports/m6-l2/soc-T052/gates.json:920`).

**5. Hồ sơ quyết định `plan.json:529` — dành cho Quân**

Nguyên văn [plan.json:529](/home/quanpham071204/soc-teleport-agy-t052-fix4-I4B/SoC/reports/m6-l2/soc-T052/plan.json:529):

```json
      "step_ids": [
        "SoC.InsertChannelWaypoints",
        "Odb.DiodesOnPorts",
        "Odb.HeuristicDiodeInsertion",
        "OpenROAD.RepairAntennas",
        "OpenROAD.ResizerTimingPostGRT",
        "SoC.STAMidPNR3Corner"
      ],
```

Hook hiện thực hiện tại là:

```python
Substitutions = {'+OpenROAD.RepairDesignPostGRT': InsertChannelWaypoints,
                 'OpenROAD.STAMidPNR-3': STAMidPNR3Corner,
                 'OpenROAD.STAPostPNR': FinalSTA}
```

Nguồn: [flow_t052.py:205](/home/quanpham071204/soc-teleport-agy-t052-fix4-I4B/SoC/openlane/soc/flow_t052.py:205). Mã còn kiểm chuỗi step thực bằng chuỗi plan đã đóng băng tại dòng `211`.

Như vậy plan đặt insertion **trước DiodesOnPorts, RepairAntennas và ResizerTimingPostGRT**. H-B chạy K1 qua các bước đó trước, đóng băng `K1_39`, rồi mới chèn data ECO **sau bước 39**; không chạy lại chuỗi repair/resizer đó sau insertion. Xung đột đã được ghi từ thiết kế: `R/codexB-I4-THIETKE.md:51`.

| Nội dung | (i) Giữ plan, bỏ H-B khỏi phương án thực thi | (ii) Amendment có đăng ký, cho phép insertion sau bước 39 |
|---|---|---|
| Hệ quả | H-B chỉ còn bằng chứng thí nghiệm offline. H-A2 hiện cũng chưa cung cấp ứng viên đạt đầy đủ. | H-B trở thành phương án có thứ tự flow mới được cho phép; amendment tự nó không giải quyết FAIL vật lý hoặc thiếu số đo. |
| Rủi ro với dự đoán đóng băng | Giữ nguyên hợp đồng cũ; vẫn không được sửa dự đoán cũ để phản ánh kiến thức đã thấy sau I5–I7. | Đổi thứ tự sau khi biết kết quả tạo nguy cơ lựa chọn hậu nghiệm. Phải ghi rõ đây là amendment sau quan sát, không trình bày như đã dự đoán trước. |
| Phải đăng ký lại | Nếu mở ứng viên/wrapper/phép đo mới: đăng ký riêng input, mã, phương pháp, C, tập net, stop condition và phép chấm trước khi chạy. Không sửa ngược pre-spec đã có. | Đăng ký amendment với lý do, thứ tự hook, biên chạy, lineage và SHA plan/mã; đăng ký ứng viên, đối chứng C cùng quy trình, repair/meter, model SRAM nếu bổ sung, tập net, tham số, guard và tiêu chí dừng. |
| Quan hệ với lịch sử | Giữ các verdict và dự đoán cũ nguyên trạng. | Giữ `prediction.md`, plan và kết quả cũ làm hồ sơ lịch sử; lập dự đoán/đăng ký mới dẫn chiếu amendment, phân biệt số đã biết và điều còn dự đoán. |
| Việc cần Quân đồng ý riêng | Bất kỳ tag mới, full flow hoặc Magic. | Amendment về plan cần Quân quyết; tag, full flow và Magic vẫn cần đồng ý riêng, không được suy ra từ việc chấp nhận amendment. |

**Rủi ro FAIL đã biết trước khi cân nhắc lựa chọn (ii):** phép đo dbWire của B600 có **35/51 stub vượt 25 µm**, và **125 net SRAM thiếu model antenna**. Cho phép đổi hook không miễn các điều kiện này. Nguồn: `A7/rescore-1/results.json:1276`; `W7A/AI/T052-fix4-I7A-FIX3-OUT.md:30`.

Ngoài ra, probe ARE hiện còn congestion và annotation chưa khép kín như đã báo ở trên. Bước repair sau DRT có gọi cả `repair_antennas` và `detailed_route`; không thể xem đó là một kiểm đọc đơn giản được tự động cho phép (`W/SoC/openlane/soc/repair_antennas_post_drt.tcl:43`).

`prediction.md` xác định các tài liệu đóng băng trước tag và phân biệt ước lượng chủ quan với số đo: [prediction.md:3](/home/quanpham071204/soc-teleport-agy-t052-fix4-I4B/SoC/reports/m6-l2/soc-T052/prediction.md:3). Tôi không chọn thay Quân giữa hai phương án và không đề nghị sửa `gates.json` hoặc bất kỳ ngưỡng nào.

**6. Bài học bổ sung cho SO-TAY-HOC**

Đã đối chiếu L76/L77 tại `~/ic-dv-portfolio/SoC/SO-TAY-HOC.md:3691` và `:3710`. Các ý dưới bổ sung phần chưa có, không lặp lại bài học dont_touch, escape, GCell, thiếu model hoặc probe binding:

- **Phạm vi route và phạm vi export là hai hợp đồng khác nhau.** File guide có thể chứa cả dữ liệu nền từ DB dù router chỉ xử lý tập được chọn; cần kiểm riêng hình học, thứ tự biểu diễn và byte nguồn. Nguồn: `W/AI/T052-fix4-I7B-FIX4-OUT.md:19`.
- **Đánh giá ECO phải giữ cả môi trường cạnh tranh tài nguyên.** Route cô lập có thể sạch congestion trong child nhưng không phù hợp khi ghép nền; phép chấp nhận phải xét toàn chip. Nguồn: cùng báo cáo, dòng `29`.
- **Đối chứng chạy xong chưa chứng minh bộ đo hợp lệ.** C cũng có thể thiếu annotation; cần kiểm tính đầy đủ ký sinh trước khi diễn giải chênh lệch timing. Nguồn: cùng báo cáo, dòng `46`.
- **File tạm phải đáp ứng giao thức ghi của công cụ.** Khả năng ghi byte vào memfd không chứng minh writer tạo sibling rồi rename sẽ hoạt động; kiểm hợp đồng filesystem và tính toàn vẹn handoff. Nguồn: `W/AI/T052-fix4-I7B-FIX5-OUT.md:5`.
- **Amendment sau quan sát cần giữ lịch sử dự đoán.** Kết quả thí nghiệm có thể làm cơ sở cho quyết định mới, nhưng không được biến quyết định mới thành lời dự đoán trước chạy. Nguồn hợp đồng: `W/SoC/reports/m6-l2/soc-T052/prediction.md:3`.

**Đính chính sau rà soát (Claude, theo `codexA-DONG-RASOAT.md`)**

- Sửa dẫn dòng: thông báo lỗi guard nằm ở `B7/end-to-end/probe.stderr.log:14`, không phải `:8`. Claude đã kiểm lại.
- Bổ sung kết quả R4′ mới nhất, đo bằng I7A:
  - B600: đo 870/995, thiếu 125, vi phạm 39.
  - C: đo 228/353, thiếu 125, vi phạm 13.
  - Cả hai đều FAIL R4′.
  - Nguồn: `W7A/AI/T052-fix4-I7A-FIX3-OUT.md:25`.
- Danh sách CHƯA KIỂM bổ sung hai mục:
  - R6 của A600/A560;
  - phép đo dbWire cho B560 và B600-AR.

DONE-codexB-DONG