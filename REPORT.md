# BÁO CÁO THIẾT KẾ KIẾN TRÚC HỆ THỐNG
## CHỦ ĐỀ: MÔ PHỎNG BẦU CHỌN LEADER PHÂN TÁN (DISTRIBUTED LEADER ELECTION SIMULATOR)
**Môn học:** Các hệ thống phân tán (Distributed Systems)  
**Thuật toán triển khai:** Thuật toán Bully (Garcia-Molina Bully Algorithm)  

---

### 1. TỔNG QUAN KIẾN TRÚC HỆ THỐNG (SYSTEM ARCHITECTURE)

Hệ thống được thiết kế theo mô hình cụm phân tán phi tập trung không chia sẻ bộ nhớ (shared-nothing architecture), gồm 5 tiến trình độc lập từ $P_1$ đến $P_5$.

```
+-----------------------------------------------------------------------+
|                         DISTRIBUTED CLUSTER                           |
|                                                                       |
|  +------------------+    UDP Sockets (Loopback)   +----------------+  |
|  |     Node P1      |<===========================>|    Node P2     |  |
|  |  (Port: 5001)    |                             |  (Port: 5002)  |  |
|  +------------------+                             +----------------+  |
|           ^                                                ^          |
|           |          +-------------------------+           |          |
|           +=========>|         Node P3         |<==========+          |
|           |          |       (Port: 5003)      |           |          |
|           v          +-------------------------+           v          |
|  +------------------+                               +--------------+  |
|  |     Node P4      |<=============================>|   Node P5    |  |
|  |  (Port: 5004)    |    [Initial Leader / Crash]   | (Port: 5005) |  |
|  +------------------+                               +--------------+  |
+-----------------------------------------------------------------------+
```

#### 1.1. Kiến trúc Đa luồng (Multi-Threaded Architecture)
Mỗi node (tiến trình) được cô lập không gian xử lý và sở hữu các tiểu trình độc lập:
1. **Listener Thread (Luồng nhận tin)**: Liên tục lắng nghe trên socket UDP riêng biệt (cổng 5001 - 5005), giải mã gói tin JSON bất đồng bộ và chuyển cho bộ xử lý giao thức (`_process_message`).
2. **Heartbeat & Monitor Thread (Luồng giám sát & Phát tín hiệu)**:
   - Nếu là Leader: Phát định kỳ tín hiệu `HEARTBEAT` tới tất cả các node trong cụm.
   - Nếu là Follower: Đếm thời gian kể từ lần cuối nhận được heartbeat từ Leader hiện tại.
3. **Election Execution Worker (Luồng xử lý Bầu cử)**: Được tạo khi có sự kiện quá hạn (Timeout) hoặc khi nhận gói `ELECTION`, chịu trách nhiệm gửi thông điệp tới các node có định danh cao hơn và đợi phản hồi `OK`.

---

### 2. LOGIC GIAO THỨC BẦU CHỌN (ELECTION PROTOCOL LOGIC)

Thuật toán Bully dựa trên tiên đề: **Node đang hoạt động có ID lớn nhất sẽ luôn được bầu làm Leader (Coordinator)**.

#### 2.1. Quy trình thông điệp (Message Flow)
Hệ thống sử dụng 4 loại thông điệp cơ bản:
- `HEARTBEAT`: Duy trì trạng thái sống của Leader gửi tới các follower.
- `ELECTION`: Yêu cầu mở cuộc bầu cử, gửi từ node $P_i$ tới tất cả các node $P_j$ có $j > i$.
- `OK`: Phản hồi xác nhận của $P_j$ gửi lại cho $P_i$ ($j > i$), thông báo rằng $P_j$ còn sống và sẽ đứng ra tiếp quản cuộc bầu cử.
- `COORDINATOR`: Thông điệp chiến thắng, broadcast từ tân Leader tới tất cả các node có ID thấp hơn ($P_k$ với $k < \text{new\_leader}$).

#### 2.2. Trình tự thực thi trong kịch bản mô phỏng
1. **Trạng thái ổn định ban đầu**: $P_5$ (ID cao nhất) đóng vai trò Coordinator, định kỳ gửi `HEARTBEAT` cho $P_1, P_2, P_3, P_4$.
2. **Bơm lỗi (Fault Injection)**: Luồng của $P_5$ bị buộc dừng đột ngột (Crash Failure). Cổng socket 5005 bị đóng.
3. **Kích hoạt bầu cử**:
   - $P_2$ phát hiện quá thời gian chờ không nhận được Heartbeat từ $P_5$.
   - $P_2$ broadcast `ELECTION` tới tập các node có ID lớn hơn nó: $\{P_3, P_4, P_5\}$.
4. **Nhường quyền (Take-over)**:
   - $P_3$ và $P_4$ nhận được `ELECTION` từ $P_2$. Do $ID_{P3}, ID_{P4} > ID_{P2}$, cả hai gửi thông điệp `OK` về cho $P_2$.
   - Khi nhận `OK`, $P_2$ biết đã có node cấp cao hơn còn sống nên lùi lại trạng thái chờ `COORDINATOR`.
   - $P_4$ (node sống có ID cao nhất) tiếp quản và gửi `ELECTION` tới $\{P_5\}$.
