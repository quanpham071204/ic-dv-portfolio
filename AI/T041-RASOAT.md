# T041 — kiểm tra của Codex

KẾT QUẢ: đã kiểm hình học/PDN/routing/STA và signoff; layout vẫn FAIL điện.
Vật lý chưa sạch: antenna 137 net, slew 1514, cap 619.
Codex nhận cả thực hiện thay Gemini theo yêu cầu Quân; đây là tự kiểm,
không phải rà soát độc lập của mô hình thứ hai. Claude vẫn duyệt cuối.

- `config.json` và `soc-08/input-config.json` trùng byte/SHA-256.
  Cả `config-T041.json` và `config-T041b.json`, sau khi phục hồi `DIE_AREA`
  và `MACROS.*.instances` về nền, bằng đúng nền. Không đổi RTL, flow,
  clock, PDN, density, repair margin hay cho phép congestion.
- `check_t041.py` dùng Decimal kiểm đúng 16 tên instance, x theo 0,46 µm,
  y theo 2,72 µm, trong khuôn, không chồng, khoảng cách >=40 µm; hai cạnh
  port0 hướng tâm. Bản đầu 3100 × 2940 µm, min gap 40,02 µm; bản b
  3300 × 3240 µm, min gap 97,06 µm. Thử năm cấu hình lỗi đều bị từ chối.
- LEF thật: `SIZE 683.1 BY 416.54`, `SYMMETRY X Y R90`; chỉ dùng N/S/FN/FS.
  Hai cạnh port0 (dưới và trái trong N) có normal hướng tâm sau mirror.
  Góc dưới trái S, dưới phải FS, trên trái FN, trên phải N.
- DEF thật ở cả probe, detailed placement và sau routing khớp 16 vị trí/hướng trong
  từng JSON. Bản trích 16 macro được lưu ngoài runs để kiểm lại trực tiếp:

      python3 SoC/openlane/soc/check_t041.py SoC/openlane/soc/config-T041b.json --def SoC/reports/m6-l2/soc-T041/macro-placement.def
      python3 SoC/openlane/soc/check_t041.py --def SoC/reports/m6-l2/soc-T041/attempt-a/macro-placement.def

- Hai probe PDN đều exit 0, VPWR/VGND nối thông, grid-error report rỗng.
  PDN PASS không chứng minh routability: full bản đầu dừng GRT-0118,
  7m48s/699 MiB, không có signoff. Bản b nới khe khoảng 97–100 µm,
  GRT qua 32,975s với total overflow 0. Khe hẹp là nghi phạm, chưa có
  heatmap để chứng minh chính xác vị trí nghẽn hay tách ảnh hưởng x/y.
- Bản b detailed routing hoàn tất, DRC 0; dây 2709981 µm so 2482809 µm
  của 08, dây dài nhất 3114,58 so 3065,89 µm. Antenna giảm 174→137 net
  nhưng diode 2125→2431, slew 1336→1514, cap 556→619. Không đủ bằng chứng
  kết luận vòng macro làm dây ngắn hơn; không gọi đây là layout sạch.
- GRT repair: bộ đếm nội bộ vòng cuối là 1, kiểm lại sau GRT là 114 net,
  sau detailed routing 137 net. Báo cáo phân biệt rõ ba thời điểm.
- STA RCX đủ chín góc, setup +6,143434 ns, hold +0,083875 ns, 0 vi phạm.
  Kiểm phân loại max_ss từ checks.rpt: tổng đúng 1514; macro 474,
  diode 521, cell khác 518, port 1; addr0+wmask0 vẫn 208 chân vi phạm.
- T040 kết thúc trước probe đầu; mỗi tag T041/T041b dùng đúng một lần.
  Cấu hình đầu không bị viết đè. KLayout kết thúc 1377,770s; 249 rule,
  0 item, report ghi sau lúc bắt đầu, state_out có thật. Netgen LVS Done,
  Circuits match uniquely, 0 khác biệt. Dmesg toàn lượt không OOM.
  Supervisor lưu exit 2/finished 10:07:06 UTC; manufacturability báo
  antenna FAIL, DRC/LVS PASS. Collector exit 0, physical_clean=false.
  Bộ báo cáo có checks đủ chín góc, process stats, runtime, artifact-times.
- Không sửa flow/code trong hoạt động tự kiểm này. Báo cáo nêu giới hạn
  Magic DRC tắt, KLayout deck và thư viện macro TT như baseline.

- Kiểm cuối: compile và whitespace source/doc staged qua; toàn bộ staged
  có cảnh báo padding cuối dòng của báo cáo công cụ, giữ byte gốc. Phạm vi
  staged không có RTL, runs/ hay file T040.
