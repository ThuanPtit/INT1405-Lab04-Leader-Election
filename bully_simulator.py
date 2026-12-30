import socket
import threading
import time
import json
import sys

# ==============================================================================
# BÀI THỰC HÀNH: MÔ PHỎNG THUẬT TOÁN BẦU CHỌN LEADER PHÂN TÁN (BULLY ALGORITHM)
# ==============================================================================
# Thông số hệ thống:
# - Gồm 5 tiến trình/node mô phỏng đa luồng: P1, P2, P3, P4, P5.
# - Giao tiếp liên tiến trình hoàn toàn qua UDP Sockets trên Localhost (127.0.0.1).
# - Cấu chế phát hiện lỗi (Failure Detection): Heartbeat định kỳ kết hợp Timeout.
# - Kịch bản lỗi (Fault Injection): Buộc dừng Leader hiện tại (P5).
# ==============================================================================

NODES_CONFIG = {
    1: 5001,
    2: 5002,
    3: 5003,
    4: 5004,
    5: 5005
}

class BullyNode:
    """
    Đại diện cho một tiến trình phân tán (Node) độc lập trong cụm.
    Mỗi node chạy trên các luồng riêng biệt và lắng nghe trên socket UDP riêng.
    """
    def __init__(self, node_id, port, all_nodes):
        self.node_id = node_id
        self.port = port
        self.all_nodes = all_nodes
        self.current_leader = 5          # Leader mặc định ban đầu là P5 (node có ID cao nhất)
        self.is_alive = True
        self.is_election_in_progress = False
        self._election_lock = threading.Lock()
        # Ngưỡng timeout phát hiện Leader chết (giây) - dùng chung cho mọi node.
        # Heartbeat gửi mỗi 0.5s -> 2.0s tương đương 4 nhịp bị mất.
        self.timeout_limit = 2.0

        # Socket UDP cho node nhận dữ liệu
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.sock.bind(('127.0.0.1', self.port))

        # Cơ chế theo dõi phản hồi OK khi khởi xướng bầu chọn
        self.ok_received_event = threading.Event()
        self.received_ok = False

        # Quản lý Failure Detector: thời điểm nhận Heartbeat gần nhất từ Leader
        self.last_heartbeat_time = time.time()

        # Khởi tạo các tiểu trình hoạt động ngầm (Daemon Threads)
        self.listener_thread = threading.Thread(target=self._listen_socket, daemon=True)
        self.heartbeat_thread = threading.Thread(target=self._heartbeat_and_monitor_loop, daemon=True)

    def start(self):
        """Khởi động tiến trình lắng nghe socket và tiến trình kiểm tra lỗi"""
        self.listener_thread.start()
        self.heartbeat_thread.start()

    def terminate(self):
        """
        Mô phỏng lỗi Crash/Stop (Fault Injection)
        Đóng socket và hủy trạng thái hoạt động của node
        """
        self.is_alive = False
        try:
            self.sock.close()
        except Exception:
            pass

    def send_packet(self, target_id, msg_type):
        """Gửi gói tin JSON phân tán qua socket đến cổng của node đích"""
        if not self.is_alive:
            return
        payload = json.dumps({"type": msg_type, "sender": self.node_id}).encode('utf-8')
        target_port = self.all_nodes[target_id]
        
        # Dùng socket tạm thời để gửi dữ liệu không phong tỏa (non-blocking)
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            try:
                s.sendto(payload, ('127.0.0.1', target_port))
            except Exception:
                pass

    def _listen_socket(self):
        """Luồng lắng nghe và xử lý tin nhắn socket phân tán"""
        while self.is_alive:
            try:
                raw_data, _ = self.sock.recvfrom(2048)
                if not raw_data or not self.is_alive:
                    break
                message = json.loads(raw_data.decode('utf-8'))
                self._process_message(message)
            except Exception:
                break

    def _process_message(self, msg):
        """Phân tích cú pháp tin nhắn và thực thi giao thức Bully"""
        msg_type = msg.get("type")
        sender = msg.get("sender")

        # 1. Nhận tín hiệu Heartbeat từ Leader
        if msg_type == "HEARTBEAT":
            self.last_heartbeat_time = time.time()
            self.current_leader = sender

        # 2. Nhận thông điệp ELECTION từ node khác
        elif msg_type == "ELECTION":
            # Nếu ID của node nhận lớn hơn sender: Node nhận có quyền lực cao hơn -> Phản hồi OK
            if self.node_id > sender:
                print(f"[P{self.node_id}] Recv ELECTION from P{sender} -> Reply OK", flush=True)
                self.send_packet(sender, "OK")
                # Theo thuật toán Bully: node có ID cao hơn ngay lập tức tự mở cuộc bầu cử
                # của riêng nó (gửi ELECTION cho các node cao hơn nữa) để tìm ra node cao nhất.
                self._begin_election_async()

        # 3. Nhận phản hồi OK từ node cấp cao hơn
        elif msg_type == "OK":
            print(f"[P{self.node_id}] Recv OK from P{sender}", flush=True)
            self.received_ok = True
            self.ok_received_event.set()

        # 4. Nhận thông báo chiến thắng COORDINATOR từ tân Leader
        elif msg_type == "COORDINATOR":
            print(f"[P{self.node_id}] Recv COORDINATOR from P{sender} -> Leader=P{sender}", flush=True)
            self.current_leader = sender
            self.is_election_in_progress = False
            self.last_heartbeat_time = time.time()

    def _heartbeat_and_monitor_loop(self):
        """
        Cơ chế phát hiện lỗi tự động (Automated Failure Detection):
        - Nếu là Leader: Định kỳ phát tán HEARTBEAT cho tất cả các node.
        - Nếu là Follower: Đếm thời gian kể từ heartbeat cuối, nếu quá TIMEOUT -> Kích hoạt Bầu cử.
        """
        while self.is_alive:
            time.sleep(0.5)
            if not self.is_alive:
                break

            # Vai trò Leader: Phát heartbeat
            if self.current_leader == self.node_id:
                for target_id in self.all_nodes:
                    if target_id != self.node_id:
                        self.send_packet(target_id, "HEARTBEAT")
            else:
                # Vai trò Follower: Kiểm tra Timeout mất kết nối với Leader
                elapsed = time.time() - self.last_heartbeat_time

                # Mọi node dùng chung một ngưỡng timeout (2.0s) để phát hiện Leader chết.
                if elapsed > self.timeout_limit and not self.is_election_in_progress:
                    print(f"[P{self.node_id}] Timeout detected! Initiating Election...", flush=True)
                    self._begin_election_async()

    def _begin_election_async(self):
        """Bắt đầu một cuộc bầu cử nếu node chưa ở trong cuộc bầu cử nào (thread-safe)."""
        with self._election_lock:
            if self.is_election_in_progress or not self.is_alive:
                return
            self.is_election_in_progress = True
        threading.Thread(target=self.start_election, daemon=True).start()

    def start_election(self):
        """
        Thuật toán bầu cử Bully (Bully Election Protocol):
        1. Gửi tin nhắn ELECTION đến tất cả các node có ID cao hơn mình.
        2. Chờ phản hồi OK.
        3. Nếu nhận được OK -> Nhường quyền cho node cao hơn và chuyển sang chờ COORDINATOR.
        4. Nếu quá thời gian chờ (Timeout) mà không có ai phản hồi OK -> Bản thân là cao nhất, tuyên bố chiến thắng!
        """
        with self._election_lock:
            self.is_election_in_progress = True
        self.received_ok = False
        self.ok_received_event.clear()

        # Tập hợp tất cả các node có ID lớn hơn
        higher_nodes = [nid for nid in sorted(self.all_nodes.keys()) if nid > self.node_id]

        if higher_nodes:
            higher_str = ", ".join([f"P{nid}" for nid in higher_nodes])
            print(f"[P{self.node_id}] Send ELECTION -> {higher_str}", flush=True)
            for nid in higher_nodes:
                self.send_packet(nid, "ELECTION")

            # Chờ thông điệp OK từ node cấp cao hơn trong thời gian Timeout = 1.8 giây
            got_response = self.ok_received_event.wait(timeout=1.8)
            
            if not got_response:
                # Không nhận được phản hồi OK nào từ node cao hơn (do các node cao hơn đã chết)
                target_desc = f"P{higher_nodes[0]}" if len(higher_nodes) == 1 else "higher nodes"
                print(f"[P{self.node_id}] Timeout waiting for {target_desc} -> NEW LEADER!", flush=True)
                self.broadcast_coordinator()
            else:
                # Đã nhận được OK từ node cao hơn -> Đứng sang một bên chờ thông điệp COORDINATOR
                print(f"[P{self.node_id}] Got OK from higher node -> yield, waiting COORDINATOR", flush=True)
        else:
            # Không có node nào có ID cao hơn -> Tự động trở thành Leader
            print(f"[P{self.node_id}] No higher node -> NEW LEADER!", flush=True)
            self.broadcast_coordinator()

    def broadcast_coordinator(self):
        """Broadcast thông điệp COORDINATOR tới toàn bộ các node có ID thấp hơn"""
        self.current_leader = self.node_id
        self.is_election_in_progress = False
        lower_nodes = [nid for nid in sorted(self.all_nodes.keys()) if nid < self.node_id]
        lower_str = ", ".join([f"P{nid}" for nid in lower_nodes])
        print(f"[P{self.node_id}] Broadcast COORDINATOR victory to {lower_str}", flush=True)

        for nid in lower_nodes:
            self.send_packet(nid, "COORDINATOR")


