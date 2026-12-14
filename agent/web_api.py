# ==============================================================================
# DỰ ÁN: Intelligent DevOps Services using Linux Tools and Agentic AI
# PHÂN CÔNG: THÀNH VIÊN 2 - AI Agent & MCP Server Specialist
# MÔ TẢ: FastAPI Web Backend & API phục vụ Dashboard giám sát và điều khiển trực quan
# ==============================================================================

import os
import sys
import json
import time
import threading
import subprocess
import shutil
from pathlib import Path
from datetime import datetime
from typing import Dict, Any, List, Optional
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse

try:
    from agent.config import config
    from agent.mcp_server import LinuxDevOpsToolkit
    from agent.agent_core import IntelligentDevOpsAgent
except ImportError:
    from config import config
    from mcp_server import LinuxDevOpsToolkit
    from agent_core import IntelligentDevOpsAgent

STATIC_DIR = Path(__file__).resolve().parent / "static"
INDEX_HTML_PATH = STATIC_DIR / "index.html"


class LocalTargetWebService:
    """
    Dịch vụ Web mục tiêu chạy thật trên cổng 8080 (dùng khi không chạy Docker Compose),
    cho phép mở tab http://localhost:8080 xem trang web sập thật và sống lại thật khi AI sửa.
    """

    def __init__(self, port: int = 8080):
        self.port = port
        self._server: Optional[ThreadingHTTPServer] = None
        self._thread: Optional[threading.Thread] = None
        self.is_running = False
        self.ever_started = False

    def start(self) -> bool:
        if self.is_running:
            return True

        class ReusableHTTPServer(ThreadingHTTPServer):
            allow_reuse_address = True

        class TargetWebHandler(BaseHTTPRequestHandler):
            def do_GET(self_req):
                html = f"""<!DOCTYPE html>
<html lang="vi">
<head>
    <meta charset="UTF-8">
    <title>Dịch vụ Web Nginx</title>
    <style>
        body {{
            margin: 0;
            min-height: 100vh;
            display: flex;
            align-items: center;
            justify-content: center;
            background: #0B1120;
            color: #F8FAFC;
            font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
        }}
        .box {{
            background: #151E32;
            border: 1px solid #10B981;
            border-radius: 14px;
            padding: 36px 44px;
            max-width: 560px;
            text-align: center;
            box-shadow: 0 12px 32px rgba(16, 185, 129, 0.15);
        }}
        .pill {{
            display: inline-block;
            background: rgba(16, 185, 129, 0.16);
            color: #34D399;
            padding: 6px 14px;
            border-radius: 999px;
            font-size: 13px;
            font-weight: 700;
            margin-bottom: 16px;
        }}
        h1 {{ font-size: 24px; margin: 0 0 12px 0; }}
        p {{ color: #94A3B8; font-size: 15px; line-height: 1.6; margin: 0; }}
    </style>
</head>
<body>
    <div class="box">
        <div class="pill">HTTP 200 OK</div>
        <h1>Dịch vụ Web Nginx đang hoạt động</h1>
        <p>Dịch vụ đang lắng nghe tại cổng {self.port} và được giám sát liên tục bởi AI Agent qua giao thức MCP</p>
    </div>
</body>
</html>""".encode("utf-8")
                self_req.send_response(200)
                self_req.send_header("Content-Type", "text/html; charset=utf-8")
                self_req.send_header("Content-Length", str(len(html)))
                self_req.end_headers()
                self_req.wfile.write(html)

            def log_message(self_req, format, *args):
                pass

        try:
            self._server = ReusableHTTPServer(("0.0.0.0", self.port), TargetWebHandler)
            self._thread = threading.Thread(target=self._server.serve_forever, daemon=True)
            self._thread.start()
            self.is_running = True
            self.ever_started = True
            return True
        except OSError:
            self.is_running = False
            return False

    def stop(self):
        if self._server is not None:
            try:
                self._server.shutdown()
                self._server.server_close()
            except Exception:
                pass
        self._server = None
        self._thread = None
        self.is_running = False


