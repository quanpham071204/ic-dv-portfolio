# T044-H2 — rà độc lập đề giảm tải diode

KẾT QUẢ: PASS về nội dung đề; chưa đủ hồ sơ để khởi chạy.
Đề đã có các mục bắt buộc của T044-YEUCAU; phép bác giả thuyết tải diode đúng bằng số.
10→0 là một biến can thiệp được đề xuất; chưa có runner/resolved diff H2 để xác nhận thực thi.
Có prediction định lượng trong đề; chưa có commit prediction trước started để kiểm theo D4.
Ngân sách và tài nguyên được quy định đúng; nhánh H2 và hồ sơ trước chạy còn phải hoàn tất.
Không phát hiện cơ chế bị cấm trong đề/script phân tích đã đọc; không xác nhận toàn bộ lịch sử thao tác.
Phiên rà dùng 0 probe, 0 full; không chạy OpenLane, OpenROAD hoặc Docker, không commit.
Đây là rà độc lập, không thay quyết định cho chạy của Claude và không công nhận đạt (e).

## 1. Phạm vi và nguồn thực sự đã đọc

Đọc `AI/AGENTS.md`, `AI/T044-YEUCAU.md`, toàn bộ `AI/T044-H2-DE.md`; đối chiếu `AI/T043-YEUCAU.md`, khuôn `AI/T042-DE.md`, báo cáo T042/T043, mục “Rà độc lập probe2 theo D4” trong `AI/T043-RASOAT.md`, L52–L59 và tiêu chí 10 của SPEC. Đã đọc bàn nhóm và LOCK; không ghi NOTES/TASKS/LOCK vì người dùng chỉ cho ghi file rà này.

Mốc rà: ngày 2026-11-18; worktree hiện tại HEAD `29c67c5`. SHA-256 đề H2: `4a7725bbc43d6b5703cf59cfa17e2efca2b4724bcecd507cfb421c416e68bb7a`; yêu cầu: `d502f78fcc342c0a8cdb45b907aab1edfe279b84d3cccc2165f2160def131b75`.

Hồ sơ `SoC/reports/m6-l2/soc-T044-H2/` **không có trong worktree hiện tại**, nhưng có tại [worktree H2](/home/quanpham071204/soc-teleport-H2/SoC/reports/m6-l2/soc-T044-H2/summary.json). Đề ở hai worktree trùng từng byte. Đã đọc script `analyze_readonly.py`, CSV/JSON và tự tính bằng Python riêng chạy trong bộ nhớ; không chạy/import script người làm vì script đó ghi lại nhiều file.

Tự kiểm SHA-256 đủ **28/28 nguồn** trong [input-sha256.json](/home/quanpham071204/soc-teleport-H2/SoC/reports/m6-l2/soc-T044-H2/input-sha256.json), không sai mục nào. Manifest này ghi nguồn đầu vào, không phải manifest đầy đủ cho tất cả đầu ra. Script phân tích SHA `ad50ae8a27fae77bd555dc8c278886c704dff30c12ed16911cc69c38e57c059b` chỉ đọc dữ liệu, tính toán và xuất báo cáo, không có lời gọi EDA/container.

`d3-notes.md` hiện **có ở worktree đang rà** và đã đọc; việc đề nói thiếu file trong worktree H2 là đúng với vị trí đó. D3 vẫn chỉ là sàng lọc, không phải STA/routing sau chèn đệm. Không cần bổ sung cơ chế H3 vào H2 vì đã tìm được file D3.

## 2. Đối chiếu từng mục bắt buộc

