# Hướng dẫn chạy hệ thống (Step-by-Step)

Tài liệu này hướng dẫn cách cài đặt, kiểm thử và tạo báo cáo cho bài Lab Reliability.

## 1. Yêu cầu hệ thống
- Python 3.10+
- Docker (để chạy Redis Shared Cache)
- Công cụ dòng lệnh (PowerShell, Bash hoặc CMD)

## 2. Cài đặt môi trường
Mở terminal tại thư mục gốc của dự án và chạy các lệnh sau:

```bash
# Tạo môi trường ảo
python -m venv .venv

# Kích hoạt môi trường ảo (Windows)
.venv\Scripts\activate

# Cài đặt các thư viện cần thiết
pip install -e ".[dev]"
```

## 3. Chạy các bài kiểm tra (Tests)
Để đảm bảo tất cả các logic (Circuit Breaker, Gateway, Cache) hoạt động đúng:

```bash
# Chạy tất cả các test cơ bản
$env:PYTHONPATH="src"; pytest tests/test_config.py tests/test_gateway_contract.py tests/test_metrics.py tests/test_todo_requirements.py
```

*Lưu ý: Các test cho Redis sẽ tự động skip nếu bạn chưa bật Redis.*

## 4. Kiểm thử với Shared Redis Cache (Tùy chọn)
Nếu bạn có Docker, bạn có thể kiểm tra tính năng cache chia sẻ:

```bash
# Khởi động Redis container
docker-compose up -d

# Chạy test riêng cho Redis
$env:PYTHONPATH="src"; pytest tests/test_redis_cache.py
```

## 5. Chạy mô phỏng Chaos và tạo báo cáo
Đây là bước quan trọng nhất để xem hệ thống hoạt động ra sao dưới áp lực lỗi:

```bash
# 1. Chạy mô phỏng (tạo ra reports/metrics.json)
# Hệ thống sẽ chạy 200 requests cho mỗi kịch bản với concurrency=10 (Stretch Goal)
$env:PYTHONPATH="src"; .venv\Scripts\python scripts/run_chaos.py

# 2. Tạo báo cáo markdown (tạo ra reports/final_report.md)
# Báo cáo sẽ tự động đánh giá các chỉ số dựa trên SLO mục tiêu
.venv\Scripts\python scripts/generate_report.py
```

## 6. Cấu hình hệ thống
Bạn có thể thay đổi các thông số như tỷ lệ lỗi, ngưỡng Circuit Breaker, hoặc Backend Cache trong file:
`configs/default.yaml`

Ví dụ, để dùng Redis làm cache chính, hãy sửa:
```yaml
cache:
  backend: redis
```

## 7. Xem kết quả
- **Metrics chi tiết:** Xem tại `reports/metrics.json`.
- **Báo cáo tổng hợp:** Xem tại `reports/final_report.md`.
- **Tóm tắt kiến trúc:** Xem tại `SUMMARY.md`.
