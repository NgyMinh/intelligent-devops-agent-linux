# ==============================================================================
# DỰ ÁN: Intelligent DevOps Services using Linux Tools and Agentic AI
# PHÂN CÔNG: THÀNH VIÊN 1 - DevOps & Hạ tầng
# MÔ TẢ: Dockerfile đóng gói AI Agent và bộ công cụ Linux thành Container
# ==============================================================================

# Sử dụng Python 3.11 trên nền tảng Debian/Linux tối ưu cho DevOps
FROM python:3.11-slim-bookworm

# Thiết lập nhãn metadata
LABEL maintainer="DevOps Team <devops-team@example.com>"
LABEL description="Intelligent DevOps Agent with Linux Monitoring Tools & MCP Server"
LABEL version="1.0.0"

# Thiết lập các biến môi trường chuẩn trong Docker container
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    DEBIAN_FRONTEND=noninteractive \
    TZ=Asia/Ho_Chi_Minh

# Cài đặt các công cụ Linux DevOps thiết yếu và Docker CLI để tương tác hạ tầng thật
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    wget \
    procps \
    htop \
    net-tools \
    iproute2 \
    dnsutils \
    ca-certificates \
    docker.io \
    && rm -rf /var/lib/apt/lists/*

# Thiết lập thư mục làm việc chính
WORKDIR /app

# Sao chép và cài đặt các thư viện Python trước để tận dụng Docker layer cache
COPY agent/requirements.txt /app/agent/requirements.txt
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -r /app/agent/requirements.txt

# Sao chép toàn bộ mã nguồn vào container
COPY agent/ /app/agent/
COPY scripts/ /app/scripts/

# Cấp quyền thực thi cho các script
RUN chmod -R +x /app/scripts/

# Tạo người dùng non-root để tăng cường bảo mật container
RUN useradd -m -u 1001 devopsagent && \
    chown -R devopsagent:devopsagent /app

# Chuyển sang người dùng devopsagent (hoặc giữ root nếu cần đặc quyền can thiệp hệ thống sâu)
USER devopsagent

# Mở cổng Web Dashboard của AI Agent
EXPOSE 8000

# Thiết lập Healthcheck kiểm tra Web API & tiến trình agent còn hoạt động
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD curl -fsS http://localhost:8000/health || exit 1

# Lệnh khởi chạy mặc định: Chạy FastAPI Web Dashboard & AI Agent tự hành
CMD ["python3", "-m", "agent.web_api"]