5. **Tuyên bố chiến thắng**:
   - $P_4$ chờ phản hồi từ $P_5$. Do $P_5$ đã chết, thời gian chờ `ok_received_event.wait(timeout=1.8)` hết hạn.
   - $P_4$ tự phong mình làm tân Leader (`NEW LEADER!`).
   - $P_4$ gửi gói `COORDINATOR` tới toàn bộ các node cấp dưới: $\{P_1, P_2, P_3\}$. Cả cụm đạt đồng thuận (Consensus).

---

### 3. CƠ CHẾ PHÁT HIỆN LỖI TỰ ĐỘNG (AUTOMATED FAILURE DETECTION)

Hệ thống triển khai cơ chế **Heartbeat-based Timeout Detector** (Bộ phát hiện lỗi dựa trên nhịp tim định kỳ):

1. **Chu kỳ nhịp tim ($T_{\text{heartbeat}}$)**: Leader $P_5$ định kỳ $0.5\text{s}$ gửi gói UDP `HEARTBEAT` tới toàn bộ follower.
2. **Cập nhật mốc thời gian sống (`last_heartbeat_time`)**: Mỗi khi một follower nhận gói tin này, nó cập nhật lại thời điểm hiện tại `time.time()`.
3. **Cửa sổ quá hạn ($T_{\text{timeout}}$)**: 
   - Nếu $\Delta t = \text{CurrentTime} - \text{last\_heartbeat\_time} > T_{\text{timeout}}$, follower kết luận Leader đã chết.
   - Nhằm tránh hiện tượng bão bầu cử đồng thời (Thundering Herd Problem), ngưỡng timeout của các node có thể được bố trí chênh lệch (staggered timeout) hoặc sử dụng cờ kiểm tra `is_election_in_progress`.

---

### 4. PHÂN TÍCH ĐỘ PHỨC TẠP VÀ CHI PHÍ THÔNG ĐIỆP (MESSAGE COMPLEXITY ANALYSIS)

#### 4.1. Chi phí tin nhắn (Message Overhead)
Gọi $N$ là tổng số node trong hệ thống.
- **Trường hợp tốt nhất (Best-case)**:
  Node có ID cao thứ nhì (ngay dưới Leader, ví dụ $P_{N-1}$) phát hiện sự cố trước.
  - $P_{N-1}$ chỉ gửi 1 tin nhắn `ELECTION` đến $P_N$.
  - Sau timeout, $P_{N-1}$ gửi $N - 2$ tin nhắn `COORDINATOR`.
  - $\Rightarrow$ Tổng số tin nhắn: $O(N)$.
- **Trường hợp xấu nhất (Worst-case)**:
  Node có ID thấp nhất ($P_1$) phát hiện sự cố đầu tiên:
  - $P_1$ gửi $(N - 1)$ tin nhắn `ELECTION`.
  - Các node $P_2, \dots, P_{N-1}$ lần lượt phản hồi $(N - 2)$ tin nhắn `OK`.
  - Tiếp theo, $P_2$ lại gửi $(N - 2)$ tin `ELECTION`... Quá trình dây chuyền tiếp tục cho tới $P_{N-1}$.
  - Tổng số thông điệp bầu chọn:
    $$\sum_{i=1}^{N-1} (N - i) = \frac{(N-1)N}{2} \in O(N^2)$$
  - Cộng thêm giai đoạn phản hồi `OK` và broadcast `COORDINATOR`, tổng chi phí thông điệp đạt cực đại: $\mathcal{O}(N^2)$.

#### 4.2. Độ trễ (Latency)
- Thuật toán Bully có ưu điểm nổi bật là **độ trễ hội tụ rất thấp**: Thời gian bầu chọn chỉ mất tối đa qua 3 chặng thông điệp (Turnaround rounds):
  $$\text{Round 1 (Election)} \rightarrow \text{Round 2 (Take-over)} \rightarrow \text{Round 3 (Coordinator)}$$
- Khi so sánh với **Ring Algorithm**:
  - Ring Algorithm có chi phí tin nhắn ổn định hơn: $2N$ thông điệp ($O(N)$).
  - Tuy nhiên, độ trễ của Ring Algorithm là tuần tự theo vòng: $2N$ bước truyền mạng, chậm hơn đáng kể so với việc gửi song song của Bully.

| Tiêu chí | Bully Algorithm | Ring Algorithm | Raft / Paxos (Thực tế) |
| :--- | :--- | :--- | :--- |
| **Độ phức tạp thông điệp (Worst)** | $O(N^2)$ (Rất cao) | $O(N)$ (Trung bình) | $O(N)$ |
| **Độ trễ thời gian (Turnaround)** | Nhỏ (2 - 3 vòng) | Lớn ($2N$ bước tuần tự) | Nhỏ (1 RTT) |
| **Tính chịu lỗi mạng (Partition)**| Dễ bị Split-Brain nếu phân vùng | Yêu cầu vòng khép kín | Đạt Quorum đa số ($> N/2$) |

---

### 5. KẾT LUẬN VÀ BÀI HỌC THỰC NGHIỆM

Chương trình mô phỏng đã chứng minh đầy đủ tính đúng đắn của Thuật toán Bully:
- Khởi tạo và đồng bộ trạng thái giữa 5 tiến trình độc lập qua Socket UDP.
- Tự động phát hiện sự cố sập nguồn của Leader $P_5$ thông qua cơ chế Heartbeat/Timeout.
- Thực hiện cơ chế nhường quyền và bảo đảm $P_4$ (node còn sống có ID cao nhất) được bầu làm Leader mới với tính nhất quán tuyệt đối ($100\%$ các node $P_1, P_2, P_3$ ghi nhận $P_4$).
