# T042 — đối chiếu cuối

| Lượt (cha) | Slew ngoài ngoại lệ max | Cap max | Setupmin ns | Holdmin ns | Diode | Buffer |
|---|---:|---:|---:|---:|---:|---:|
| T040 | 1143 | 560 | 7,018002378 | 0,024446668 | 2437 | 6599 |
| a (T040) | 596 | 377 | 6.917584923 | 0.035065729 | 1843 | 7337 |
| b (a) | 393 | 298 | 5.356316431 | 0.024774405 | 2640 | 9293 |
| c (b) | 329 | 269 | 0.234535953 | 0.012309709 | 2641 | 15182 |
| d (b) | 351 | 284 | 4.992063793 | 0.030384363 | 2499 | 9304 |

Slew/cap là số lớn nhất một góc, không cộng chín góc. Slack xét dấu bằng số đầy đủ trong JSON. Buffer chỉ __buf_*/__clkbuf_*. Tất cả bốn lượt có antenna/routing/KLayout DRC 0 và LVS khớp duy nhất; Magic chưa kiểm. Chọn d theo biên timing, mức vượt và số buffer; giữ c là phương án ít chân lỗi hơn.
