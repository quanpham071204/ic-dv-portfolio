

## Magic DRC lượt d đã chạy, dừng theo ngưỡng RAM — 2026-11-18

**KẾT QUẢ: CHƯA KIỂM XONG. Số hộp lỗi ngoài macro: chưa xác định
(`null`), không phải 0.** Magic thực sự đọc GDS lượt d và chạy
`drc(full)`, nhưng bị dừng có chủ ý khi RAM khả dụng xuống dưới ngưỡng.
Không báo đạt tiêu chí (a), không đóng T042 hoặc Level 2; (e) vẫn không đạt
như kết luận trước. Không dùng kết quả 06L thay cho lượt này.

**Đã kiểm:** đọc `AI/AGENTS.md`, L54/06L và mục Magic cuối báo cáo;
Docker truy cập được, hai lần `docker ps --no-trunc` ngay trước tạo và
khởi động lại container đều trống. Image ghim có sẵn; không tải image.
Magic 8.3 revision 489, công nghệ sky130A 1.0.493, bộ luật `drc(full)`,
`drc euclidean on`. Chạy trực tiếp Tcl DRC nguyên bản trong image,
**không chạy flow OpenLane**.

Bằng chứng và mọi file sinh thêm nằm trong:
`SoC/reports/m6-l2/soc-T042/magic-d-20261118/`.

### Đầu vào và giới hạn ghi

GDS kiểm: `SoC/openlane/soc/runs/soc-25mhz-T042-d/56-klayout-streamout/soc_top.gds`.
SHA-256 trước và sau chạy đều là:

```text
074a42300c44b12fdd857fa53f1349654d1cc2ba8408c5732583a7b10965d289
```

Cả ba GDS trong `selected.json` đều được băm trực tiếp trước/sau và khớp
lượt d: `soc_top.klayout.gds` cùng hash trên;
`soc_top.magic.gds` là
`3349a6b0e99203509cb7b008acc2af526861e0e2be2f5beb35d287933d4051f5`.
`selected.json`, resolved config, Magic rc/tech và Tcl DRC cũng giữ nguyên
hash. Xem `input-hashes.json`, `supporting-input-hashes.json`,
`verification.json`. Nguồn run và PDK gắn `:ro`; chỉ đầu ra `/out` gắn
`:rw`, root filesystem `--read-only`. `docker inspect` xác nhận
`NetworkMode=none`, đúng ba mount và quyền tương ứng.

Lệnh tạo **duy nhất một container do phiên này tạo**:

```bash
docker run --name t042-magic-d-20261118 --network=none --pull=never --read-only --cap-drop=ALL --security-opt=no-new-privileges --user 1000:1000 -v /home/quanpham071204/soc-teleport/SoC/openlane/soc/runs/soc-25mhz-T042-d:/input:ro -v /home/quanpham071204/m6-pdk:/pdk:ro -v /home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-T042/magic-d-20261118:/out:rw -e HOME=/out/home -e TMPDIR=/out/tmp -e PYTHONDONTWRITEBYTECODE=1 -w /out ghcr.io/efabless/openlane2:2.3.10@sha256:37c3bd4ea0534a276cb2deb88d601044857bad2807b9bc5b36efe9d02c62624e python3 /out/container.py
```

Container: `t042-magic-d-20261118`, ID
`2cc0fcca7842394fea1b2b7d4aa0bd68714986870c01fd97a36d87ac7fb9512a`.
`container.py` đợi file `GO` để cho phép đọc Tcl trong image trước khi
chạy. Sau lỗi khởi động nêu dưới, đã khởi động lại **cùng ID**, không tạo
container thứ hai:

```bash
docker ps --no-trunc
docker start -a t042-magic-d-20261118
```

Lệnh Magic bên trong container:

```bash
magic -dnull -noconsole -rcfile /pdk/sky130A/libs.tech/magic/sky130A.magicrc /out/check.tcl
```

`check.tcl` chỉ đặt đầu vào GDS, tên `soc_top`, thư mục đầu ra và gọi
`source /out/reference-drc.tcl` trong `catch`; bản `reference-drc.tcl`
được chép nguyên byte từ `openlane/scripts/magic/drc.tcl` của image.
Không gọi bộ điều phối flow hay đổi cấu hình thiết kế. HOME/TMPDIR đều
trong đầu ra; symlink PDK mặc định dưới HOME cũng chỉ nằm trong đầu ra.
Toàn bộ script tái lập và lệnh đầy đủ được lưu tại đó.

### Thời gian, RAM/swap và dừng

| Mốc | UTC ngày 2026-11-18 | Giờ +07:00 |
|---|---|---|
| Tạo container lần đầu | 03:40:33.866 | 10:40:33.866 |
| Khởi động lại cùng container để chạy DRC | 03:41:48.474 | 10:41:48.474 |
| Bộ giám sát phát hiện ngưỡng và gọi stop | 04:47:58.357 | 11:47:58.357 |
| Container dừng | 04:48:02.726 | 11:48:02.726 |

Thời gian lượt container chạy DRC: **3.974,252 s = 1 giờ 06 phút 14,252 s**.
Đây là thời gian container, chưa có thời điểm Magic hoàn tất vì chưa hoàn tất.