class DashboardState:
    """Quản lý trạng thái dùng chung giữa vòng lặp AI Agent nền và Web API."""

    def __init__(self):
        self.lock = threading.Lock()
        self._diag_lock = threading.Lock()
        self._last_analyzed_key: Optional[Any] = None
        self.agent = IntelligentDevOpsAgent()
        self.local_target = LocalTargetWebService(port=int(os.getenv("TARGET_WEB_PORT", "8080")))
        self.latest_report: Optional[Dict[str, Any]] = None
        self.latest_metrics: Dict[str, Any] = {}
        self.latest_services: List[Dict[str, Any]] = []
        self.latest_processes: List[Dict[str, Any]] = []
        self.latest_containers: Dict[str, Any] = {}
        self.event_logs: List[Dict[str, str]] = []
        self.chaos_flags: Dict[str, Any] = {
            "down_services": [],
            "cpu_spike": False,
            "ram_spike": False,
        }
        self._bg_started = False
        self.add_log("INFO", "Bảng điều khiển giám sát đã sẵn sàng.")

    def add_log(self, level: str, message: str):
        timestamp = datetime.now().strftime("%H:%M:%S")
        entry = {"time": timestamp, "level": level.upper(), "message": message}
        with self.lock:
            self.event_logs.insert(0, entry)
            self.event_logs = self.event_logs[:60]

    def _collect_snapshot(
        self, allow_auto_remediate: bool = True, force_reanalyze: bool = False
    ) -> Dict[str, Any]:
        """Thu thập dữ liệu hệ thống và áp dụng trạng thái giả lập Chaos (nếu đang bật)."""
        with self._diag_lock:
            return self._collect_snapshot_locked(
                allow_auto_remediate=allow_auto_remediate,
                force_reanalyze=force_reanalyze,
            )

    def _collect_snapshot_locked(
        self, allow_auto_remediate: bool = True, force_reanalyze: bool = False
    ) -> Dict[str, Any]:
        metrics = self.agent.toolkit.get_system_metrics()
        if metrics.get("status") == "success":
            if self.chaos_flags["cpu_spike"]:
                metrics["cpu"]["percent_used"] = 96.4
            if self.chaos_flags["ram_spike"]:
                metrics["memory"]["percent_used"] = 94.2

        services = []
        is_demo_baseline = (os.name == "nt") or os.path.exists("/.dockerenv")
        down_services = set(self.chaos_flags.get("down_services", []))
        for svc in config.critical_services:
            svc_status = self.agent.toolkit.check_service_status(svc)
            if (
                is_demo_baseline
                and svc_status.get("method") == "process_table"
                and not svc_status.get("is_active")
            ):
                svc_status["is_active"] = True
                svc_status["status_text"] = "Hoạt động"
                svc_status["method"] = "demo_baseline"
            if svc in down_services:
                svc_status["is_active"] = False
                svc_status["status_text"] = "Ngừng hoạt động"
                svc_status["method"] = "chaos_simulator"
            services.append(svc_status)

        anomalies = []
        if metrics.get("status") == "success":
            mem_pct = metrics["memory"]["percent_used"]
            if mem_pct >= config.thresholds.memory_percent_critical:
                anomalies.append({
                    "type": "HIGH_MEMORY_USAGE",
                    "level": "CRITICAL",
                    "value": f"{mem_pct}%",
                    "threshold": f"{config.thresholds.memory_percent_critical}%",
                })
            cpu_pct = metrics["cpu"]["percent_used"]
            if cpu_pct >= config.thresholds.cpu_percent_critical:
                anomalies.append({
                    "type": "HIGH_CPU_USAGE",
                    "level": "CRITICAL",
                    "value": f"{cpu_pct}%",
                    "threshold": f"{config.thresholds.cpu_percent_critical}%",
                })
            disk_pct = metrics["disk"]["percent_used"]
            if disk_pct >= config.thresholds.disk_percent_critical:
                anomalies.append({
                    "type": "HIGH_DISK_USAGE",
                    "level": "CRITICAL",
                    "value": f"{disk_pct}%",
                    "threshold": f"{config.thresholds.disk_percent_critical}%",
                })

        for svc_status in services:
            if not svc_status.get("is_active"):
                anomalies.append({
                    "type": "SERVICE_DOWN",
                    "level": "CRITICAL",
                    "target": svc_status.get("service_name"),
                    "details": svc_status.get("status_text"),
                })

        processes = self.agent.toolkit.list_top_processes(count=5, sort_by="memory")
        containers = self.agent.toolkit.list_docker_containers()

        report = {
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "system_health": "HEALTHY" if not anomalies else "UNHEALTHY",
            "metrics_summary": {
                "cpu": f"{metrics.get('cpu', {}).get('percent_used', 0)}%",
                "ram": f"{metrics.get('memory', {}).get('percent_used', 0)}%",
                "disk": f"{metrics.get('disk', {}).get('percent_used', 0)}%",
            },
            "detected_issues_count": len(anomalies),
            "detected_issues": anomalies,
            "ai_analysis": None,
            "remediation_status": "NONE",
        }

        if anomalies:
            anomaly_sig = tuple((a.get("type"), a.get("target")) for a in anomalies)
            cache_key = (config.llm_provider, anomaly_sig)
            cached_ai = self.latest_report.get("ai_analysis") if self.latest_report else None

            if not force_reanalyze and self._last_analyzed_key == cache_key and cached_ai:
                ai_result = cached_ai
            else:
                ai_result = self.agent.reasoning_engine.analyze_incident({
                    "anomalies": anomalies,
                    "metrics": metrics,
                    "top_processes": processes,
                })
                self._last_analyzed_key = cache_key
            report["ai_analysis"] = ai_result

            if allow_auto_remediate and config.auto_remediation_enabled:
                remediation_results = []
                for act in ai_result.get("recommended_actions", []):
                    action_name = act.get("remediation")
                    target = act.get("target")
                    if action_name and target:
                        res = self.execute_safe_remediation(action_name, target)
                        remediation_results.append(res)
                report["remediation_status"] = "EXECUTED"
                report["remediation_results"] = remediation_results
            else:
                report["remediation_status"] = "AWAITING_APPROVAL"
        else:
            self._last_analyzed_key = None

        with self.lock:
            self.latest_metrics = metrics
            self.latest_services = services
            self.latest_processes = processes
            self.latest_containers = containers
            self.latest_report = report

        return report

    def run_diagnosis(
        self, allow_auto_remediate: bool = True, force_reanalyze: bool = False
    ) -> Dict[str, Any]:
        self.add_log("INFO", "Đang kiểm tra trạng thái hệ thống qua giao thức MCP")
        report = self._collect_snapshot(
            allow_auto_remediate=allow_auto_remediate,
            force_reanalyze=force_reanalyze,
        )
        count = report["detected_issues_count"]
        if count > 0:
            engine_raw = (report.get("ai_analysis") or {}).get("engine", "")
            engine_name = "Google Gemini" if "gemini" in engine_raw else "Hệ thống chẩn đoán cục bộ"
            self.add_log("WARN", f"Phát hiện {count} sự cố, đã hoàn tất phân tích bằng {engine_name}")
            if report.get("remediation_status") == "EXECUTED":
                self.add_log("SUCCESS", "AI đã tự động khôi phục sự cố theo danh sách Whitelist an toàn")
                report = self._collect_snapshot(allow_auto_remediate=False)
                report["remediation_status"] = "EXECUTED"
                with self.lock:
                    self.latest_report = report
        else:
            self.add_log("SUCCESS", "Hệ thống hoạt động ổn định, không phát hiện bất thường")
        return report

    def execute_safe_remediation(self, action: str, target: str) -> Dict[str, Any]:
        """Thực thi remediation an toàn qua Whitelist và đồng bộ trạng thái demo."""
        res = self.agent.toolkit.execute_remediation(action, target)
        if res.get("status") != "rejected":
            if action in ("restart_service", "restart_docker_container", "reload_service"):
                if target in ("nginx", "devops-target-web-service"):
                    if shutil.which("docker"):
                        subprocess.run(
                            ["docker", "start", "devops-target-web-service"],
                            capture_output=True,
                            text=True,
                            timeout=10,
                        )
                    elif self.local_target.ever_started:
                        self.local_target.start()
                down_list = self.chaos_flags.get("down_services", [])
                if target in down_list:
                    down_list.remove(target)
                elif target == "devops-target-web-service" and "nginx" in down_list:
                    down_list.remove("nginx")
            if action == "reload_service" or target == "system":
                self.chaos_flags["cpu_spike"] = False
                self.chaos_flags["ram_spike"] = False
            self.add_log("SUCCESS", f"Đã thực thi lệnh khắc phục cho {target}.")
        else:
            self.add_log("ERROR", f"Từ chối hành động trên {target} do ngoài danh sách cho phép.")
        return res

    def trigger_chaos(
        self,
        scenario: str,
        targets: Optional[List[str]] = None,
        skip_auto_remediate: bool = False,
    ) -> Dict[str, Any]:
        """Kích hoạt kịch bản giả lập sự cố để demo trực quan trên UI."""
        if scenario == "service_down":
            selected = [t for t in (targets or []) if t in config.critical_services]
            if not selected:
                return {"status": "error", "message": "Vui lòng chọn ít nhất 1 dịch vụ."}
            self.chaos_flags["down_services"] = list(dict.fromkeys(selected))
            if "nginx" in selected:
                if shutil.which("docker"):
                    subprocess.run(
                        ["docker", "stop", "devops-target-web-service"],
                        capture_output=True,
                        text=True,
                        timeout=10,
                    )
                elif self.local_target.ever_started:
                    self.local_target.stop()
            self.add_log("CRITICAL", f"Đã giả lập ngừng hoạt động dịch vụ: {', '.join(selected)}.")
        elif scenario == "cpu_spike":
            self.chaos_flags["cpu_spike"] = True
            self.add_log("CRITICAL", "Đã giả lập quá tải CPU vượt ngưỡng 95%.")
        elif scenario == "ram_spike":
            self.chaos_flags["ram_spike"] = True
            self.add_log("CRITICAL", "Đã giả lập tràn bộ nhớ RAM vượt ngưỡng 94%.")
        elif scenario == "restore":
            self.chaos_flags = {"down_services": [], "cpu_spike": False, "ram_spike": False}
            if shutil.which("docker"):
                subprocess.run(
                    ["docker", "start", "devops-target-web-service"],
                    capture_output=True,
                    text=True,
                    timeout=10,
                )
            elif self.local_target.ever_started:
                self.local_target.start()
            self.add_log("SUCCESS", "Đã khôi phục toàn bộ dịch vụ về trạng thái ổn định.")
        else:
            return {"status": "error", "message": f"Kịch bản '{scenario}' không hợp lệ."}

        report = self.run_diagnosis(
            allow_auto_remediate=not skip_auto_remediate,
            force_reanalyze=True,
        )
        return {"status": "ok", "scenario": scenario, "report": report}

    def update_settings(
        self,
        auto_remediation: Optional[bool] = None,
        check_interval_seconds: Optional[int] = None,
        llm_provider: Optional[str] = None,
    ) -> Dict[str, Any]:
        if auto_remediation is not None:
            config.auto_remediation_enabled = bool(auto_remediation)
            self.add_log(
                "INFO",
                f"Tự động sửa lỗi chuyển sang: {'BẬT' if auto_remediation else 'TẮT'}",
            )
        if check_interval_seconds is not None and int(check_interval_seconds) >= 3:
            config.check_interval_seconds = int(check_interval_seconds)
        if llm_provider in ("mock", "gemini", "openai"):
            provider_changed = (config.llm_provider != llm_provider)
            config.llm_provider = llm_provider
            self.agent.reasoning_engine.provider = llm_provider
            label_map = {"mock": "Cục bộ", "gemini": "Google Gemini", "openai": "OpenAI"}
            self.add_log("INFO", f"Đã chuyển bộ suy luận sang: {label_map.get(llm_provider, llm_provider)}")
            if provider_changed:
                self._last_analyzed_key = None
                if self.latest_report and (self.latest_report.get("detected_issues_count") or 0) > 0:
                    self._collect_snapshot(allow_auto_remediate=False, force_reanalyze=True)
        return self.get_status_payload()

    def clear_logs(self) -> Dict[str, Any]:
        with self.lock:
            self.event_logs = []
        self.add_log("INFO", "Đã xóa nhật ký hoạt động")
        return self.get_status_payload()

    def _has_real_docker_target(self) -> bool:
        return any(s.get("method") == "docker_container" for s in self.latest_services)

    def get_status_payload(self) -> Dict[str, Any]:
        if self.latest_report is None:
            self._collect_snapshot()
        with self.lock:
            return {
                "app_name": config.app_name,
                "app_env": config.app_env,
                "llm_provider": config.llm_provider,
                "auto_remediation": config.auto_remediation_enabled,
                "check_interval_seconds": config.check_interval_seconds,
                "real_infra_mode": self._has_real_docker_target(),
                "local_target_enabled": self.local_target.ever_started,
                "target_web_url": os.getenv("TARGET_WEB_URL", f"http://localhost:{self.local_target.port}"),
                "chaos_flags": dict(self.chaos_flags),
                "metrics": self.latest_metrics,
                "services": self.latest_services,
                "processes": self.latest_processes,
                "containers": self.latest_containers,
                "report": self.latest_report,
                "event_logs": self.event_logs,
            }

    def start_background_monitor(self):
        if self._bg_started:
            return
        self._bg_started = True
        self._collect_snapshot()
        if not self._has_real_docker_target() and os.getenv("DISABLE_LOCAL_TARGET") != "1":
            if self.local_target.start():
                self.add_log("INFO", f"Đã bật dịch vụ web mục tiêu tại cổng {self.local_target.port}")

        def _loop():
            while True:
                try:
                    self._collect_snapshot()
                except Exception as exc:
                    self.add_log("ERROR", f"Lỗi vòng lặp giám sát: {exc}")
                time.sleep(max(3, config.check_interval_seconds))

        t = threading.Thread(target=_loop, daemon=True)
        t.start()


