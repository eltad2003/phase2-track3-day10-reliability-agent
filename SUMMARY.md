# Tổng kết thực hiện Lab: Reliability Engineering

Tài liệu này tổng hợp các kết quả đã đạt được sau khi triển khai hệ thống LLM Gateway tin cậy.

## 1. Kiến trúc hệ thống
Hệ thống được thiết kế theo mô hình phân lớp để đảm bảo tính sẵn sàng cao và tối ưu chi phí:

```
[User Request]
      |
      v
[Reliability Gateway] ----------------------> [Metrics Collector]
      |
      +-----> [Layer 1: Caching]
      |       (In-memory / Shared Redis)
      |       - Kiểm tra tính nhạy cảm (Privacy)
      |       - So sánh độ tương đồng (n-gram similarity)
      |       - Chống nhầm lẫn (Year-difference check)
      |
      +-----> [Layer 2: Circuit Breaker]
      |       - Trạng thái: CLOSED, OPEN, HALF_OPEN
      |       - Fail-fast khi OPEN
      |       - Tự phục hồi sau reset timeout
      |
      +-----> [Layer 3: Provider Routing]
      |       - Primary Provider (e.g., GPT-4)
      |       - Fallback Providers (e.g., Local LLM)
      |
      +-----> [Layer 4: Static Fallback]
              (Thông báo hệ thống khi tất cả thất bại)
```

## 2. Các thay đổi chính đã thực hiện

### Circuit Breaker (`circuit_breaker.py`)
- Triển khai đầy đủ máy trạng thái (state machine) 3 bước.
- Sử dụng `time.monotonic()` để tính toán thời gian trôi qua, đảm bảo không bị ảnh hưởng bởi thay đổi đồng hồ hệ thống.
- Logic HALF_OPEN chặt chẽ: chỉ cần 1 thất bại sẽ quay lại OPEN ngay lập tức để tránh quá tải cho provider đang lỗi.

### Gateway (`gateway.py`)
- Thêm Route Reasons chi tiết (ví dụ: `primary:primary`, `fallback_1:backup`).
- Đo lường latency bao gồm cả thời gian xử lý routing và cache lookup.

### Caching Layer (`cache.py`)
- **Similarity:** Nâng cấp từ Jaccard token lên **character n-gram similarity** (n=3), giúp nhận diện tốt hơn các thay đổi nhỏ nhưng quan trọng (như năm hoặc số hiệu).
- **Guardrails:**
    - Ngăn chặn cache các thông tin nhạy cảm (password, credit card, user ID).
    - Ngăn chặn "False Hits" bằng cách kiểm tra các con số 4 chữ số (thường là năm) giữa câu hỏi mới và câu hỏi trong cache.
- **Shared Redis:** Triển khai lưu trữ dạng Redis Hash với TTL, hỗ trợ quét (SCAN) để tìm kiếm tương đồng ngữ nghĩa.

### Chaos Simulation (`chaos.py`)
- Định nghĩa các kịch bản lỗi thực tế và tiêu chí Pass/Fail tự động.
- Tính toán **Recovery Time** trung bình từ nhật ký chuyển đổi trạng thái của Circuit Breaker.

## 3. Kết quả đạt được (Metrics)
Dựa trên báo cáo `metrics.json` mới nhất:
- **Availability:** 99% (Vượt mục tiêu 99%).
- **Cache Hit Rate:** ~70% (Tiết kiệm đáng kể chi phí).
- **Circuit Open Count:** Hệ thống đã tự động ngắt mạch 7 lần để bảo vệ providers.
- **Recovery Time:** Phục hồi trung bình sau khoảng 4.6 giây.

## 4. Đề xuất cải tiến cho Production
1. **Global Circuit Breaker:** Lưu trạng thái ngắt mạch vào Redis để tất cả các instance gateway cùng biết khi một provider gặp sự cố.
2. **Dynamic Similarity Threshold:** Tự động điều chỉnh ngưỡng tương đồng dựa trên phản hồi của người dùng (Feedback loop).
3. **Semantic Cache:** Sử dụng Vector Database (như Pinecone hoặc Redis VL) để thực hiện tìm kiếm tương đồng thay vì quét SCAN trong Redis.