Bộ giám sát host ghi `/proc/meminfo` với mục tiêu mỗi giây và chạy
`free -g` mỗi 10 giây. Ngưỡng dùng đơn vị GiB của `free -g`:
`MemAvailable < 1.048.576 KiB` hoặc swap có tổng >0 và `SwapFree == 0`.
Mẫu gây dừng:

```text
MemAvailable = 1.022.516 KiB = 0,975 GiB
SwapTotal    = 16.777.216 KiB
SwapFree     = 16.775.668 KiB
SwapUsed     = 1.548 KiB (swap chưa đầy)
```

Đã thực thi đúng container:

```bash
docker stop t042-magic-d-20261118
```

`docker stop` exit 0; container exit **137**, `OOMKilled=false`.
Đọc `dmesg --time-format iso` trước/sau đều exit 0, không có dòng OOM hay
killed process. Sau dừng `docker ps --no-trunc` trống; RAM khả dụng trở về
23 GiB. Không khởi động lại sau khi chạm ngưỡng.
Bằng chứng: `run-result.json`, `resource-stop.json`, `memory.jsonl`,
`free-g.log`, `container-inspect-end.json`, `docker-ps-after.txt`,
`kernel-oom-before.json`, `kernel-oom-after.json`.

### Lỗi gặp và giới hạn của lượt chạy

1. Lần khởi động đầu, dòng ghi thời gian trong wrapper dùng Tcl `clock`
   bị Magic từ chối: `invalid command name "clock"`. Magic trả exit 0
   dù Tcl báo lỗi; không có `DRC Checking DONE`, nên không coi là đạt.
   Đã lưu nguyên bằng chứng trong `startup-error/`, bỏ riêng dòng ghi
   thời gian trong script đầu ra rồi khởi động lại cùng container. Không
   sửa GDS, PDK hoặc cấu hình thiết kế. Thời gian lấy từ host/Docker.
2. Bộ giám sát lần khởi động lại gặp race: `docker inspect` còn thấy
   container ở trạng thái dừng trước khi `docker start` có hiệu lực,
   làm assert về `docker ps` dừng bộ giám sát. Đã kiểm thủ công
   `free -g`, xác nhận Magic đang nạp GDS rồi nối `supervise.py` vào
   **container đang chạy**, không tạo/chạy lại container khác. Nhật ký
   có 3.725 mẫu, khoảng trống đầu 33,291 s; sau nối lại, khoảng cách mẫu
   lớn nhất thực tế 12,945 s do thời gian gọi CLI. Không khẳng định đã
   lấy mẫu đều đặn mỗi giây xuyên suốt. Ngưỡng RAM được phát hiện và
   lệnh stop đã thực hiện như trên.
3. Kiểm hậu kỳ `docker events` cho thấy **27 container khác** đã được
   tạo/chạy ngắn hạn trong khoảng Magic hoạt động, cùng image OpenLane2;
   chúng không thuộc các lệnh tạo container của phiên này. Ví dụ
   `suspicious_knuth` tạo lúc 03:46:49.646 UTC, `zen_lehmann` tạo lúc
   04:26:49.480 UTC. Không suy đoán ai chạy hoặc nội dung bên trong,
   không đụng hay dừng các container đó. Phiên này tạo đúng một ID
   (`create=1`, `start=2` cho cùng ID), nhưng **điều kiện toàn daemon
   chỉ một container xuyên suốt không được giữ**. Các mẫu `docker ps`
   trước/trong/sau chỉ là ảnh chụp tại thời điểm lấy mẫu; lời cập nhật
   "chỉ có container này" chỉ đúng ở các thời điểm đã xem, không chứng
   minh độc quyền daemon cả lượt. Xem `docker-events.jsonl` và
   `docker-event-audit.json`. Không quy toàn bộ RAM máy cho riêng Magic.

### Chưa kiểm

Log cuối dừng ở `Loading DRC CIF style.`, không có `DRC Checking DONE`
hoặc `[INFO] COUNT:`. `reports/drc_violations.magic.rpt` **0 byte**, mtime
03:42:41.142 UTC (lúc bắt đầu kiểm, không phải sau kiểm). Không có mã
thoát tự nhiên của Magic ở lượt DRC; mã 137 là của container bị dừng.
Đúng L54, báo cáo rỗng này **không chứng minh 0 lỗi**.

Đã trích outlines của 16 macro từ DEF cuối stage51 và kích thước LEF,
có hash DEF/LEF trong `macro-outlines.json`. Bộ phân loại dự kiến chỉ miễn
hộp lỗi nằm hoàn toàn trong một macro; hộp ngoài hoặc cắt biên vẫn tính
ngoài macro, không xét riêng tâm. **Chưa chạy phân loại** vì không có báo
cáo hoàn tất; tổng hộp, hộp ngoài/cắt biên và số theo luật đều chưa xác định.
Không kết luận DRC bên trong SRAM; các giới hạn TT-only và năm rule SRAM
bị KLayout loại vẫn giữ nguyên. Không chạy lại LVS/STA/antenna/KLayout
trong phiên Magic này.

Chỉ ghi đầu ra Magic và **nối mục này ở cuối** `AI/T042-BAOCAO.md`.
Không sửa `AI/NOTES.md` hay sổ tay; băm trước/sau xác nhận các file đó
không đổi. Không đọc/sửa worktree H1/H2/H3/G; không sửa GDS/cấu hình,
không chạy flow OpenLane, không commit/push, không commit log >1 MB.
