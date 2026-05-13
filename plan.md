# Kế hoạch thực hiện Lab: Reliability Engineering for Production Agents

Tài liệu này hướng dẫn chi tiết các bước cần thực hiện để hoàn thành bài lab về xây dựng lớp tin cậy (reliability layer) cho LLM Agent Gateway.

## Mục tiêu bài Lab
1. Triển khai Circuit Breaker state machine (CLOSED, OPEN, HALF_OPEN).
2. Tối ưu hóa Fallback routing với Route Reasons rõ ràng.
3. Nâng cấp Cache (In-memory & Shared Redis) với Similarity logic và Privacy Guardrails.
4. Xây dựng bộ chỉ số (Metrics) và các kịch bản hỗn loạn (Chaos Scenarios).
5. Tạo báo cáo phân tích hiệu năng và độ tin cậy.

---

## Giai đoạn 1: Thiết lập và Đánh giá Baseline (30 phút)
Mục tiêu: Thiết lập môi trường và hiểu trạng thái hiện tại của hệ thống.

1.  **Khởi tạo môi trường:**
    ```bash
    python -m venv .venv
    # Windows:
    .venv\Scripts\activate
    pip install -e ".[dev]"
    ```
2.  **Kiểm tra baseline:**
    - Chạy `make test` để xem các test case đang fail (đặc biệt là `test_todo_requirements.py`).
    - Chạy `make run-chaos` để tạo file `reports/metrics.json` ban đầu.
3.  **Phân tích TODO:** Đọc kỹ các ghi chú `TODO(student)` trong:
    - `src/reliability_lab/circuit_breaker.py`
    - `src/reliability_lab/gateway.py`
    - `src/reliability_lab/cache.py`
    - `src/reliability_lab/chaos.py`

---

## Giai đoạn 2: Circuit Breaker & Fallback (45 phút)
Mục tiêu: Tránh hiện tượng "retry storm" và tự động chuyển đổi giữa các provider.

### 1. Triển khai Logic trong `circuit_breaker.py`
*   **`allow_request()`**: Kiểm tra nếu trạng thái là `OPEN`, so sánh `opened_at` với `reset_timeout_seconds`. Nếu đủ thời gian, chuyển sang `HALF_OPEN`.
*   **`record_success()`**: 
    - Reset `failure_count`.
    - Nếu đang ở `HALF_OPEN`, tăng `success_count`. Nếu đạt `success_threshold`, chuyển về `CLOSED`.
*   **`record_failure()`**:
    - Tăng `failure_count`.
    - Nếu đang ở `HALF_OPEN`, quay lại `OPEN` ngay lập tức.
    - Nếu đang ở `CLOSED`, chuyển sang `OPEN` nếu vượt `failure_threshold`.

### 2. Tối ưu Gateway trong `gateway.py`
*   Cập nhật `route` reasons: Thay vì chỉ "primary", hãy dùng `"primary:gpt4"`, `"fallback:backup_provider"`, hoặc `"cache_hit:0.95"`.
*   Thêm logic tính toán latency bao quát toàn bộ quá trình routing.

**Option tối ưu:** Sử dụng `time.monotonic()` cho các phép tính khoảng thời gian để tránh lỗi do thay đổi giờ hệ thống.

---

## Giai đoạn 3: In-memory Cache & Semantic Similarity (45 phút)
Mục tiêu: Giảm chi phí và latency bằng cách tái sử dụng câu trả lời tương tự.

### 1. Nâng cấp Similarity trong `cache.py`
*   **Thay thế Jaccard mặc định:** Sử dụng `numpy` để tính toán Cosine Similarity trên TF-IDF hoặc n-gram overlap.
*   **Triển khai Guardrails:**
    - `_is_uncacheable(query)`: Kiểm tra từ khóa nhạy cảm (privacy).
    - `_looks_like_false_hit(query, cached_key)`: So sánh các con số (năm, ID) để tránh nhầm lẫn (ví dụ: "refund 2024" vs "refund 2026").

### 2. Sửa lỗi `test_todo_requirements.py`
*   Đảm bảo similarity threshold đủ cao (ví dụ 0.9 - 0.95) để vượt qua các test case về nhầm lẫn ngữ cảnh.

---

## Giai đoạn 4: Shared Redis Cache (45 phút)
Mục tiêu: Chia sẻ cache giữa nhiều instance gateway bằng Redis.

1.  **Khởi động Redis:** `make docker-up` (Yêu cầu Docker).
2.  **Triển khai `SharedRedisCache`:**
    *   **`set()`**: Dùng `hset` lưu hash map `{query, response}` và `expire` để thiết lập TTL.
    *   **`get()`**: 
        - Thử `hget` cho exact match trước (tối ưu tốc độ).
        - Nếu không thấy, dùng `scan_iter` để duyệt các key có prefix và tính similarity locally.
3.  **Xử lý lỗi:** Đảm bảo hệ thống vẫn hoạt động (fallback về no-cache) nếu Redis mất kết nối.

---

## Giai đoạn 5: Metrics & Chaos Scenarios (45 phút)
Mục tiêu: Mô phỏng các tình huống lỗi thực tế và đo lường khả năng phục hồi.

1.  **Thêm Scenario trong `chaos.py`:**
    - `primary_timeout_100`: Provider chính chết hoàn toàn.
    - `primary_flaky_50`: Provider chính chập chờn (50% fail).
    - `cache_stress`: Tập trung các câu hỏi tương tự để test cache hit/false-hit.
2.  **Tính toán Recovery Time:** Triển khai logic trong `calculate_recovery_time_ms` dựa trên `transition_log`.

---

## Giai đoạn 6: Load Test & Báo cáo Tổng hợp (30 phút)

1.  **Chạy Load Test:** Điều chỉnh `configs/default.yaml` để tăng số lượng request và concurrency.
2.  **Tạo báo cáo:**
    - Chạy `make run-chaos` và `make report`.
    - Sao chép `reports/report_template.md` thành `reports/final_report.md` và điền đầy đủ thông tin.

---

## Các tài liệu bàn giao sau khi thực hiện
Sau khi hoàn thành, bạn cần cung cấp:
1.  **`SUMMARY.md`**: Tổng hợp kiến trúc hệ thống, các thay đổi chính và kết quả metrics đạt được.
2.  **`RUN_GUIDE.md`**: Hướng dẫn từng bước để cài đặt, chạy test và tái hiện báo cáo.

---

## Đề xuất tối ưu nhất (Best Practices)
*   **Circuit Breaker:** Nên lưu trạng thái Circuit Breaker vào Redis (thay vì chỉ lưu trong memory) nếu hệ thống chạy đa instance để có cái nhìn nhất quán về sức khỏe provider.
*   **Similarity:** Nếu có thể, hãy sử dụng Local Embeddings (như FastText hoặc Sentence-Transformers loại nhẹ) để có độ chính xác cao hơn thay vì chỉ so sánh token.
*   **Monitoring:** Tích hợp logging chi tiết cho mỗi lần Circuit Breaker chuyển trạng thái để dễ dàng debug trong production.