| Yêu cầu T044 | Vị trí trong đề H2 | Kết luận rà |
|---|---|---|
| Đo/phân loại nền theo nhóm trước lượt đầu; commit cùng giả thuyết, prediction trước started | Nền chín góc; bước 1, dòng 136–155; bước 4, dòng 222 | Có đủ yêu cầu. Đo hiện tại là phân tích báo cáo/bản trích cũ; query ODB, Cin còn thiếu, target/protected toàn chip và commit vẫn là việc trước chạy. |
| Mỗi lượt một thay đổi, cha rõ, tag mới dùng một lần | Mở đề; bước 2 và 5 | Cha d; chỉ margin GRT 10→0; tag `soc-T044-H2-1`, `soc-T044-H2-2`. Chưa có config/runner H2 để kiểm diff thực tế. |
| Probe trên snapshot d, cổng net bảo vệ không đổi, DRT hoàn tất, không GRT/DRT lỗi; gãy thì chưa kiểm | Bước 2–4 | Có, còn yêu cầu audit/abort trước DRT, kiểm master/vị trí/hướng/nguồn chứ không chỉ dont_touch. |
| Hold chín góc, antenna/routing DRC/KLayout 0, LVS khớp mỗi full; L54/L55 | Bước 3–5; mục Đạt/dừng | Có; kiểm trên kết quả cuối đúng bản, giữ exit gốc, marker/mtime/kernel, không mượn số d. Probe ghi KLayout/LVS chưa kiểm là phù hợp. |
| Điều cấm T043 §6 và API nội bộ/ECO không công khai | Các nhánh bị loại; cuối bước 2; dòng 275–278 | Đã liệt kê đủ; không đưa cơ chế bị cấm vào phép thử đã chọn. |
| Tách đã kiểm/chưa kiểm, không báo đạt khi chưa chạy | Mở đề, bước 3–4, mục cuối | Có; prediction được gọi đúng là dự đoán, Cin thiếu không bị ép về 0. |

Ngoài sáu mục này, đề giữ đúng mục tiêu (e), chín góc, giao thực tế với tập 208 tên chỉ cho slew; giữ (a)–(d), Magic ngoài macro trên chính GDS ứng viên, điều kiện dừng chung và bộ hồ sơ nộp. EXPERIMENTS được nêu cho giai đoạn thực hiện; chưa sửa ở giai đoạn soạn/rà không phải thiếu sản phẩm cuối. Nguồn yêu cầu: [T044-YEUCAU](/home/quanpham071204/soc-teleport/AI/T044-YEUCAU.md:43), [tiêu chí 10](/home/quanpham071204/soc-teleport/SoC/SPEC.md:431).

## 3. Tái tính Liberty: bác giả thuyết ban đầu là đúng

Đã đọc trực tiếp ba Liberty HD trong `/home/quanpham071204/m6-pdk/sky130A/libs.ref/sky130_fd_sc_hd/lib/`. Đơn vị `capacitive_load_unit` là **1 pF**, không phải fF. `DIODE_CELL` trong resolved d là `sky130_fd_sc_hd__diode_2/DIODE`. Cả ba Liberty này chỉ có cell diode `diode_2`; không thấy `diode_1` trong ba file đã kiểm.

| PVT | Cin scalar / fall / rise, pF | 12 × scalar, pF | 20 × scalar, pF | 20 × max ba trường, pF | Số diode đầu tiên vượt 0,02756: scalar / max |
|---|---|---:|---:|---:|---:|
| TT | 0,000878 / 0,000857 / 0,000900 | 0,010536 | 0,017560 | 0,018000 | 32 / 31 |
| SS | 0,000981 / 0,000955 / 0,001007 | 0,011772 | 0,019620 | 0,020140 | 29 / 28 |
| FF | 0,000788 / 0,000772 / 0,000805 | 0,009456 | 0,015760 | 0,016100 | 35 / 35 |

Công thức kiểm: `Cdiode = N × Cin`; số nhỏ nhất vượt nghiêm ngặt giới hạn là `floor(0,02756 / Cin) + 1`. Đã dùng Decimal và thử từng N nguyên, không chỉ chép bảng kết quả H2. Toàn bộ bảng khớp đề.

