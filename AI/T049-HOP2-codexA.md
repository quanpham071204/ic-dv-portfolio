# T049 — Vòng 2, phản biện của codexA

Ngày 2026-11-20. Đã đọc đề và bản codexB; **CHƯA HOÀN TẤT đối chiếu 3/3**: chưa có `AI/T049-HOP-agy.md`, `AI/T049-HOP-agy2.md` tại lúc ghi. Đã tìm đúng mẫu trong AI của repo và các worktree soc-teleport; không lấy bản T047 hoặc bản của mình thay hai nguồn thiếu.
Chỉ dùng lệnh đọc và Python stdlib qua stdin để tính trong RAM; không EDA/test thiết kế, không commit/push. S/C dưới đây là số chân slew/cap tại max_ss, đã loại đúng ngoại lệ trong CSV.
Quy ước: `B=SoC/reports/m6-l2/soc-T043/baseline`; `K=SoC/reports/m6-l2/soc-T048`; `R=SoC/reports/m6-l2`; dẫn `codexB:N` là dòng N của `AI/T049-HOP-codexB.md`.

## (i) Đồng ý

- **codexB:8,20–21:** đếm lại `B/violations.csv:1` được 351 S/108 net, 284 C/284 net; hợp 324, giao 68. Cận chiều dài không cấm phân đoạn điện bằng buffer; các lỗi API/khóa/guide được liệt kê không phải bằng chứng vật lý bất khả thi. Chưa có lượt buffer quanh góc thành công đủ cổng.
- **codexB:15–17:** Python đọc `K/cluster-map.json:1` xác nhận 122/122 bound >600 µm, min/median/max 834,06/1010,86/1149,58. Đối chiếu `B/target-anchors.json:1` với `R/soc-T044-H1/runtime/d42-manifest.json.gz` được 43 liên kết từ 24 dfxtp và 79 từ 28 a22o_2: gọi cả 122 nguồn là flop là sai.
- **codexB:17,54:** tự biến đổi bbox/pin snapshot sang `SoC/openlane/soc/config-T047-s2.json:1`, rồi chiếu theo Phụ lục A, được **122/122 khoảng proxy 304,26 µm**; tâm chân cách 305,32 µm. Vì vậy cận của d không áp nguyên sang s2; K1/K2 có luật giữ cell chung không chứng minh mọi placement đều thất bại.
- **codexB:18:** tự cộng 250 L/cờ detour lưu trong `R/soc-T047/{recalibration-b06-d23.json,s2/recal-stage23.json}:1` và `K/ideal-K{1,2}.json:1`: d23=250/230/3015,741; s2=217/110/2777,465; K1=207/93/2779,7225; K2 lưu=207/84/2779,7225 (N600/vòng/p95 µm). Không gọi HPWL là tổng dây DRT; không coi K2 lưu 226 cell là bản đúng 230 cell (`AI/T048-SANGLOC-RASOAT.md:43`).
- **codexB:33,45:** giao tên 122 net với CSV được 61 S/104 C; chữa hết riêng nhóm vẫn **290/180**. Ba net mẫu dout[7][7], `_16400_`, `net6044` mang lần lượt 0/1, 13/1, 1/1 S/C; nếu chỉ chúng sạch, không lỗi mới thì đúng **337/281**. Ba mẫu qua chưa chứng minh toàn chip sạch.

## (ii) Sai hoặc thiếu căn cứ

