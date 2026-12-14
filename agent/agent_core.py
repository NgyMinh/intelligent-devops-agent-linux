# ==============================================================================
# DỰ ÁN: Intelligent DevOps Services using Linux Tools and Agentic AI
# PHÂN CÔNG: THÀNH VIÊN 2 - AI Agent & MCP Server Specialist
# MÔ TẢ: Logic cốt lõi của AI Agent - Phân tích sự cố, lập kế hoạch và tự động khắc phục
# ==============================================================================

import os
import sys
import time
import json
import logging
from typing import Dict, Any, List, Optional
from datetime import datetime

# Import cấu hình và công cụ MCP
try:
    from agent.config import config
    from agent.mcp_server import LinuxDevOpsToolkit
except ImportError:
    from config import config
    from mcp_server import LinuxDevOpsToolkit

# Thiết lập logging
logging.basicConfig(
    level=getattr(logging, config.log_level.upper(), logging.INFO),
    format="%(asctime)s [%(levelname)s] [AI-Agent] %(message)s"
)
logger = logging.getLogger("agent_core")


class LLMReasoningEngine:
    """
    Module kết nối với các mô hình ngôn ngữ lớn (LLM) để suy luận sự cố DevOps.
    Hỗ trợ: Google Gemini, OpenAI, hoặc Fallback Expert Rule Engine khi không có Internet/API Key.
    """

    def __init__(self):
        self.provider = config.llm_provider.lower()
        self.api_key = config.gemini_api_key or config.openai_api_key
        self._preferred_gemini_model: Optional[str] = None
        logger.info(f"Khởi tạo LLM Reasoning Engine với Provider: '{self.provider}'")

    def analyze_incident(self, anomaly_context: Dict[str, Any]) -> Dict[str, Any]:
        """
        Gửi ngữ cảnh sự cố cho LLM phân tích Root Cause và đề xuất phương án xử lý.
        """
        system_prompt = (
            "Bạn là một SRE (Site Reliability Engineer) và Chuyên gia DevOps Linux cao cấp.\n"
            "Nhiệm vụ của bạn: Dựa trên số liệu metrics và log hệ thống được cung cấp, hãy:\n"
            "1. Xác định nguyên nhân gốc rễ (Root Cause Analysis).\n"
            "2. Đánh giá mức độ nghiêm trọng (SEV-1 đến SEV-3).\n"
            "3. Đề xuất hành động khắc phục cụ thể từ danh sách các công cụ MCP an toàn.\n"
            "4. Đưa ra lệnh Linux khuyến nghị để kiểm tra lại hệ thống.\n"
            "Trả về kết quả dưới định dạng JSON có cấu trúc."
        )

        # 1. Thử gọi Google Gemini nếu có cấu hình (hỗ trợ cả SDK lẫn REST API chuẩn không cần pip)
        gemini_key = config.gemini_api_key.strip()
        if self.provider == "gemini" and gemini_key and gemini_key != "your_gemini_api_key_here":
            try:
                gemini_prompt = (
                    f"{system_prompt}\n"
                    "Hãy trả về DUY NHẤT một đối tượng JSON hợp lệ (không bọc markdown ```json) với cấu trúc:\n"
                    '{"severity": "SEV-1 (Critical)", "root_cause_summary": "tóm tắt tiếng Việt ngắn gọn", '
                    '"recommended_actions": [{"action": "restart_service", "target": "nginx", '
                    '"command": "systemctl restart nginx", "remediation": "restart_service", "reason": "lý do tiếng Việt"}]}\n'
                    "Chỉ dùng các giá trị remediation trong danh sách: restart_service, reload_service, clean_tmp_files, restart_docker_container.\n\n"
                    f"Dữ liệu sự cố:\n{json.dumps(anomaly_context, indent=2, ensure_ascii=False)}"
                )
                raw_text = ""
                try:
                    import google.generativeai as genai
                    genai.configure(api_key=gemini_key)
                    model = genai.GenerativeModel(model_name=config.model_name)
                    response = model.generate_content(gemini_prompt)
                    raw_text = response.text or ""
                except ImportError:
                    import urllib.request
                    base_candidates = [
                        self._preferred_gemini_model,
                        "gemini-3.6-flash",
                        "gemini-3.5-flash-lite",
                        config.model_name,
                    ]
                    candidate_models = list(dict.fromkeys([m for m in base_candidates if m]))
                    payload = json.dumps({
                        "contents": [{"parts": [{"text": gemini_prompt}]}],
                        "generationConfig": {"temperature": 0.2, "responseMimeType": "application/json"},
                    }).encode("utf-8")

                    resp_json = None
                    last_err = None
                    for candidate in candidate_models:
                        url = (
                            f"https://generativelanguage.googleapis.com/v1beta/models/"
                            f"{candidate}:generateContent"
                        )
                        req = urllib.request.Request(
                            url,
                            data=payload,
                            headers={
                                "Content-Type": "application/json",
                                "x-goog-api-key": gemini_key,
                            },
                            method="POST",
                        )
                        try:
                            try:
                                with urllib.request.urlopen(req, timeout=15) as resp:
                                    resp_json = json.loads(resp.read().decode("utf-8"))
                            except Exception as url_err:
                                import shutil, subprocess
                                curl_bin = shutil.which("curl.exe") or shutil.which("curl")
                                if not curl_bin:
                                    raise url_err
                                proc = subprocess.run(
                                    [
                                        curl_bin, "-sS", "-X", "POST", url,
                                        "-H", "Content-Type: application/json",
                                        "-H", f"x-goog-api-key: {gemini_key}",
                                        "--data-binary", "@-",
                                    ],
                                    input=payload.decode("utf-8"),
                                    capture_output=True,
                                    text=True,
                                    encoding="utf-8",
                                    errors="replace",
                                    timeout=15,
                                )
                                if proc.returncode != 0 or not proc.stdout.strip():
                                    raise RuntimeError(proc.stderr or str(url_err))
                                resp_json = json.loads(proc.stdout)

                            if "error" in resp_json:
                                raise RuntimeError(resp_json["error"].get("message", str(resp_json["error"])))
                            self._preferred_gemini_model = candidate
                            break
                        except Exception as model_err:
                            last_err = model_err
                            resp_json = None
                            continue

                    if resp_json is None:
                        raise last_err or RuntimeError("Không thể kết nối tới các model Gemini.")

                    raw_text = (
                        resp_json.get("candidates", [{}])[0]
                        .get("content", {})
                        .get("parts", [{}])[0]
                        .get("text", "")
                    )

                cleaned_text = raw_text.strip()
                if cleaned_text.startswith("```"):
                    cleaned_text = cleaned_text.strip("`")
                    if cleaned_text.startswith("json"):
                        cleaned_text = cleaned_text[4:].strip()
                parsed = json.loads(cleaned_text)
                if isinstance(parsed, dict) and "recommended_actions" in parsed:
                    parsed["engine"] = "google-gemini"
                    parsed["timestamp"] = datetime.now().isoformat()
                    return parsed
                return {
                    "engine": "google-gemini",
                    "analysis": raw_text,
                    "timestamp": datetime.now().isoformat(),
                }
            except Exception as e:
                logger.warning(f"Lỗi khi gọi Gemini API ({e}), chuyển sang Fallback Rule Engine.")

        # 2. Thử gọi OpenAI nếu có cấu hình
        if self.provider == "openai" and config.openai_api_key:
            try:
                from openai import OpenAI
                client = OpenAI(api_key=config.openai_api_key)
                prompt = f"{system_prompt}\n\nDữ liệu sự cố:\n{json.dumps(anomaly_context, indent=2)}"
                response = client.chat.completions.create(
                    model="gpt-4o-mini",
                    messages=[{"role": "user", "content": prompt}],
                    temperature=0.2
                )
                return {
                    "engine": "openai",
                    "analysis": response.choices[0].message.content,
                    "timestamp": datetime.now().isoformat()
                }
            except Exception as e:
                logger.warning(f"Lỗi khi gọi OpenAI API ({e}), chuyển sang Fallback Rule Engine.")

        # 3. Fallback: Local DevOps Expert Engine (Hoạt động offline 100%, cực kỳ tin cậy cho bài tập lớn)
        return self._local_expert_reasoning(anomaly_context)

    def _local_expert_reasoning(self, anomaly_context: Dict[str, Any]) -> Dict[str, Any]:
        """Bộ quy tắc suy luận DevOps chuẩn mực khi không có API Key ngoài."""
        issues = anomaly_context.get("anomalies") or anomaly_context.get("detected_issues", [])
        recommendations = []
        severity = "SEV-3 (Low)"

        for issue in issues:
            issue_type = issue.get("type")
            target = issue.get("target")

            if issue_type == "HIGH_MEMORY_USAGE":
                severity = "SEV-1 (Critical)"
                recommendations.append({
                    "action": "inspect_top_processes",
                    "target": "system",
                    "command": "ps aux --sort=-%mem | head -n 10",
                    "remediation": "restart_service",
                    "reason": "Bộ nhớ RAM vượt ngưỡng an toàn. Cần xác định tiến trình memory leak và khởi động lại dịch vụ tương ứng."
                })
            elif issue_type == "HIGH_CPU_USAGE":
                severity = "SEV-2 (High)"
                recommendations.append({
                    "action": "check_cpu_consumers",
                    "target": "system",
                    "command": "top -b -n 1 | head -n 20",
                    "remediation": "reload_service",
                    "reason": "CPU bị chiếm dụng bất thường. Kiểm tra các luồng xử lý bị treo hoặc vòng lặp vô hạn."
                })
            elif issue_type == "SERVICE_DOWN":
                severity = "SEV-1 (Critical)"
                recommendations.append({
                    "action": "restart_service",
                    "target": target,
                    "command": f"systemctl restart {target}",
                    "remediation": "restart_service",
                    "reason": f"Dịch vụ trọng yếu '{target}' không hoạt động. Cần khôi phục ngay lập tức để duy trì SLA."
                })
            elif issue_type == "HIGH_DISK_USAGE":
                severity = "SEV-2 (High)"
                recommendations.append({
                    "action": "clean_tmp_files",
                    "target": "/tmp",
                    "command": "find /tmp -type f -atime +3 -delete && journalctl --vacuum-time=2d",
                    "remediation": "clean_tmp_files",
                    "reason": "Phân vùng ổ đĩa sắp đầy. Cần dọn dẹp log cũ và file tạm."
                })

        return {
            "engine": "local-devops-expert-fallback",
            "severity": severity,
            "root_cause_summary": f"Hệ thống phát hiện {len(issues)} bất thường nghiêm trọng.",
            "issues_analyzed": issues,
            "recommended_actions": recommendations,
            "timestamp": datetime.now().isoformat()
        }