Nguồn trực tiếp: [TT scalar](/home/quanpham071204/m6-pdk/sky130A/libs.ref/sky130_fd_sc_hd/lib/sky130_fd_sc_hd__tt_025C_1v80.lib:57191), [SS scalar](/home/quanpham071204/m6-pdk/sky130A/libs.ref/sky130_fd_sc_hd/lib/sky130_fd_sc_hd__ss_100C_1v60.lib:57193), [FF scalar](/home/quanpham071204/m6-pdk/sky130A/libs.ref/sky130_fd_sc_hd/lib/sky130_fd_sc_hd__ff_n40C_1v95.lib:57781). Fall ở sau scalar hai dòng; rise lần lượt ở 57207, 57209, 57797. Liberty SRAM TT đặt `max_capacitance = 0,02756 pF` cho bus `dout0` và `dout1` tại [dòng 150](/home/quanpham071204/m6-pdk/sky130A/libs.ref/sky130_sram_macros/lib/sky130_sram_2kbyte_1rw1r_32x512_8_TT_1p8V_25C.lib:150) và dòng 389. Resolved d dùng Liberty macro TT đó cho mọi góc; đây không phải characterization macro SS/FF.

Ngay trường hợp 20 diode với Cin lớn nhất SS chỉ có **0,02014 < 0,02756 pF**, còn cách giới hạn 0,00742 pF. Vì thế câu “riêng tải 12–20 diode đã vượt giới hạn chân macro” sai về số. Phép bác trong đề đúng. Không suy ra tổng tải sạch: C dây và tải khác vẫn có thể làm vượt; cũng không dùng giới hạn output macro cho mọi driver cell thường.

## 4. Tự đếm báo cáo, net và tải

Đã parse riêng hai bảng `max slew`/`max capacitance` trong **chín checks.rpt cuối của d** ở `runs/soc-25mhz-T042-d/53-openroad-stapostpnr/`; từng file trùng byte bản lưu T043. So cả tập pin/limit/actual với `baseline/violations.csv`, số hàng/chân khác nhau với metric trong state_out cuối, và lấy giao tên với `exceptions.json` thay vì trừ cứng 208.

| Góc | Slew thô / ngoài ngoại lệ | Cap | Setup ns | Hold ns |
|---|---:|---:|---:|---:|
| nom_tt | 210 / 2 | 228 | 11,834249471 | 0,223063574 |
| nom_ss | 455 / 247 | 229 | 5,288242882 | 0,707657064 |
| nom_ff | 208 / 0 | 226 | 14,631578141 | 0,041751492 |
| min_tt | 208 / 0 | 116 | 12,119859237 | 0,231463077 |
| min_ss | 382 / 174 | 118 | 5,784802134 | 0,732031789 |
| min_ff | 208 / 0 | 114 | 14,881303722 | 0,051286532 |
| max_tt | 218 / 10 | 283 | 11,640466698 | 0,207313950 |
| max_ss | 559 / 351 | 284 | 4,992063793 | 0,685482357 |
| max_ff | 208 / 0 | 282 | 14,402598632 | 0,030384363 |

Khớp đủ chín hàng đề. Mỗi góc có đúng 208 tên giao ngoại lệ slew, không miễn cap. Metric setup/hold violation count đều 0; đây là số trong báo cáo đã lưu, không phải STA chạy mới hoặc mọi đường logic có thể có. Worst actual ngoài ngoại lệ là slew **1,247115 ns** (`wire182/A`, max_ss); worst cap **0,286196 pF** (`wire3499/X`, nom_ss).

Sau đó dùng mapping pin→net trong CSV đã đối chiếu và **tự đếm chân có master diode trong JSON geometry**, không chỉ tin trường `diodes`:

