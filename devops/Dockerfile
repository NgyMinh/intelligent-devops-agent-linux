FROM python:3.11-slim-bookworm

LABEL maintainer="DevOps Team <devops-team@example.com>"
LABEL description="Intelligent DevOps Agent with Linux Monitoring Tools & MCP Server"
LABEL version="1.0.0"

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    DEBIAN_FRONTEND=noninteractive \
    TZ=Asia/Ho_Chi_Minh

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

WORKDIR /app

COPY agent/requirements.txt /app/agent/requirements.txt
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -r /app/agent/requirements.txt

COPY agent/ /app/agent/
COPY scripts/ /app/scripts/

RUN chmod -R +x /app/scripts/

RUN useradd -m -u 1001 devopsagent && \
    chown -R devopsagent:devopsagent /app

USER devopsagent

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD curl -fsS http://localhost:8000/health || exit 1

CMD ["python3", "-m", "agent.web_api"]
