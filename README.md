# LAB 04 — Distributed Leader Election Simulator (Bully Algorithm)

## 1. Thông tin trường, khoa và sinh viên

- **Khoa:** Công nghệ Thông tin 2
- **Trường:** Học viện Công nghệ Bưu chính Viễn thông – Phân hiệu Thành phố Hồ Chí Minh
- **Mã sinh viên:** N23DCCN059
- **Họ và tên:** Lê Bá Thuần
- **Email:** n23dccn059@student.ptithcm.edu.vn

## 2. Thông tin học phần

- **Mã học phần:** INT1405
- **Tên học phần:** Hệ thống Phân tán (Distributed Systems)

## 3. Bài giảng

Lecture 04 – Processes, Threads, Mutual Exclusion & Election Algorithms.

## 4. Chương sách và phần/slide liên quan

- **Sách:** Tanenbaum & van Steen – **Chương 3** (Mục 3.1–3.5: Processes) & **Chương 6** (Mục 6.3, 6.5: Synchronization).
- **Phần / Slide liên quan:** Phần thuật toán bầu chọn lãnh đạo (Bully / Ring) và bài Lab thực hành của Lecture 04.

## 5. Chủ đề kiến thức

Bầu chọn Leader phân tán, phát hiện lỗi (Failure Detection), thuật toán Bully, mô phỏng đa luồng qua UDP socket.

## 6. Mô tả bài tập được giao

**Đề bài:** 5 socket processes (P1..P5) implementing Bully or Ring election with coordinator crash injection (P5 terminated).

Yêu cầu:

- 5 tiến trình/node P1..P5 giao tiếp qua socket.
- Cài đặt thuật toán Bully (hoặc Ring): thông điệp `ELECTION` → `OK` → `COORDINATOR`.
- Bầu P5 làm Leader ban đầu, sau đó **tiêm lỗi (tắt P5)** để cụm tự phát hiện và bầu Leader mới.
- Có trace console thể hiện rõ các thông điệp ELECTION, OK, COORDINATOR.
- Có báo cáo thiết kế kiến trúc khoảng 2 trang, phân tích độ phức tạp thông điệp O(N²).

**Sản phẩm cần nộp:** chương trình mô phỏng chạy được, log trace bầu cử trên console, báo cáo thiết kế kiến trúc 2 trang.

**Rubric:**

- Election Protocol Logic (40%): đúng state machine của thuật toán Bully/Ring.
- Automated Failure Detection (30%): timeout phát hiện coordinator P5 chết và tự bầu lại P4.
- Execution Trace Output (20%): trace console rõ ràng các thông điệp ELECTION, OK, COORDINATOR.
- Design Report (10%): báo cáo thiết kế kiến trúc 2 trang.

## 7. Mục tiêu bài tập

- Mô phỏng **đúng thuật toán Bully** trên 5 node P1..P5, mỗi node chạy trên UDP socket riêng (port 5001–5005) và 2 luồng nền (listener + heartbeat/monitor).
- Chứng minh **phát hiện lỗi tự động**: Leader P5 phát heartbeat mỗi 0,5 s; khi bị tắt, mọi follower quá `timeout_limit = 2,0 s` sẽ tự khởi xướng bầu cử.
- Chứng minh **hội tụ**: node còn sống có ID cao nhất (P4) thắng, cả P1–P4 đều ghi nhận `current_leader = 4`.

## 8. Công nghệ sử dụng

| Thành phần     | Công nghệ                                                            |
| -------------- | -------------------------------------------------------------------- |
| Ngôn ngữ       | Python 3 (đã chạy trên Python 3.11, Windows 11)                      |
| Giao tiếp      | UDP socket trên `127.0.0.1`, port 5001–5005                          |
| Đa luồng       | `threading` — mỗi node có thread listener + thread heartbeat/monitor |
| Dữ liệu        | JSON UTF-8 (`{"type": ..., "sender": ...}`)                          |
| Thư viện ngoài | **Không có** — chỉ `socket`, `threading`, `time`, `json`, `sys`      |

| File                                  | Vai trò                                                                 |
| ------------------------------------- | ----------------------------------------------------------------------- |
| `bully_simulator.py`                  | Toàn bộ mô phỏng: 5 node Bully + kịch bản tiêm lỗi P5 + kiểm tra hội tụ |
| `run_test.bat`                        | Chạy nhanh trên Windows (bật `chcp 65001`)                              |
| `REPORT.md`                           | Báo cáo thiết kế (bản Markdown) + phân tích O(N²)                       |
| `BaoCao_ThietKe_Bully_Algorithm.docx` | Báo cáo thiết kế khoảng 2 trang (bản Word)                              |
| `trace_output.log`                    | Log console của lần chạy thực tế                                        |
| `test.txt`                            | Ghi chú cách chạy nhanh                                                 |

## 9. Hướng dẫn cài đặt môi trường

1. Cài Python 3.10+ (đã kiểm thử với Python 3.11), mở PowerShell mới và kiểm tra:

   ```powershell
   python --version
   ```

2. Không cần cài thư viện ngoài (không có `pip install`).

## 10. Hướng dẫn thực thi chương trình

Chạy từ thư mục `lab4_leader_election` (PowerShell):

```powershell
cd D:\HocPhan_2026-2027\CacHeThongPhanTan\giuaKy\lab4_leader_election

python bully_simulator.py     # chạy toàn bộ kịch bản (~10 giây)
```

