#!/usr/bin/env bash
# ==============================================================================
# DỰ ÁN: Intelligent DevOps Services using Linux Tools and Agentic AI
# PHÂN CÔNG: PHỤ TRÁCH CHUNG (Hỗ trợ kiểm thử nghiệm thu bài tập lớn)
# MÔ TẢ: Kịch bản giả lập sự cố hệ thống Linux để kiểm thử năng lực phát hiện & tự phục hồi của AI Agent
# ==============================================================================

RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

show_usage() {
    echo -e "${BLUE}=== CÔNG CỤ GIẢ LẬP SỰ CỐ DEVOPS LINUX ===${NC}"
    echo "Cách sử dụng: $0 [LỰA CHỌN]"
    echo ""
    echo "Các tùy chọn giả lập:"
    echo "  --service-down  Dừng container hoặc service mục tiêu (nginx) để kiểm tra phát hiện lỗi"
    echo "  --cpu           Tạo tải CPU cao tạm thời trong 30 giây để kích hoạt cảnh báo CPU > 90%"
    echo "  --ram           Tạo tiến trình giả lập chiếm dụng bộ nhớ RAM"
    echo "  --log-error     Ghi hàng loạt log lỗi 500 vào file log để AI Agent phân tích"
    echo "  --restore       Khôi phục hệ thống về trạng thái bình thường"
    echo "  --help          Hiển thị bảng trợ giúp này"
}

case "$1" in
    --service-down)
        echo -e "${RED}[!] Đang giả lập sự cố: Dừng container target-service...${NC}"
        docker stop devops-target-web-service 2>/dev/null || systemctl stop nginx 2>/dev/null || echo "Không tìm thấy service mục tiêu để dừng."
        echo -e "${YELLOW}>> Hãy quan sát AI Agent: Agent sẽ phát hiện SERVICE_DOWN và kích hoạt LLM Reasoning!${NC}"
        ;;

    --cpu)
        echo -e "${RED}[!] Đang tạo tải CPU cao trong 30 giây...${NC}"
        if command -v stress-ng &> /dev/null; then
            stress-ng --cpu 2 --timeout 30s &
        else
            # Sử dụng vòng lặp tính toán để ép CPU tăng tải
            python3 -c "
import time, multiprocessing
def f():
    t_end = time.time() + 30
    while time.time() < t_end:
        _ = 999999 * 999999
for _ in range(multiprocessing.cpu_count()):
    multiprocessing.Process(target=f).start()
" &
        fi
        echo -e "${YELLOW}>> Đang chạy stress CPU trong nền (30s). Hãy xem AI Agent cảnh báo HIGH_CPU_USAGE!${NC}"
        ;;

    --ram)
        echo -e "${RED}[!] Đang giả lập tiến trình chiếm dụng bộ nhớ RAM...${NC}"
        python3 -c "
import time
print('[RAM Stress] Đang cấp phát 500MB bộ nhớ tạm...')
data = bytearray(500 * 1024 * 1024)
print('[RAM Stress] Giữ RAM trong 30 giây...')
time.sleep(30)
" &
        echo -e "${YELLOW}>> Đang chiếm RAM trong 30s. Hãy quan sát AI Agent phản hồi!${NC}"
        ;;

    --log-error)
        echo -e "${RED}[!] Đang giả lập sinh log lỗi hệ thống...${NC}"
        LOG_FILE="/tmp/simulated_service.log"
        echo "[$(date '+%Y-%m-%d %H:%M:%S')] [ERROR] Database connection timeout: pool exhausted" >> "$LOG_FILE"
        echo "[$(date '+%Y-%m-%d %H:%M:%S')] [CRITICAL] HTTP 500 Internal Server Error on /api/v1/checkout" >> "$LOG_FILE"
        echo "[$(date '+%Y-%m-%d %H:%M:%S')] [FATAL] Out of memory killer invoked for child process" >> "$LOG_FILE"
        echo -e "${GREEN}[+] Đã ghi các dòng log lỗi vào: ${LOG_FILE}${NC}"
        ;;

    --restore)
        echo -e "${GREEN}[+] Khôi phục toàn bộ hệ thống về trạng thái ổn định...${NC}"
        docker start devops-target-web-service 2>/dev/null || systemctl start nginx 2>/dev/null || true
        pkill -f "stress" 2>/dev/null || true
        echo -e "${GREEN}[+] Đã khôi phục hoàn tất.${NC}"
        ;;

    *)
        show_usage
        ;;
esac