class IntelligentDevOpsAgent:
    """
    AI Agent đóng vai trò là SRE tự hành:
    - Thu thập dữ liệu từ MCP Toolkit.
    - Phát hiện bất thường dựa trên cấu hình ngưỡng.
    - Kích hoạt LLM Reasoning Engine để phân tích.
    - Đề xuất và thực thi kế hoạch tự phục hồi (Self-Healing).
    """

    def __init__(self):
        self.toolkit = LinuxDevOpsToolkit()
        self.reasoning_engine = LLMReasoningEngine()
        self.running = False
        logger.info("Intelligent DevOps Agent đã được khởi tạo thành công.")

    def monitor_and_detect_anomalies(self) -> List[Dict[str, Any]]:
        """Kiểm tra toàn bộ hệ thống và trả về danh sách các vấn đề bất thường."""
        issues = []
        metrics = self.toolkit.get_system_metrics()

        if metrics.get("status") == "success":
            # 1. Kiểm tra RAM
            mem_pct = metrics["memory"]["percent_used"]
            if mem_pct >= config.thresholds.memory_percent_critical:
                issues.append({
                    "type": "HIGH_MEMORY_USAGE",
                    "level": "CRITICAL",
                    "value": f"{mem_pct}%",
                    "threshold": f"{config.thresholds.memory_percent_critical}%"
                })

            # 2. Kiểm tra CPU
            cpu_pct = metrics["cpu"]["percent_used"]
            if cpu_pct >= config.thresholds.cpu_percent_critical:
                issues.append({
                    "type": "HIGH_CPU_USAGE",
                    "level": "CRITICAL",
                    "value": f"{cpu_pct}%",
                    "threshold": f"{config.thresholds.cpu_percent_critical}%"
                })

            # 3. Kiểm tra Ổ đĩa
            disk_pct = metrics["disk"]["percent_used"]
            if disk_pct >= config.thresholds.disk_percent_critical:
                issues.append({
                    "type": "HIGH_DISK_USAGE",
                    "level": "CRITICAL",
                    "value": f"{disk_pct}%",
                    "threshold": f"{config.thresholds.disk_percent_critical}%"
                })

        # 4. Kiểm tra các dịch vụ trọng yếu
        for svc in config.critical_services:
            svc_status = self.toolkit.check_service_status(svc)
            if not svc_status.get("is_active"):
                issues.append({
                    "type": "SERVICE_DOWN",
                    "level": "CRITICAL",
                    "target": svc,
                    "details": svc_status.get("status_text")
                })

        return issues

    def run_diagnosis_cycle(self) -> Dict[str, Any]:
        """Thực hiện một chu trình chẩn đoán hoàn chỉnh (Observe -> Orient -> Decide -> Act)"""
        logger.info("Bắt đầu chu trình chẩn đoán hệ thống...")
        
        # 1. Thu thập dữ liệu qua MCP Tools
        metrics = self.toolkit.get_system_metrics()
        anomalies = self.monitor_and_detect_anomalies()
        
        report = {
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "system_health": "HEALTHY" if not anomalies else "UNHEALTHY",
            "metrics_summary": {
                "cpu": f"{metrics.get('cpu', {}).get('percent_used', 0)}%",
                "ram": f"{metrics.get('memory', {}).get('percent_used', 0)}%",
                "disk": f"{metrics.get('disk', {}).get('percent_used', 0)}%"
            },
            "detected_issues_count": len(anomalies),
            "detected_issues": anomalies,
            "ai_analysis": None,
            "remediation_status": "NONE"
        }

        # Nếu không có sự cố, hệ thống ổn định
        if not anomalies:
            logger.info("Hệ thống hoạt động bình thường, không phát hiện sự cố.")
            return report

        logger.warning(f"Phát hiện {len(anomalies)} sự cố! Kích hoạt AI Reasoning...")

        # 2. Thu thập thêm log bổ sung cho các service gặp sự cố
        additional_logs = {}
        for issue in anomalies:
            if issue.get("type") == "SERVICE_DOWN" and "target" in issue:
                target = issue["target"]
                logs = self.toolkit.read_system_logs(target, lines=20)
                additional_logs[target] = logs

        context_for_ai = {
            "anomalies": anomalies,
            "metrics": metrics,
            "top_processes": self.toolkit.list_top_processes(count=5),
            "service_logs": additional_logs
        }

        # 3. Phân tích nguyên nhân bằng LLM
        ai_result = self.reasoning_engine.analyze_incident(context_for_ai)
        report["ai_analysis"] = ai_result

        # 4. Tự động khắc phục (Self-Healing) nếu được bật trong cấu hình
        if config.auto_remediation_enabled:
            logger.info("Chế độ tự động khắc phục (Auto-Remediation) ĐANG BẬT. Thực hiện xử lý...")
            remediation_results = []
            
            # Lấy các đề xuất khắc phục
            actions = ai_result.get("recommended_actions", [])
            for act in actions:
                action_name = act.get("remediation")
                target = act.get("target")
                if action_name and target:
                    res = self.toolkit.execute_remediation(action_name, target)
                    remediation_results.append(res)
            
            report["remediation_status"] = "EXECUTED"
            report["remediation_results"] = remediation_results
        else:
            logger.info("Chế độ tự động khắc phục đang TẮT. Đề xuất phương án cho kỹ sư phê duyệt.")
            report["remediation_status"] = "AWAITING_APPROVAL"

        return report

    def start_autonomous_loop(self):
        """Khởi động vòng lặp giám sát liên tục theo chu kỳ"""
        self.running = True
        logger.info(f"Khởi động vòng lặp giám sát tự động (Chu kỳ: {config.check_interval_seconds}s)...")
        print("\n" + "=" * 65)
        print("  AI AGENT ĐANG GIÁM SÁT HẠ TẦNG LINUX (Nhấn Ctrl+C để dừng)")
        print("=" * 65 + "\n")
        
        try:
            while self.running:
                report = self.run_diagnosis_cycle()
                print(f"[{report['timestamp']}] Trạng thái: {report['system_health']} | "
                      f"CPU: {report['metrics_summary']['cpu']} | "
                      f"RAM: {report['metrics_summary']['ram']} | "
                      f"Sự cố: {report['detected_issues_count']}")

                if report["detected_issues_count"] > 0:
                    print("\n>>> CHI TIẾT PHÂN TÍCH TỪ AI AGENT:")
                    print(json.dumps(report["ai_analysis"], indent=2, ensure_ascii=False))
                    print("-" * 65)

                time.sleep(config.check_interval_seconds)
        except KeyboardInterrupt:
            logger.info("Dừng vòng lặp giám sát theo yêu cầu người dùng.")
            self.running = False


if __name__ == "__main__":
    agent = IntelligentDevOpsAgent()
    
    # Kiểm tra tham số dòng lệnh
    if "--once" in sys.argv:
        # Chạy 1 lần duy nhất để kiểm tra hoặc phục vụ CI test
        report = agent.run_diagnosis_cycle()
        print("\n=== KẾT QUẢ CHẨN ĐOÁN HỆ THỐNG ===")
        print(json.dumps(report, indent=2, ensure_ascii=False))
    else:
        # Chạy vòng lặp giám sát liên tục
        agent.start_autonomous_loop()