- max_ss slew: **351 chân / 108 net**, **87/108 = 80,56%** net có diode; 312 chân lỗi trên các net này, gồm 188 chân DIODE.
- max_ss cap: **284 chân / 284 net**, **248/284 = 87,32%** net có diode. “87% net vi phạm” chỉ đúng khi chỉ rõ tập cap/max_ss.
- Hợp net lỗi chín góc sau loại ngoại lệ slew: **324 net**, gồm **273 có diode, 51 không**. Số diode lớn nhất **17 trên net10186**. Có 10 net mang từ 12 diode trở lên; không có net 20 diode trong tập này. Bản trích geometry chỉ có 334 net, không phải toàn chip.
- Với 51 output macro cap lỗi max_ss: **49 net × 1 diode, 2 net × 0**. Trừ scalar Cin diode SS khỏi actual của từng hàng thì **46/51 còn vượt, 5/51 xuống dưới hoặc bằng giới hạn**. Khớp đề; đây là giả định dây không đổi, không phải kết quả tháo diode/STA mới.

Nguồn: [violations.csv](/home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-T043/baseline/violations.csv:1), [geometry stage42](/home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-T043/baseline/42-soc-repairantennaspostdrt-geometry.json:1), [ngoại lệ](/home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-T043/baseline/exceptions.json:1). Số diode theo net/kết nối vẫn có nguồn gốc là bản trích ODB cũ; phiên này không query ODB độc lập. Tổng 2.499 diode/9.304 buffer là số hồ sơ nền, chưa được đếm lại trực tiếp từ ODB.

Đã đọc lại ba SPEF cuối d: `*C_UNIT 1 PF`, `PIN_CAP NONE`. Ở max RC/SS:

| Net | Driver theo bản trích | Diode | C dây pF | Cin đã biết pF | C diode pF | C diode/(C dây+Cin) |
|---|---|---:|---:|---:|---:|---:|
| `_16400_` | `_36213_/X`, a221o_4 | 11 | 0,193091 | 0,012852 | 0,010791 | 5,2398% |
| `g_cpu_sram.u_cpu_ram.rdata[26]` | `_36358_/X`, a22o_4 | 15 | 0,222992 | 0,018354 | 0,014715 | 6,0971% |

Khớp các tỷ lệ 5,24% và 6,10% trong đề. Đây là driver cell thường. Hai hàng không thiếu Cin; toàn tập **125/324 net** còn thiếu Cin trong bản trích pin-loads, cũng khớp đề. Không xem giá trị thiếu là 0 hoặc gọi tỷ lệ ở hàng thiếu là tỷ lệ trên tổng tải đầy đủ.

Chiều dài cũng cần nói rõ đại lượng: trong bản trích 324 net, tổng đoạn dây theo lớp lớn nhất là **1.378,62 µm**, còn hai ví dụ trên là 1.239,02 và 1.208,00 µm. Vì vậy phiên rà không xác nhận mô tả “dây 1,4–1,6 mm” như một phép đo chung của tập này. Số này không ảnh hưởng phép bác tải diode; hình học vẫn chưa được query độc lập từ ODB.

## 5. Phép thử 10→0: có cơ sở, cô lập biến còn cần chứng cứ thực thi

Resolved d xác nhận margin GRT **10**, **8** vòng; ngưỡng dây **300 µm**, CTS **1000 µm**, heuristic diode **false**, post-DRT tối đa **4** vòng/margin **0**. T040 dùng biến `POST_DRT_ANTENNA_MARGIN` riêng, nên chỉ đổi `GRT_ANTENNA_MARGIN` không trực tiếp đổi margin hậu DRT. Nguồn: [resolved d](/home/quanpham071204/soc-teleport/SoC/openlane/soc/runs/soc-25mhz-T042-d/resolved.json:1), [T040 Tcl](/home/quanpham071204/soc-teleport/SoC/openlane/soc/repair_antennas_post_drt.tcl:31).

Đã đối chiếu body Tcl của binary lưu ở T040: `repair_antennas` nhận diode cell, `-iterations`, `-ratio_margin`; không có cờ jumper/xóa diode trong wrapper này. Trích script OpenLane truyền đúng biến margin vào lệnh rồi legalize/GRT. Nguồn: [body đã lưu](/home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-T040/openroad-command-bodies.txt:8), [script trong image đã trích](/home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-T040/image-source-excerpts.txt:236).