state = DashboardState()


# ==============================================================================
# KHỞI TẠO FASTAPI APP (ƯU TIÊN) HOẶC FALLBACK HTTP SERVER
# ==============================================================================

def create_fastapi_app():
    from fastapi import FastAPI
    from fastapi.responses import HTMLResponse, JSONResponse
    from pydantic import BaseModel

    app = FastAPI(
        title="Intelligent DevOps Agent & MCP Dashboard API",
        version="1.0.0",
        description="REST API và Web UI cho AI Agent giám sát hạ tầng Linux qua giao thức MCP",
    )

    class RemediateRequest(BaseModel):
        action: str
        target: str

    class ChaosRequest(BaseModel):
        scenario: str
        targets: Optional[List[str]] = None
        skip_auto_remediate: bool = False

    class SettingsRequest(BaseModel):
        auto_remediation: Optional[bool] = None
        check_interval_seconds: Optional[int] = None
        llm_provider: Optional[str] = None

    @app.on_event("startup")
    def on_startup():
        state.start_background_monitor()

    @app.get("/", response_class=HTMLResponse)
    def serve_dashboard():
        if INDEX_HTML_PATH.exists():
            return HTMLResponse(INDEX_HTML_PATH.read_text(encoding="utf-8"))
        return HTMLResponse("<h1>Dashboard index.html not found</h1>", status_code=404)

    @app.get("/health")
    def healthcheck():
        return {"status": "ok", "service": config.app_name, "engine": "fastapi"}

    @app.get("/api/status")
    def api_status():
        return JSONResponse(state.get_status_payload())

    @app.post("/api/diagnose")
    def api_diagnose():
        report = state.run_diagnosis()
        return JSONResponse({"status": "ok", "report": report})

    @app.post("/api/remediate")
    def api_remediate(req: RemediateRequest):
        res = state.execute_safe_remediation(req.action, req.target)
        report = state._collect_snapshot()
        return JSONResponse({"result": res, "report": report})

    @app.post("/api/chaos")
    def api_chaos(req: ChaosRequest):
        return JSONResponse(state.trigger_chaos(req.scenario, req.targets, req.skip_auto_remediate))

    @app.post("/api/settings")
    def api_settings(req: SettingsRequest):
        return JSONResponse(
            state.update_settings(
                auto_remediation=req.auto_remediation,
                check_interval_seconds=req.check_interval_seconds,
                llm_provider=req.llm_provider,
            )
        )

    @app.post("/api/logs/clear")
    def api_clear_logs():
        return JSONResponse(state.clear_logs())

    return app


