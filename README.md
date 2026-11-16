# Configure and Deploy Intelligent DevOps Services using Linux Tools and Agentic AI

> **Đề tài bài tập lớn**: Tự động hóa hạ tầng Linux kết hợp với Trí tuệ nhân tạo tự hành (Agentic AI) thông qua giao thức **MCP (Model Context Protocol)** để giám sát, phát hiện sự cố hệ thống và tự động đề xuất phương án xử lý (Self-Healing).

---

## 📑 Bảng Phân Công Công Việc Nhóm 2 Người

| Thành viên | Vai trò chính | Trách nhiệm chi tiết | Thư mục & Tệp tin phụ trách |
| :--- | :--- | :--- | :--- |
| **Thành viên 1** | **Kỹ sư DevOps & Hạ tầng** | - Thiết kế & tối ưu hóa `Dockerfile` đa nền tảng trên Linux.<br>- Dàn dựng orchestration hệ thống với `docker-compose.yml`.<br>- Xây dựng luồng CI/CD Pipeline tự động qua `Jenkinsfile` (Audit, Lint, Test, Scan, Deploy).<br>- Quản lý mạng container, volumes, bảo mật socket và giám sát container mục tiêu (`target-service`). | `devops/Dockerfile`<br>`devops/docker-compose.yml`<br>`devops/Jenkinsfile` |
| **Thành viên 2** | **Chuyên viên AI Agent & MCP** | - Xây dựng **MCP Server** (`mcp_server.py`) theo giao thức Model Context Protocol chuẩn.<br>- Phát triển bộ công cụ Linux Toolkit (CPU, RAM, Disk, Systemd, Logs, Docker).<br>- Phát triển logic lõi cho **AI Agent** (`agent_core.py`): Vòng lặp ReAct, Anomaly Detection, tích hợp LLM (Gemini/OpenAI/Fallback) và cơ chế tự phục hồi (Self-Healing).<br>- Quản lý dependencies (`requirements.txt`) và viết Unit Tests (`test_mcp_tools.py`). | `agent/mcp_server.py`<br>`agent/agent_core.py`<br>`agent/config.py`<br>`agent/requirements.txt`<br>`agent/tests/` |
| **Cả 2 Thành viên** | **Phụ trách chung** | - Viết shell script tự động cài đặt môi trường trên Ubuntu (`setup_env.sh`).<br>- Viết kịch bản giả lập sự cố hệ thống để kiểm thử (`simulate_incident.sh`).<br>- Hoàn thiện tài liệu kiến trúc, báo cáo và chuẩn bị kịch bản nghiệm thu/demo. | `scripts/setup_env.sh`<br>`scripts/simulate_incident.sh`<br>`README.md`<br>`.env.example` |

---

## 🏗️ Kiến Trúc Hệ Thống (System Architecture)

Hệ thống được thiết kế theo mô hình **Agentic AI & Protocol-driven Architecture**, tách bạch giữa tầng **Thu thập dữ liệu hạ tầng (MCP Server)** và tầng **Suy luận & Ra quyết định (AI Agent)**:

```mermaid
flowchart TD
    subgraph Infrastructure ["Hạ Tầng Linux & Dịch Vụ Mục Tiêu (Thành viên 1)"]
        OS["Ubuntu Linux OS\n(Kernel /proc, /var/log, systemd)"]
        DockerSock["Docker Daemon Socket\n(/var/run/docker.sock)"]
        TargetApp["Target Web Service\n(Nginx Container :8080)"]
    end

    subgraph MCPLayer ["MCP Server Layer (Thành viên 2)"]
        MCPToolkit["Linux DevOps Toolkit\n(psutil, systemctl, journalctl, docker CLI)"]
        MCPServer["MCP Server (JSON-RPC / stdio)\n- get_system_metrics()\n- check_service_status()\n- read_system_logs()\n- execute_remediation()"]
    end

    subgraph AgentLayer ["Agentic AI Reasoning Engine (Thành viên 2)"]
        AgentCore["AI Agent Core Loop\n(Observe -> Orient -> Decide -> Act)"]
        LLM["LLM Provider\n(Google Gemini / OpenAI / Local Expert)"]
        AnomalyDetector["Bộ Phát Hiện Bất Thường (Threshold Engine)\n(CPU > 90%, RAM > 90%, Service Dead)"]
    end

    subgraph CICD ["CI/CD Pipeline (Thành viên 1)"]
        Jenkins["Jenkins Pipeline\n(Lint -> Test -> Security Scan -> Docker Build -> Deploy)"]
    end

    OS -->|Thu thập CPU, RAM, Disk, Uptime| MCPToolkit
    DockerSock -->|Theo dõi trạng thái container| MCPToolkit
    TargetApp -.->|Giám sát liên tục| MCPToolkit

    MCPToolkit --> MCPServer
    MCPServer <==>|Giao thức MCP| AgentCore

    AgentCore --> AnomalyDetector
    AnomalyDetector -->|Khi có sự cố| LLM
    LLM -->|Root Cause Analysis & Remediation Plan| AgentCore
    AgentCore -->|Thực thi tự phục hồi| MCPServer
    MCPServer -->|Restart service / Clean cache| OS

    Jenkins -->|Tự động kiểm thử & Triển khai| Infrastructure
```