Tra thêm nguồn upstream **đúng commit edf00dff**: PAR/PSR dùng ngưỡng rule nhân `(1 - margin/100)`. Margin 10 dùng 0,9 lần rule; margin 0 dùng đúng rule. Vì thế đây là bỏ dự phòng sửa, không sửa/nới rule vật lý cuối. CAR/CSR không có cùng tham số margin trong các hàm đã đọc. Nguồn: [AntennaChecker.cc](https://raw.githubusercontent.com/The-OpenROAD-Project/OpenROAD/edf00dff99f6c40d67a30c0e22a8191c5d2ed9d6/src/ant/src/AntennaChecker.cc).

Nguồn cùng commit cho thấy đường sửa chèn diode, legalize và cập nhật route/guide. Nó không chứng minh có một cờ antenna jumper công khai trong wrapper đang dùng, cũng không bảo đảm giảm margin luôn giảm tổng diode sau reroute/T040. Đề thu hẹp đúng mức. Nguồn: [RepairAntennas.cpp](https://raw.githubusercontent.com/The-OpenROAD-Project/OpenROAD/edf00dff99f6c40d67a30c0e22a8191c5d2ed9d6/src/grt/src/RepairAntennas.cpp), [GlobalRouter.cpp](https://raw.githubusercontent.com/The-OpenROAD-Project/OpenROAD/edf00dff99f6c40d67a30c0e22a8191c5d2ed9d6/src/grt/src/GlobalRouter.cpp). Không chạy lại binary/help hoặc xác thực ELF trong phiên rà.

Chọn snapshot trước GRT antenna là đúng: `37-odb-diodesonports/state_out.json` trỏ ODB và SDC stage36, không phải ODB42 đã có diode. Đã kiểm file snapshot tồn tại: ODB 53.801.972 byte, SHA `6587e8eca8e180bcfd8f7980f43ecb9f8a2fd5a40f6be6b6eb0bb5921d81d915`; SDC SHA `84ed30f1a144edd9e551f92484d976ab3b281131a0f4fba7a5958f6367290a9f`. Có `after_grt.guide` cạnh ODB36. Chưa kiểm nội dung guide/diode DB36; state không có trường guide riêng. Đề đã yêu cầu xác minh chuỗi input công khai hoặc dừng, không mặc định sửa được bằng guide cũ.

**Kết luận cô lập biến:** ở mức thiết kế thí nghiệm, có đúng một tham số can thiệp. Việc giữ resizer/DRT/T040 chuẩn có thể kéo theo thay đổi downstream; đó là tác động cần đo, không tự động là biến can thiệp thứ hai. Tuy nhiên, chưa có runner H2, input/resolved diff, danh sách step hoặc audit thực thi nên chưa thể xác nhận phép chạy đã cô lập một biến. Khi triển khai phải giữ cả các bước chuẩn trung gian đến RCX, không dùng chữ “đuôi chuẩn” để tự bỏ bước, thay ký sinh hoặc bỏ signoff; không thêm freeze/repair để vượt audit. Bảo vệ net là cổng kiểm, không được biến thành cơ chế sửa thứ hai.

## 6. Prediction có số, nhưng mốc D4 chưa thể xác nhận

Đề bước 3 đã ghi trước các số có thể chấm:

- Tổng diode sau GRT **<2.169**, cuối T040 **≤2.498** so d 2.499; không nhận chỉ giảm trước T040.
- Slew/cap không tăng ở từng góc; max_ss **≤350/≤283**; ít nhất một chân chức năng có ratio giảm **≥1%**, không chỉ mất hàng DIODE.
- Worst slew **≤1,30 ns**, worst cap **≤0,30 pF**; setupmin **≥4 ns**, holdmin **≥0,005 ns**, **0** path âm mỗi góc.
- Buffer **9.204–9.404**; net bảo vệ, clock, macro/khuôn, mất neo/đổi parity đều **0**; antenna/routing DRC cuối **0**, không GRT/DRT lỗi.

Đó là prediction định lượng, không phải chỉ nhắc mục tiêu 0/0. Căn cứ định tính “lợi ích kỳ vọng nhỏ” phù hợp hai phép tính tải; không có công thức từ Liberty suy ra chắc chắn giảm ≥1 chân hoặc ≥1% ratio. Các ngưỡng này là giả thuyết thực nghiệm có thể sai, đúng như đề tự ghi. Metric 2.169 ở GRT d là bộ đếm process; đề đã phân biệt với **tổng DB** cần đo. Phiên rà chưa đếm tổng DB ở GRT để coi 2.169 là tổng nền đã xác minh.

**Chưa đạt bằng chứng thời gian theo D4:** đề và hồ sơ H2 hiện còn untracked ở worktree H2, chưa có commit prediction/started/invocation H2 để so. Điều này phù hợp giai đoạn cấm commit hiện tại, nhưng không được nói “đã thỏa committer time trước started”. Bước 1/4 đã yêu cầu commit riêng trước từng probe/full; phải hoàn tất khi được giao thực hiện, gồm số target chính xác và hash/config/runner. Phiên rà không commit thay.

## 7. Ngân sách, tài nguyên và điều cấm

**Về đề:** tuân thủ trần **6 probe, 2/hướng; 4 full toàn T044**. H2 chỉ xin một probe và tối đa một full do Claude phân bổ; suất probe thứ hai không được tự dùng. Chuỗi đuôi trên snapshot d được khai báo tính một probe, không có tổng hợp/floorplan/place/CTS từ đầu hoặc signoff GDS; không thấy căn cứ phải tính nó thành full chỉ vì có DRT/RCX/STA. Mọi lượt lỗi/resume sửa thiết kế đều phải vào ngân sách; không có lượt cứu ngầm.

Đề ghi đủ `:ro` cho nguồn ODB/PDK, `--network=none --pull=never --memory=8g`, tối đa hai container đo/probe; một full qua `flock ~/.openlane.lock`, có phân bổ/thứ tự của Claude; Magic không chạy cùng bất kỳ flow; image ghim, WSL, overlay 0, 4 jobs. Số jobs khớp runner T042. Không phát hiện đề cho phép chạy vượt ngân sách hoặc lấy hạn mức T043 thay T044.

**Các việc chưa hoàn tất, chặn việc coi đề là lệnh sẵn sàng chạy:**

1. **Nhánh cục bộ:** `git worktree list` cho thấy H1/H2/H3 cùng HEAD gốc `d791c9a85c3d9f2bd494635cb919c9f74ee545e1`, nhưng cả ba đang detached HEAD. H2 chưa thỏa phần “nhánh cục bộ riêng” của T044. Tên thư mục `-H2` thay ví dụ `-G2` không phải lỗi kỹ thuật; cần có nhánh H2 trước commit/thực hiện. Không tự sửa nhánh trong phiên rà này.
2. **Runner/cấu hình:** chưa có runner H2 để kiểm chỗ gắn ổ, đường ghi, giới hạn RAM, khóa chung và diff một biến. Không thể lấy [run_t042.sh](/home/quanpham071204/soc-teleport/SoC/openlane/soc/run_t042.sh:12) nguyên trạng làm bằng chứng tuân thủ: runner cũ gắn PDK và cả SoC không có `:ro`, không tự lấy khóa chung hoặc đặt giới hạn 8g của probe. Đề đã nói phải kiểm runner H2; việc đó vẫn chưa làm.
3. **Hồ sơ và phân loại:** cần đưa đủ bằng chứng H2 vào gói bàn giao/worktree được duyệt, hoàn tất Cin/target/protected từ DB và commit prediction. Hiện người chỉ đọc worktree này sẽ không mở được đường dẫn tương đối tới thư mục báo cáo H2 trong đề. Không gọi đây là số bịa vì đã tìm thấy và kiểm hash tại worktree H2.
4. **Điều phối thực tế:** chưa có sổ ngân sách chung/slot container/lịch Magic của thời điểm chạy để kiểm độc lập. Không chạy Docker để xem container. Hai tag dự kiến chưa có thư mục tại main hoặc worktree H2 khi rà; vẫn phải kiểm lại ngay trước chạy. Không suy từ đó rằng mọi hướng chưa tiêu ngân sách.

**Điều cấm:** phép thử được chọn không sửa RTL/firmware/SPEC/SDC/config mặc định, floorplan/macro, thư viện/rule, không tắt checker/bỏ góc/thêm ngoại lệ, không sửa API nội bộ/ECO. Giảm margin dự phòng GRT về đúng rule không phải nới Liberty hoặc tắt antenna. Các nhánh jumper chưa xác minh, diode khác thư viện, cắt dây/chèn đệm đã bị loại khỏi can thiệp H2. `RUN_MAGIC_DRC=false` là nền đã có; đề vẫn bắt buộc Magic riêng trên GDS ứng viên, không cho dùng số 06L thay.

Không thấy `runs/`, log thô >1 MB, khóa/token hoặc dòng ghi công AI trong bảy artifact H2 đã đọc; file lớn nhất `target-loads.csv` 392.401 byte. Chưa có commit H2 để audit diff commit; không xác nhận lịch sử mọi thao tác của phiên soạn đề. Phiên rà này chỉ đọc các file có sẵn và chỉ ghi file này, không chạy flow/container hoặc sửa file cấm.

## 8. Đã kiểm và chưa kiểm của phiên rà

**Đã kiểm:** nội dung yêu cầu/đề và nguồn nền; 28 hash đầu vào; đọc trực tiếp Liberty và tính lại mọi giá trị/threshold diode; parse riêng chín checks cuối d, đối chiếu metric/ngoại lệ/CSV; đếm diode theo master trong bản trích geometry, tập net, 51 macro và phép trừ giả định; ba SPEF và hai tỷ lệ tải; Cin thiếu; resolved d, state37 và hash snapshot36; Tcl T040, source/help lưu và upstream đúng commit; prediction định lượng; quy tắc ngân sách/tài nguyên/điều cấm trên giấy; trạng thái nhánh và vị trí artifact thực tế.

**Chưa kiểm:** query ODB độc lập, Cin còn thiếu và target/protected toàn chip; tổng diode DB36/GRT và tổng buffer toàn chip bằng truy vấn mới; chuỗi guide/input chạy được; ELF/binary/image đang dùng; runner H2 và diff resolved thực thi; commit prediction trước started; ngân sách/concurrency sống; giữ net bảo vệ qua legalize/resizer; tác dụng margin 0; mọi kết quả điện/timing/antenna/DRC/KLayout/LVS/Magic của H2. Không nhận số nền là số H2, không gán 0 cho các mục này.

Lệnh rà gồm `cat/sed/rg/ls`, Git chỉ đọc, Python riêng qua stdin và tra nguồn upstream bằng web. Một URL thử đuôi `AntennaChecker.cpp` trả 404; đã tra được đúng `AntennaChecker.cc` cùng commit, không suy diễn nội dung từ URL lỗi. Không có lỗi flow vì không chạy flow. Không gọi thêm agent hoặc CLI AI.

Trước rà, Git không có thay đổi tracked; có sẵn các file untracked Magic d và `soc-T043-G/` của việc khác. Không sửa các file đó. Sản phẩm duy nhất của phiên rà là `AI/T044-H2-RASOAT-DE.md`; không cập nhật nhật ký/sổ tay, không commit/push. Kết luận cho Claude: đủ cơ sở giữ phép thử hẹp trong đề; hoàn tất các điều kiện trước chạy nêu trên rồi mới quyết định cấp lượt. Không có kết quả H2 để đóng Level 2.
