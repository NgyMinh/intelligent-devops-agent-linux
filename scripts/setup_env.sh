#!/usr/bin/env bash
# ==============================================================================
# DỰ ÁN: Intelligent DevOps Services using Linux Tools and Agentic AI
# PHÂN CÔNG: PHỤ TRÁCH CHUNG (Thành viên 1 & Thành viên 2)
# MÔ TẢ: Shell script tự động cài đặt toàn bộ môi trường và công cụ trên Ubuntu Linux
# ==============================================================================

set -e

GREEN='\033[0;32m'
BLUE='\033[0;34m'
YELLOW='\033[1;33m'
NC='\033[0m'

echo -e "${BLUE}======================================================================${NC}"
echo -e "${BLUE}   THIẾT LẬP TỰ ĐỘNG MÔI TRƯỜNG INTELLIGENT DEVOPS AGENT (UBUNTU)    ${NC}"
echo -e "${BLUE}======================================================================${NC}"

echo -e "\n${GREEN}[1/5] Cập nhật danh sách gói hệ thống apt...${NC}"
sudo apt-get update -y

echo -e "\n${GREEN}[2/5] Cài đặt các công cụ Linux DevOps thiết yếu...${NC}"
sudo apt-get install -y --no-install-recommends \
    curl wget git htop jq net-tools iproute2 procps ca-certificates gnupg lsb-release \
    python3 python3-pip python3-venv python3-dev build-essential

echo -e "\n${GREEN}[3/5] Kiểm tra và cài đặt Docker & Docker Compose...${NC}"
if ! command -v docker &> /dev/null; then
    sudo install -m 0755 -d /etc/apt/keyrings
    curl -fsSL https://download.docker.com/linux/ubuntu/gpg | sudo gpg --dearmor -o /etc/apt/keyrings/docker.gpg --yes
    sudo chmod a+r /etc/apt/keyrings/docker.gpg
    echo \
      "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.gpg] https://download.docker.com/linux/ubuntu \
      $(lsb_release -cs) stable" | sudo tee /etc/apt/sources.list.d/docker.list > /dev/null
    sudo apt-get update -y
    sudo apt-get install -y docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin
    sudo usermod -aG docker "$USER" || true
fi

echo -e "\n${GREEN}[4/5] Khởi tạo Python Virtual Environment và cài đặt thư viện...${NC}"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"
cd "$PROJECT_ROOT"

if [ ! -d ".venv" ]; then
    python3 -m venv .venv
fi
. .venv/bin/activate
pip install --upgrade pip
[ -f "agent/requirements.txt" ] && pip install -r agent/requirements.txt

echo -e "\n${GREEN}[5/5] Khởi tạo cấu hình .env...${NC}"
if [ ! -f ".env" ] && [ -f ".env.example" ]; then
    cp .env.example .env
fi

echo -e "\n${GREEN}HOÀN TẤT THIẾT LẬP MÔI TRƯỜNG!${NC}"