- Không phát hiện sai số ở các phép đếm trên. **codexB:25,29:** khoảng xác suất 30–50% và đích 0/0 chưa được hiệu chuẩn; phép trừ 351−350, 284−280 chỉ mô tả giả thiết chữa sạch 320 net dữ liệu. Giữ nhãn “ước lượng/kịch bản”, không dùng như bằng chứng hai full sẽ đủ; bản thân codexB đã ghi điều kiện này.
- **codexB:29:** tính lại 0,002125+25×0,000262149=**0,008678725 pF**, đúng số học. Nhưng cực đại Cwire/L của tuyến cũ không phải cận trên được chứng minh cho stub mới; còn topology diode, via và môi trường dây. Chỉ nhận làm dự đoán đăng ký trước, chờ route/RCX/STA; không suy 51/51 sẽ sạch từ phép nhân này.
- **codexB:36–38,48:** tuyến met5 và PDN chưa được chứng minh hợp lệ; tính lại mô hình `_16400_` tại 600 µm cho **0,106707 pF**, không xác nhận C thực hay slew. Chỉ giữ khảo sát phụ, không cấp full riêng. Phiên này không tự parse SPECIALNETS/LEF để xác nhận 42 strap hoặc luật công nghệ được dẫn.
- **codexB:32–34:** cô lập din có kế hoạch chứng minh hợp lý nhưng chưa có miter/synthesis/placement. 16×32=512 và 512×6,256=3203,072 µm² chỉ là mô hình cấu trúc. Phải so memory/rdata/protocol wrapper từng chu kỳ; không đòi thanh ghi din nội bộ của macro giống nhau ở chu kỳ không ghi, vì đề xuất chủ ý đổi giá trị đó.
- **codexB:28,43,46:** nạp context mới, giữ placement và tạo lại guide là cơ chế đề xuất, chưa phải cách tránh 357 lỗi mới đã kiểm. Bắt buộc dryrun đúng binding và hậu kiểm cả driver upstream, diode, chân mới, net kề, clock; UNKNOWN về clock/annotation phải chặn full. Cổng điện SS trong screening không thay hậu kiểm đủ chín góc (`SoC/SPEC.md:447`).
- **agy/agy2:** chưa có file nên chưa thể trích dòng, kiểm số hoặc đồng ý/bác phương pháp của hai bên; không suy đoán nội dung.

## (iii) Chọn phương pháp của người khác

Chọn **PA1 codexB:27–30,42–46**: phân đoạn theo cây RC trên bản sao d42, xử lý cả 269 net dữ liệu/51 output macro/4 clock, thử nạp lại topology và guide bằng bài cơ chế nhỏ trước. Nhận thêm mẫu clock `net6044` và cổng phủ đủ 324 net/hậu duệ; không coi hai mẫu dữ liệu là đủ đại diện. Các bài này mới là đề xuất, phiên này không chạy.
Chỉ mở full khi cơ chế qua và mô hình đã hiệu chuẩn phủ toàn chip không còn lỗi/UNKNOWN, có biên và kế hoạch kiểm net kề. PA2 gating là dự phòng có proof; PA3 met5 chỉ bổ trợ nếu tuyến nhỏ thực sự hợp lệ. Không lặp đúng s1/s2/K1/K2 cũ hoặc xin miễn rộng dout0/diode/clock.

## (iv) Có đổi khuyến nghị không?

**Không đổi hướng chính:** sàng lọc ECO buffer theo RC trước; siết điều kiện mở full theo độ phủ và mô hình sạch của codexB, không mở chỉ vì dự báo giảm 150/150. Nếu chưa qua thì giữ T042-d, ghi 10(e) chưa đạt; chưa có ngoại lệ mới đủ căn cứ. Kết luận liên bên mới dựa trên codexB, còn chờ agy/agy2.

**Đã kiểm:** Python thực thi đếm CSV, tổng hợp L/cờ đã lưu, nguồn 122 liên kết, biến đổi pin s2 và các phép tính nêu trên. Lỗi đọc đầu: tên macro trong manifest có escape `\[`/`\]` gây KeyError; chuẩn hóa tên, kiểm không trùng khóa rồi mới nhận số.
**Chưa kiểm:** hai bản còn thiếu; dựng lại toàn bộ Hanan/MST, K2 đúng 230 cell, 27 report điện gốc/P2, nguồn chính thức ngoài repo, mọi dryrun/binding/miter/EDA/STA/RCX/signoff/test ứng viên. Không báo phương pháp nào đã đạt. `HOP2-DONE` dưới đây kết thúc phần nguồn hiện có, không xác nhận đã đọc đủ ba người.
HOP2-DONE