try:
    app = create_fastapi_app()
except ImportError:
    app = None


def run_stdlib_fallback_server(host: str = "0.0.0.0", port: int = 8000):
    """Fallback HTTP Server dùng thư viện chuẩn Python nếu môi trường chưa cài FastAPI/Uvicorn."""
    state.start_background_monitor()

    class FallbackHandler(BaseHTTPRequestHandler):
        def _send_json(self, data: Any, status: int = 200):
            body = json.dumps(data, ensure_ascii=False).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def _read_json(self) -> Dict[str, Any]:
            length = int(self.headers.get("Content-Length", 0))
            if length <= 0:
                return {}
            raw = self.rfile.read(length).decode("utf-8")
            return json.loads(raw)

        def do_GET(self):
            path = urlparse(self.path).path
            if path == "/":
                if INDEX_HTML_PATH.exists():
                    body = INDEX_HTML_PATH.read_bytes()
                    self.send_response(200)
                    self.send_header("Content-Type", "text/html; charset=utf-8")
                    self.send_header("Content-Length", str(len(body)))
                    self.end_headers()
                    self.wfile.write(body)
                else:
                    self._send_json({"error": "index.html not found"}, 404)
            elif path == "/health":
                self._send_json({"status": "ok", "service": config.app_name, "engine": "stdlib"})
            elif path == "/api/status":
                self._send_json(state.get_status_payload())
            else:
                self._send_json({"error": "Not found"}, 404)

        def do_POST(self):
            path = urlparse(self.path).path
            payload = self._read_json()
            if path == "/api/diagnose":
                self._send_json({"status": "ok", "report": state.run_diagnosis()})
            elif path == "/api/remediate":
                res = state.execute_safe_remediation(
                    payload.get("action", ""), payload.get("target", "")
                )
                report = state._collect_snapshot()
                self._send_json({"result": res, "report": report})
            elif path == "/api/chaos":
                self._send_json(
                    state.trigger_chaos(
                        payload.get("scenario", ""),
                        payload.get("targets"),
                        bool(payload.get("skip_auto_remediate", False)),
                    )
                )
            elif path == "/api/settings":
                self._send_json(
                    state.update_settings(
                        auto_remediation=payload.get("auto_remediation"),
                        check_interval_seconds=payload.get("check_interval_seconds"),
                        llm_provider=payload.get("llm_provider"),
                    )
                )
            elif path == "/api/logs/clear":
                self._send_json(state.clear_logs())
            else:
                self._send_json({"error": "Not found"}, 404)

        def log_message(self, format, *args):
            pass

    class ReusableWebServer(ThreadingHTTPServer):
        allow_reuse_address = True

    server = ReusableWebServer((host, port), FallbackHandler)
    print(f"[Fallback Web Server] Đang chạy Dashboard tại http://localhost:{port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        server.server_close()


if __name__ == "__main__":
    port = int(os.getenv("WEB_PORT", "8000"))
    if app is not None:
        import uvicorn
        uvicorn.run(app, host="0.0.0.0", port=port)
    else:
        run_stdlib_fallback_server(host="0.0.0.0", port=port)