### Luồng Hoạt Động (Data Flow & ReAct Pattern)

1. **Observe (Quan sát)**: Định kỳ mỗi 30 giây, AI Agent gọi MCP Server để thu thập metrics phần cứng (`top`, `free -m`, `df -h`) và kiểm tra trạng thái các dịch vụ sống còn (`systemctl is-active`, `docker ps`).
2. **Orient (Phân tích bất thường)**: Nếu CPU/RAM vượt ngưỡng nguy cấp hoặc dịch vụ mục tiêu bị crash, Agent thu thập thêm 50 dòng log gần nhất (`journalctl` / `/var/log`).
3. **Decide (Suy luận)**: Dữ liệu sự cố được đóng gói vào ngữ cảnh (context) gửi cho LLM. AI tiến hành phân tích nguyên nhân gốc rễ (Root Cause Analysis - RCA), xác định mức độ nguy cấp (SEV-1 đến SEV-3) và tạo kế hoạch khắc phục.
4. **Act (Khắc phục)**: Nếu bật cờ `AUTO_REMEDIATION=true`, Agent tự động gọi công cụ MCP để khôi phục dịch vụ (Self-Healing) qua danh sách Whitelist an toàn.

---

## 📁 Cấu Trúc Thư Mục Dự Án

```text
intelligent-devops-agent-linux/
├── .env.example                     # File biến môi trường mẫu
├── .gitignore                       # File loại trừ git (venv, pycache, logs)
├── README.md                        # Tài liệu tổng quan kiến trúc và hướng dẫn
│
├── agent/                           # PHỤ TRÁCH: THÀNH VIÊN 2 (AI Agent & MCP)
│   ├── config.py                    # Cấu hình tập trung, ngưỡng tài nguyên, whitelist
│   ├── requirements.txt             # Danh sách thư viện Python cần thiết
│   ├── mcp_server.py                # MCP Server & Bộ công cụ Linux DevOps Toolkit
│   ├── agent_core.py                # Logic cốt lõi của AI Agent & LLM Reasoning Engine
│   └── tests/                       # Kiểm thử tự động (Unit Test)
│       └── test_mcp_tools.py        # Test cases kiểm tra các tool của MCP Server
│
├── devops/                          # PHỤ TRÁCH: THÀNH VIÊN 1 (DevOps & Hạ tầng)
│   ├── Dockerfile                   # Đóng gói AI Agent và công cụ Linux vào Container
│   ├── docker-compose.yml           # Dàn dựng Agent, Target Service và Jenkins
│   └── Jenkinsfile                  # Luồng CI/CD Pipeline tự động hóa 7 giai đoạn
│
└── scripts/                         # PHỤ TRÁCH CHUNG
    ├── setup_env.sh                 # Script tự động cài đặt môi trường trên Ubuntu Linux
    └── simulate_incident.sh         # Script giả lập sự cố hệ thống để test AI
```

---

## 🚀 Hướng Dẫn Cài Đặt & Triển Khai (Trên Ubuntu Linux)

### Bước 1: Chuẩn bị và Cài đặt Tự động

Chạy script tự động hóa để cài đặt toàn bộ công cụ cần thiết (Python, Docker, Docker Compose, venv, packages):

```bash
# Cấp quyền thực thi và chạy script cài đặt
chmod +x scripts/setup_env.sh
./scripts/setup_env.sh
```

Script sẽ tự động tạo môi trường ảo Python tại `.venv` và file cấu hình `.env`.

---

### Bước 2: Cấu hình Biến Môi Trường (`.env`)

Mở file `.env` để kiểm tra hoặc cập nhật thông tin:

```bash
nano .env
```

```ini
# Chế độ LLM: 'mock' (chạy offline không cần mạng), 'gemini' hoặc 'openai'
LLM_PROVIDER=mock
MODEL_NAME=gemini-2.0-flash

# Điền API Key nếu bạn chọn LLM_PROVIDER=gemini hoặc openai:
GEMINI_API_KEY=your_actual_api_key_here

# Chu kỳ kiểm tra (giây)
CHECK_INTERVAL_SECONDS=15

# Tự động khắc phục sự cố (true: tự phục hồi, false: chỉ đề xuất giải pháp)
AUTO_REMEDIATION=true
```

