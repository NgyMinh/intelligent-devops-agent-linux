# ==============================================================================
# DỰ ÁN: Intelligent DevOps Services using Linux Tools and Agentic AI
# PHÂN CÔNG: THÀNH VIÊN 2 - AI Agent & MCP Server Specialist
# MÔ TẢ: Module quản lý cấu hình tập trung cho toàn bộ Agentic AI & MCP Server
# ==============================================================================

import os
from pathlib import Path
from dataclasses import dataclass, field

# Thử nạp pydantic và dotenv nếu có
try:
    from pydantic import BaseModel, Field
    HAS_PYDANTIC = True
except ImportError:
    HAS_PYDANTIC = False

BASE_DIR = Path(__file__).resolve().parent.parent
ENV_FILE = BASE_DIR / ".env"

try:
    from dotenv import load_dotenv
    load_dotenv(ENV_FILE)
except ImportError:
    # Fallback nạp file .env bằng thư viện chuẩn Python nếu chưa cài python-dotenv
    if ENV_FILE.exists():
        for raw_line in ENV_FILE.read_text(encoding="utf-8", errors="ignore").splitlines():
            line = raw_line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))

if HAS_PYDANTIC:
    class SystemThresholds(BaseModel):
        """Ngưỡng cảnh báo tài nguyên hệ thống Linux"""
        cpu_percent_warn: float = Field(default=80.0, description="Ngưỡng cảnh báo CPU (%)")
        cpu_percent_critical: float = Field(default=90.0, description="Ngưỡng nguy cấp CPU (%)")
        memory_percent_warn: float = Field(default=80.0, description="Ngưỡng cảnh báo RAM (%)")
        memory_percent_critical: float = Field(default=90.0, description="Ngưỡng nguy cấp RAM (%)")
        disk_percent_warn: float = Field(default=85.0, description="Ngưỡng cảnh báo Ổ đĩa (%)")
        disk_percent_critical: float = Field(default=95.0, description="Ngưỡng nguy cấp Ổ đĩa (%)")

    class AgentConfig(BaseModel):
        """Cấu hình vận hành của AI Agent"""
        app_name: str = "DevOps-Intelligent-Agent"
        app_env: str = os.getenv("APP_ENV", "development")
        log_level: str = os.getenv("LOG_LEVEL", "INFO")
        
        # LLM Settings
        llm_provider: str = os.getenv("LLM_PROVIDER", "mock")
        gemini_api_key: str = os.getenv("GEMINI_API_KEY", "")
        openai_api_key: str = os.getenv("OPENAI_API_KEY", "")
        model_name: str = os.getenv("MODEL_NAME", "gemini-3.8-flash")
        
        # Monitoring Loop Settings
        check_interval_seconds: int = int(os.getenv("CHECK_INTERVAL_SECONDS", "30"))
        auto_remediation_enabled: bool = os.getenv("AUTO_REMEDIATION", "false").lower() == "true"
        
        # Ngưỡng hệ thống
        thresholds: SystemThresholds = SystemThresholds()
        
        critical_services: list[str] = ["nginx", "docker", "ssh", "systemd-journald"]
        allowed_remediation_actions: list[str] = [
            "restart_service",
            "reload_service",
            "clean_tmp_files",
            "restart_docker_container",
            "drop_pagecache"
        ]

else:
    @dataclass
    class SystemThresholds:
        cpu_percent_warn: float = 80.0
        cpu_percent_critical: float = 90.0
        memory_percent_warn: float = 80.0
        memory_percent_critical: float = 90.0
        disk_percent_warn: float = 85.0
        disk_percent_critical: float = 95.0

    @dataclass
    class AgentConfig:
        app_name: str = "DevOps-Intelligent-Agent"
        app_env: str = os.getenv("APP_ENV", "development")
        log_level: str = os.getenv("LOG_LEVEL", "INFO")
        llm_provider: str = os.getenv("LLM_PROVIDER", "mock")
        gemini_api_key: str = os.getenv("GEMINI_API_KEY", "")
        openai_api_key: str = os.getenv("OPENAI_API_KEY", "")
        model_name: str = os.getenv("MODEL_NAME", "gemini-3.8-flash")
        check_interval_seconds: int = int(os.getenv("CHECK_INTERVAL_SECONDS", "30"))
        auto_remediation_enabled: bool = os.getenv("AUTO_REMEDIATION", "false").lower() == "true"
        thresholds: SystemThresholds = field(default_factory=SystemThresholds)
        critical_services: list[str] = field(default_factory=lambda: ["nginx", "docker", "ssh", "systemd-journald"])
        allowed_remediation_actions: list[str] = field(default_factory=lambda: [
            "restart_service",
            "reload_service",
            "clean_tmp_files",
            "restart_docker_container",
            "drop_pagecache"
        ])


# Khởi tạo singleton cấu hình
config = AgentConfig()
