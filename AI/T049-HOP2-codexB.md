# T049 — Phản biện vòng 2, codexB

Ngày 2026-11-20. **KẾT QUẢ: CANNOT-VERIFY đủ vòng 2 — mới có 1/3 bài của người khác.**
Đã đọc `AI/T049-HOP-codexA.md` đủ 116 dòng; chưa có `AI/T049-HOP-agy.md` và `AI/T049-HOP-agy2.md` trong workspace lúc rà. Không suy diễn ý kiến hai bên vắng nguồn; không đọc lại bài của mình.
Quy ước: A = `AI/T049-HOP-codexA.md`; R = `SoC/reports/m6-l2`; B = `R/soc-T043/baseline`; K = `R/soc-T048`; D = `SoC/openlane/soc/runs/soc-25mhz-T042-d`. S/C là số chân slew ngoài ngoại lệ/cap tại max_ss.

## (i) Đồng ý

- A:18–28 phân biệt đúng cận của bố cục d với mọi bố cục, và chiều dài đường liên tục với tải từng đoạn buffer. Python đọc lại `K/cluster-map.json:1` cùng `B/target-anchors.json:1`: 122 liên kết, cận đã lưu 834,06–1149,58 µm; nguồn là 43 dfxtp + 79 a22o, chỉ 52 chân nguồn phân biệt. Cần sửa cách gọi chung “122 flop”; không nâng số 207 của T048 thành chứng minh bất khả thi toàn cục.
- A:18,34 đúng số: tự parse chín checks d và P2, chỉ loại 208 ngoại lệ slew: d có 2664 bộ, P2 có 2563; mới 357 bộ/99 chân, hết 458. CSV d cho 351/284, hợp 620 chân/324 net; 250 net dài gánh 296/229, 19 net ngắn vẫn 54 slew. Nguồn: `R/soc-T042/attempt-d/{sta/*/checks.rpt,violations.csv}:1`, `B/42-soc-repairantennaspostdrt-geometry.json:1`, `R/soc-T044-H1/runtime/runs/soc-T044-H1-2/15-openroad-stapostpnr/*/h1-p2-checks.rpt:1`.
- A:20,44 đúng phép tính: đọc D_NET của `D/52-openroad-rcx/max/soc_top.max.spef:1`, xác nhận 180/233 net cap chuẩn có riêng Cwire >0,2 pF; từ actual CSV, Σ(ceil(C/0,12)−1)=176+2×57=290. Đây là ước lượng bỏ Cin/vị trí, không phải số repeater đủ để đạt.
- A:85–89 đúng phạm vi nên bỏ: lặp nguyên s1/s2/K1/K2 đã lưu không đáng trả full. Tính lại 250 hàng K1/K2: N600=207/207, vòng=93/84, p95 hạng ⌈0,95n⌉=2779,7225 µm; net dài toàn chip=1167/1223. Không gọi bản K2 226 cell là bản đúng luật 230 cell. [`K/ideal-K{1,2}{,-allnet}.json:1`; `AI/T048-SANGLOC-RASOAT.md:18–46`; `AI/T047-DE.md:280`.]

## (ii) Sai / thiếu căn cứ cần bổ sung

