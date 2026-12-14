# ==============================================================================
# DỰ ÁN: Intelligent DevOps Services using Linux Tools and Agentic AI
# PHÂN CÔNG: THÀNH VIÊN 2 - AI Agent & MCP Server Specialist
# MÔ TẢ: Kiểm thử tự động (Unit Tests) cho bộ công cụ Linux DevOps trong MCP Server
# ==============================================================================

import unittest
import sys
from pathlib import Path

# Thêm thư mục gốc vào sys.path để import các module của dự án
PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from agent.mcp_server import LinuxDevOpsToolkit
from agent.agent_core import LLMReasoningEngine, IntelligentDevOpsAgent
from agent.web_api import DashboardState


class TestLinuxDevOpsToolkit(unittest.TestCase):
    """Bộ kiểm thử đơn vị cho các chức năng của Linux DevOps Toolkit"""

    def test_get_system_metrics(self):
        """Kiểm tra chức năng thu thập thông số CPU, RAM, Disk của hệ thống"""
        metrics = LinuxDevOpsToolkit.get_system_metrics()
        self.assertEqual(metrics["status"], "success")
        self.assertIn("cpu", metrics)
        self.assertIn("percent_used", metrics["cpu"])
        self.assertIn("memory", metrics)
        self.assertIn("percent_used", metrics["memory"])
        self.assertIn("disk", metrics)
        self.assertGreater(metrics["disk"]["total_gb"], 0)

    def test_check_service_status_non_existent(self):
        """Kiểm tra tra cứu trạng thái của một service không tồn tại"""
        res = LinuxDevOpsToolkit.check_service_status("non_existent_dummy_service_12345")
        self.assertIn("service_name", res)
        self.assertFalse(res["is_active"])

    def test_list_top_processes(self):
        """Kiểm tra lấy danh sách các tiến trình ngốn tài nguyên nhất"""
        procs = LinuxDevOpsToolkit.list_top_processes(count=3, sort_by="memory")
        self.assertIsInstance(procs, list)
        self.assertLessEqual(len(procs), 3)
        if procs:
            self.assertIn("pid", procs[0])

    def test_remediation_whitelist_protection(self):
        """Kiểm tra cơ chế an toàn: Từ chối hành động nguy hiểm không nằm trong whitelist"""
        res = LinuxDevOpsToolkit.execute_remediation("dangerous_rm_rf", "/var/log")
        self.assertEqual(res["status"], "rejected")

    def test_llm_reasoning_fallback(self):
        """Kiểm tra khả năng tự suy luận khi offline / không có API key"""
        engine = LLMReasoningEngine()
        fake_anomaly = {
            "anomalies": [
                {"type": "SERVICE_DOWN", "target": "nginx"}
            ]
        }
        result = engine.analyze_incident(fake_anomaly)
        self.assertTrue("recommended_actions" in result or "analysis" in result)

    def test_dashboard_state_chaos_and_restore(self):
        """Kiểm tra luồng giả lập sự cố và khôi phục trên Web Dashboard"""
        ds = DashboardState()
        chaos_res = ds.trigger_chaos("cpu_spike")
        self.assertEqual(chaos_res["status"], "ok")
        self.assertGreaterEqual(chaos_res["report"]["detected_issues_count"], 1)

        restore_res = ds.trigger_chaos("restore")
        self.assertEqual(restore_res["status"], "ok")
        self.assertFalse(ds.chaos_flags["cpu_spike"])


if __name__ == "__main__":
    unittest.main()
