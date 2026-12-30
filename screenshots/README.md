# Ảnh minh chứng — LAB 04 — Distributed Leader Election Simulator (Bully)

Thư mục này đang **trống** (chưa có ảnh thực tế). Chụp trên máy của bạn rồi lưu đúng tên dưới đây.

| Tệp | Cách chụp | Phải thấy gì |
|---|---|---|
| `election-trace.png` | Mở PowerShell trong `lab4_leader_election`, chạy `python bully_simulator.py`; chụp cửa sổ terminal | Thấy các dòng `Send ELECTION`, `Recv ELECTION ... Reply OK`, `Recv OK from P...`, `Broadcast COORDINATOR`, `NEW LEADER!` và khối `[VERIFICATION] Cluster New Leader is: P4` + `Consensus check: P1=4, P2=4, P3=4, P4=4` |
| `design-report.png` | Mở `BaoCao_ThietKe_Bully_Algorithm.docx` bằng WPS/Word, chụp trang đầu | Tiêu đề báo cáo, thông tin sinh viên, sơ đồ kiến trúc, phần phân tích O(N²) |

## Cách chụp nhanh trên Windows

1. `Win + Shift + S` → chọn vùng → lưu vào thư mục này với tên đúng bảng trên.
2. Hoặc `Win + PrtSc` (chụp toàn màn hình, ảnh vào `Pictures\Screenshots`), rồi copy sang đây và đổi tên.
3. Sau khi có ảnh: mở `../README.md`, mục 11, thay ghi chú bằng `![mô tả](screenshots/<tên>.png)` v.v.

Không dùng ảnh từ Internet hoặc ảnh dựng lại từ kết quả không chạy.
