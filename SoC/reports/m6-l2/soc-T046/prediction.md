# T046 — dự đoán đăng ký trước bài thử một net

Ghi lúc 2026-11-20T03:19:54.559079+00:00; chưa gọi OpenROAD/EDA cho T046. Nguồn đề: `AI/T046-THU1NET-DE.md` bản sửa vòng 2. Giữ nguyên dự đoán này sau khi chạy; mọi sai lệch ghi vào báo cáo.

## Giao thức và phạm vi

- Cha duy nhất: T042-d stage 42, băm lại trước dùng, prefix SHA-256 `0ff64527`, suffix `e64cd4`. Không dùng cha07.
- Hai lượt độc lập cùng đọc lại d42: Q1 tag `soc-T046-N1`; Q2 tag `soc-T046-N2` (tag kế tiếp cho net thứ hai). Mỗi Q tối đa một lần chạy, không retry nếu lỗi công cụ; không flow đầy đủ/ECO toàn chip.
- Một container tại một thời điểm, giữ `~/.openlane.lock`; image ghim đúng digest, `--network=none --pull=never --memory=8g`; tất cả nguồn `:ro`, chỉ đầu ra mới ghi được.
- Chỉ thay topology của đúng net được giao trong từng lượt. Không đặt dont_touch cho driver/tải; không gọi repair toàn chip. Cell mới đặt tay vào site hợp lệ, giữ nguyên cell/macro cũ. Q2 chọn site trống gần (1628; 2220) µm ở rãnh dọc phía Đông bank5; nếu không có site thì dừng, không chuyển sang mép macro.
- Dùng incremental GRT đúng hai net sau cắt; Q1 tiếp DRT ECO chỉ net đó nếu binding công cụ hỗ trợ. Chỉ đo RC/STA SS max của net và chân liên quan. Không đo được ghi CHƯA KIỂM, không thay bằng 0.

## Dự đoán Q1 — g_tensor_sram.u_tensor_ram.dout[7][7]

Đã đối chiếu hàng bank7/dout0[7] trong CSV D3: chân (2690,110; 2002,450) µm; buf_1 tại (2689,160; 1985,600) µm, hướng MY; đường hình học 14,965 µm. Mọi tải cũ, kể cả diode, chuyển sang đầu ra buffer; chân macro chỉ lái buf_1/A.

| Đại lượng | Dự đoán số | Điều kiện chấm |
|---|---|---|
| Cell mới/vị trí | 1 buf_1, location_dbu=(2689160,1985600), MY với DBU=1000 | ĐÚNG khi read-back đúng và placement hợp lệ; khác thì SAI |
| Dây stub sau DRT | 15–30 µm | ĐÚNG nếu đo trong khoảng; ngoài khoảng SAI; chưa DRT thì CHƯA KIỂM |
| Cap tại chân macro, SS/max RCX | 0,0055 pF, khoảng 0,003–0,008 pF | Dự đoán số ĐÚNG nếu trong khoảng; ngoài khoảng SAI; GRT chỉ là ước lượng, ghi riêng |
| Cơ chế Q1 | cap ≤0,027560 pF và DRT cục bộ 0 violation | ĐÚNG chỉ khi đủ cả hai đo thật; cap vượt hoặc DRT có lỗi thì SAI; thiếu phép đo thì CHƯA KIỂM |
| Slew SS stub | 0,05–0,75 ns | Chỉ chấm nếu STA có timing hợp lệ; thiếu arc hoặc ký sinh thì CHƯA KIỂM |

Con số họp 0,003–0,0036 pF là mô hình TLEF, chưa phải RCX. Dự đoán riêng mô hình GRT: 0,003–0,005 pF; không đồng nhất với dự đoán RCX ở trên.

## Dự đoán Q2 — _16400_

Chọn một repeater `sky130_fd_sc_hd__buf_8` ở rãnh dọc phía Đông macro tensor bank5, gần (1628;2220) µm, hướng/site thực lấy từ row; chuyển toàn bộ tải cũ sang đầu ra. Liệt kê từng tải ở Bắc/Nam macro trước cắt, kể cả diode; nếu có tải cùng phía driver cũng ghi rõ. Không cho legalizer kéo cell cũ hoặc repeater về mép macro.

| Đại lượng | Dự đoán số | Điều kiện chấm |
|---|---|---|
| Cell mới | 1 buf_8, x trong [1593;1670] µm, y trong [2190;2250] µm | ĐÚNG nếu site hợp lệ/read-back trong rãnh; ngoài rãnh SAI |
| Guide từng nửa sau incremental GRT | 550–670 µm mỗi nửa | ĐÚNG nếu cả hai trong khoảng; ngoài khoảng SAI |
| Cơ chế cắt dây | cả hai guide <680 µm | ĐÚNG nếu cả hai đo thật <680; ít nhất một ≥680 thì SAI; thiếu guide thì CHƯA KIỂM |
| Tổng guide sau cắt | 1100–1340 µm, không nhất thiết giảm tổng dây | Chấm riêng với guide, không dùng thay chiều dài DRT |
| Cwire max RCX từng nửa | 0,09–0,16 pF | ĐÚNG nếu cả hai trong khoảng; chưa RCX thì CHƯA KIỂM; GRT dự đoán 0,04–0,07 pF mỗi nửa |
| Slew SS lớn nhất từng nửa | 0,25–0,75 ns | ĐÚNG nếu cả hai trong khoảng; ngoài khoảng SAI; báo riêng rise/fall/driver/tải |

## Giới hạn kết luận

Bài này chỉ kiểm cơ chế. Không có phép đếm điện toàn chip sau ECO nên giảm ≥150 slew và ≥150 cap ở max_ss là CHƯA KIỂM; không tuyên bố có đường tới 0 hoặc đạt (e). Một repeater không đại diện đủ các net có tải cả hai phía/55 net cap >0,24 pF. DRT sạch cục bộ không thay signoff toàn chip.