- **Khoảng trống quyết định ngân sách, A:73,79:** cổng giảm ít nhất 150 slew/150 cap vẫn cho phép còn **201/134**; ngay kịch bản A:46 cũng còn **70–140/46–98**, xa mức ≤25/≤25 mà A:79 ưu tiên cho full2. Muốn tới mức ấy từ d cần giảm ít nhất **326/259**. Không phải lỗi số học của A, nhưng cần dự báo phần dư và khả năng sửa nó bằng lượt cuối trước khi gọi full1 “đáng chạy”; không lấy hai mẫu sạch làm bằng chứng phủ toàn bộ 324 net.
- **PA2, A:28,51–53:** không có OBS met5 chưa chứng minh có tuyến met5 hợp lệ. `B/resolved.json:48,423` cho thấy d đã cho `RT_MAX_LAYER=met5`, PDN ngang cũng dùng met5; vậy đề xuất phải chứng minh đường thực khác tuyến d và còn tài nguyên/via hợp lệ. Python tái hiện mô hình r=0,6/0,7/0,8 còn 0/2/32 cap dữ liệu, cộng 55 phần dư; r và tỷ lệ chữa slew vẫn là giả định, chưa là hiệu chuẩn RCX.
- **PA3, A:58–61,77:** giao 122 liên kết với CSV tái hiện đúng 61 slew/104 cap; ngay chữa hết nhóm chỉ còn **290/180**. Gating chỉ đổi driver tới din0; cần đo và chứng minh không chuyển tải sang bus wdata/bank-select. Ước lượng 512 cổng và 0 chu kỳ chưa chứng minh synthesis giữ cấu trúc/placement; miter wrapper với RAM cùng trạng thái là điều kiện trước, chưa phải kết quả đã có. [`SoC/rtl/soc/soc_sram_bank.sv:43–60`.]
- **Xác suất A:38–61:** 25%/10%/5% đã được gọi đúng là chủ quan; tôi không dùng chúng làm chứng cứ định lượng. Các khoảng S/C tính đúng từ tỷ lệ giả định nhưng không chứng minh tỷ lệ đó khả thi, cũng không chứng minh giữ timing/antenna/DRC.
- **Nguồn chưa kiểm:** chưa tính lại hình học s2=304,26 µm từ LEF/DEF, nội suy NLDM hay diện tích AND từ thư viện gốc; không nhận các mục A:26,45,59 là mình đã xác minh. Chưa có bài agy/agy2 để trích dòng hoặc kiểm số.

## (iii) Phương pháp của người khác tôi chọn

Chọn **PA1 codexA**: ECO phân nhánh theo RC thực, gồm diode, stub macro, phần slew trên net ngắn và clock riêng, trên bản sao d42; không đổi RTL. Bắt lại 357 lỗi mới bằng replay trước, chạy khô binding chỉ đọc, sau đó mới xét thử vật lý có đề/tag/cổng riêng. [`A:42–47,65–73`.]
Điều kiện trả full: phép đo hiệu chuẩn/phủ toàn chip phải nêu được phần dư, không lỗi mới ở chín góc, timing còn biên và kế hoạch đóng phần dư trong lượt cuối. Chưa có bằng chứng này thì chỉ tiếp tục sàng lọc; PA2 là nhánh khảo sát phụ, PA3 chưa đáng trả full riêng.

## (iv) Có đổi khuyến nghị không?

Không đổi hướng ưu tiên ECO buffer trên d42; siết điều kiện cấp full theo phần dư và độ phủ, giữ T042-d nếu cổng chưa qua. Chưa đủ 3/3 nguồn để chốt đồng thuận cuộc họp; không nhận ngoại lệ Liberty mới, không báo (e) đạt. Điều chỉnh lập luận: không dùng cận bố cục d hoặc K2 thiếu bốn cell để phủ định mọi phương án bố cục/RTL. [`A:87,93`; `SoC/SPEC.md:447,458–467`.]

**Đã kiểm:** Python chuẩn chỉ đọc report/CSV/JSON/SPEF, tính số trong RAM; không chạy/import collector hoặc EDA. Khi tính p95 đã đối chiếu đề để dùng hạng gần nhất, không dùng phân vị nội suy.
**Chưa kiểm:** hai bài vắng nguồn; hình học/điện/route/binding/chức năng/signoff ứng viên; xác suất và giờ máy. Không Docker/OpenLane/Magic/test nặng, không sửa thiết kế/SDC/SPEC hay bài người khác, không commit/push; ngân sách phiên này 0 full/0 Magic.
HOP2-DONE