# ==============================================================================
# HÀM ĐIỀU PHỐI KỊCH BẢN THỰC NGHIỆM (SIMULATION RUNNER)
# ==============================================================================
def main():
    print("=" * 65, flush=True)
    print("  DISTRIBUTED LEADER ELECTION SIMULATOR (BULLY ALGORITHM)  ", flush=True)
    print("=" * 65, flush=True)

    # 1. Khởi tạo 5 tiến trình P1 -> P5
    node_instances = {}
    for nid, port in NODES_CONFIG.items():
        node = BullyNode(nid, port, NODES_CONFIG)
        node_instances[nid] = node
        node.start()

    print("[SYSTEM] 5 nodes (P1 -> P5) initialized and listening on ports 5001-5005.", flush=True)
    print(f"[SYSTEM] Initial Leader: P5. Cluster operating normally...", flush=True)

    # Đợi cụm hoạt động và trao đổi heartbeat ổn định
    time.sleep(2.5)

    # 2. Fault Injection: Đột ngột tắt luồng Leader P5
    print("\n[SYSTEM] Active Leader P5 terminated.\n", flush=True)
    node_instances[5].terminate()

    # 3. Để các tiến trình tự động phát hiện timeout và tiến hành bầu cử
    time.sleep(5.5)

    # 4. Xác nhận trạng thái cuối cùng của cụm
    print("\n" + "=" * 65, flush=True)
    print(f"[VERIFICATION] Cluster New Leader is: P{node_instances[1].current_leader}", flush=True)
    print(f"[VERIFICATION] Consensus check: P1={node_instances[1].current_leader}, "
          f"P2={node_instances[2].current_leader}, P3={node_instances[3].current_leader}, "
          f"P4={node_instances[4].current_leader}", flush=True)
    print("=" * 65, flush=True)

    # Dọn dẹp tài nguyên trước khi thoát
    for n in node_instances.values():
        n.terminate()

if __name__ == "__main__":
    main()