---

### Bước 3: Chạy & Kiểm Thử Thành Phần AI (Thành viên 2)

```bash
# 1. Kích hoạt môi trường ảo
source .venv/bin/activate

# 2. Kiểm thử độc lập bộ công cụ Linux DevOps qua MCP Toolkit
python3 -m agent.mcp_server --test

# 3. Chạy Unit Test tự động (Pytest)
pytest -v agent/tests/test_mcp_tools.py

# 4. Chạy chẩn đoán nhanh hệ thống 1 lần (Single-shot diagnosis)
python3 -m agent.agent_core --once

# 5. Khởi động AI Agent ở chế độ giám sát tự hành liên tục
python3 -m agent.agent_core
```

---

### Bước 4: Triển Khai Hạ Tầng Container & CI/CD (Thành viên 1)

#### 1. Khởi chạy toàn bộ stack với Docker Compose:
```bash
cd devops
docker compose up -d

# Kiểm tra trạng thái các container:
docker compose ps
```

Dịch vụ mục tiêu sẽ lắng nghe tại: `http://localhost:8080/`

#### 2. Kiểm tra log của AI Agent trong container:
```bash
docker compose logs -f devops-agent
```

#### 3. Chạy CI/CD Pipeline với Jenkins:
- Nhập tệp `devops/Jenkinsfile` vào Jenkins Pipeline Job.
- Pipeline sẽ tự động thực hiện: Audit môi trường -> Kiểm tra Linting -> Chạy Unit Test -> Build Docker Image -> Scan Trivy -> Deploy Stack.

---

## 🧪 Kịch Bản Demo: Giả Lập Sự Cố & Tự Phục Hồi (Self-Healing)

Nhóm có thể trình diễn trực tiếp tính năng thông minh của hệ thống trước giảng viên/hội đồng bằng script `simulate_incident.sh`:

### 💥 Kịch bản 1: Đánh sập dịch vụ mục tiêu (Target Service Crash)

```bash
# Terminal 1: AI Agent đang chạy giám sát
python3 -m agent.agent_core

# Terminal 2: Giả lập đánh sập dịch vụ Nginx
./scripts/simulate_incident.sh --service-down
```
- **Hiện tượng**: AI Agent phát hiện sự kiện `SERVICE_DOWN` trong vòng 15 giây.
- **Phân tích của AI**: LLM gắn nhãn `SEV-1 (Critical)`, phân tích log và xác định dịch vụ đã dừng bất thường.
- **Hành động (Remediation)**: Nếu `AUTO_REMEDIATION=true`, Agent tự động gọi lệnh `restart_docker_container` để phục hồi Nginx, đưa hệ thống trở lại trạng thái `HEALTHY`.

### 💥 Kịch bản 2: Tải CPU hoặc RAM tăng đột biến

```bash
# Giả lập quá tải CPU trong 30 giây:
./scripts/simulate_incident.sh --cpu

# Hoặc giả lập tràn RAM:
./scripts/simulate_incident.sh --ram
```
- **Phản hồi của AI**: Agent phát hiện `HIGH_CPU_USAGE` (> 90%), tự động gọi công cụ MCP để liệt kê Top 5 tiến trình chiếm tài nguyên nhiều nhất và đưa ra khuyến nghị xử lý.

---

## 🔒 Cơ Chế An Toàn (DevOps Security Whitelist)

Để đảm bảo AI Agent không thực thi các lệnh nguy hiểm phá hoại hệ thống (ví dụ: `rm -rf /` hoặc xóa nhầm volume dữ liệu), dự án áp dụng mô hình **Strict Whitelist**:
- Các công cụ MCP chỉ cho phép các hành động nằm trong danh sách `config.allowed_remediation_actions` (`restart_service`, `reload_service`, `clean_tmp_files`, `restart_docker_container`).
- Mọi hành động ngoài whitelist sẽ bị từ chối ngay lập tức (`status: rejected`) và ghi nhận vào audit log.

---

## 📈 Lộ Trình Mở Rộng (Future Roadmap)

- [ ] Tích hợp Webhook thông báo sự cố qua Telegram Bot / Discord / Slack.
- [ ] Bổ sung Dashboard trực quan hóa trạng thái bằng Prometheus & Grafana.
- [ ] Hỗ trợ MCP Client trực tiếp từ các IDE như Cursor / VS Code / Antigravity qua stdio transport.
- [ ] Nâng cấp Fine-tuning mô hình ngôn ngữ chuyên sâu cho lệnh chẩn đoán Linux Kernel eBPF.