- Hoặc nhấp đúp `run_test.bat`.
- Cần console hiển thị tiếng Việt đúng: `chcp 65001` (bật sẵn trong `run_test.bat`).

**Kết quả mong đợi khi thành công:**

```plaintext
[SYSTEM] 5 nodes (P1 -> P5) initialized and listening on ports 5001-5005.
[SYSTEM] Initial Leader: P5. Cluster operating normally...

[SYSTEM] Active Leader P5 terminated.

[P1] Timeout detected! Initiating Election...
[P1] Send ELECTION -> P2, P3, P4, P5
[P2] Timeout detected! Initiating Election...
[P2] Send ELECTION -> P3, P4, P5
[P3] Recv ELECTION from P2 -> Reply OK
...
[P4] Send ELECTION -> P5
[P1] Got OK from higher node -> yield, waiting COORDINATOR
[P2] Got OK from higher node -> yield, waiting COORDINATOR
[P4] Timeout waiting for P5 -> NEW LEADER!
[P4] Broadcast COORDINATOR victory to P1, P2, P3
[P1] Recv COORDINATOR from P4 -> Leader=P4
[P2] Recv COORDINATOR from P4 -> Leader=P4
[P3] Recv COORDINATOR from P4 -> Leader=P4

=================================================================
[VERIFICATION] Cluster New Leader is: P4
[VERIFICATION] Consensus check: P1=4, P2=4, P3=4, P4=4
=================================================================
```

**Lỗi thường gặp:**

| Triệu chứng                                                     | Cách xử lý                                                                                    |
| --------------------------------------------------------------- | --------------------------------------------------------------------------------------------- |
| `python` không nhận lệnh                                        | Chưa cài Python hoặc chưa thêm vào PATH → cài Python 3 và mở PowerShell mới                   |
| `OSError: [WinError 10048] Address already in use`              | Port 5001–5005 đang bận → đóng tiến trình cũ hoặc chờ vài giây rồi chạy lại                   |
| Console lỗi font tiếng Việt                                     | Chạy `chcp 65001` trong PowerShell                                                            |
| Thứ tự các dòng `Timeout detected!` khác nhau giữa các lần chạy | Bình thường: các node phát hiện gần như đồng thời (cách nhau vài ms), kết quả cuối luôn là P4 |

## 11. Kết quả thực thi và ảnh chụp màn hình

Chương trình đã chạy thật trên máy (Python 3.11, Windows 11), ảnh chụp nằm trong `screenshots/`:

| Ảnh | Chạy lệnh gì | Kết quả thấy trong ảnh | File sinh ra |
| --- | --- | --- | --- |
| `screenshots/demoLab4.png` | `python bully_simulator.py` (terminal trong VS Code) | 5 node khởi tạo P1–P5 (port 5001–5005), Leader ban đầu P5; sau `[SYSTEM] Active Leader P5 terminated.`: các dòng `Timeout detected! Initiating Election...`, `Send ELECTION -> ...`, `Recv ELECTION from P... -> Reply OK`, `Recv OK from P...`, `Got OK from higher node -> yield, waiting COORDINATOR`, `Timeout waiting for P5 -> NEW LEADER!`, `Broadcast COORDINATOR victory to ...`, `Recv COORDINATOR from P4 -> Leader=P4`; cuối cùng **`[VERIFICATION] Cluster New Leader is: P4`** và **`Consensus check: P1=4, P2=4, P3=4, P4=4`** | `trace_output.log` (log console của lần chạy — lưu bằng `python bully_simulator.py | Tee-Object trace_output.log`) |
| `screenshots/election-trace.png` | `python bully_simulator.py | Select-Object -Last 36` (chụp bổ sung trong cửa sổ console riêng) | 36 dòng cuối của trace, từ `Timeout detected!` đến **`Consensus check: P1=4, P2=4, P3=4, P4=4`** | — |

- Không sinh file dữ liệu khác; chương trình chỉ in console và tự thoát sau ~10 giây.

## 12. Dữ liệu mẫu, file sinh ra và kết quả kiểm tra

Đã chạy lại khi hoàn thiện: `python bully_simulator.py` → **`[VERIFICATION] Cluster New Leader is: P4`**, **`Consensus check: P1=4, P2=4, P3=4, P4=4`**. **Lưu ý: lab này không có unit test riêng** — `bully_simulator.py` tự chạy kịch bản và tự kiểm chứng (in phần `[VERIFICATION]` ở cuối).

| File | Dữ liệu mẫu | Sinh ra khi chạy | Có trên GitHub |
| --- | --- | --- | --- |
| `bully_simulator.py` | Cấu hình cố định 5 node P1–P5 giao tiếp UDP trên `127.0.0.1`, port 5001–5005; kịch bản: P5 làm leader ban đầu → tắt P5 → P1–P3 time-out → bầu P4 | In console; lưu `trace_output.log` (log lần chạy) | Có |
| `test.txt` | **File ghi chú hướng dẫn chạy** (cách chạy `bully_simulator.py`, cách lưu log trên Linux/macOS/Windows) — không phải file test | Không | Có |
| `run_test.bat` | Script .bat chỉ gọi `python bully_simulator.py` (không có unit test) | — | Có |
| `REPORT.md`, `trace_output.log` | — | `trace_output.log`: log lần chạy thật | Có |
