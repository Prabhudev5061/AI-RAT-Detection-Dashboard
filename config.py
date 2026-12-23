"""
Configuration and threat signature definitions for System & Network Monitoring Dashboard (AI RAT Detection)
"""
from pathlib import Path

# Base Paths
BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
ASSETS_DIR = BASE_DIR / "assets"
REPORTS_DIR = BASE_DIR / "reports"

# Ensure runtime directories exist
DATA_DIR.mkdir(exist_ok=True)
REPORTS_DIR.mkdir(exist_ok=True)

DB_PATH = DATA_DIR / "monitor.db"
DB_MAX_METRIC_ROWS = 500

# App Info
APP_NAME = "AI RAT Detection"
APP_SUBTITLE = "Next-Gen Cyber Security & System Monitoring"
APP_VERSION = "v1.0.0 | AI Powered"

# Refresh Interval options in seconds
REFRESH_INTERVALS = {
    "1s (Ultra Real-Time)": 1,
    "2s (Fast)": 2,
    "5s (Recommended)": 5,
    "10s (Eco)": 10,
}
DEFAULT_REFRESH_SECONDS = 5

# Common and Known Remote Access Trojan (RAT) / C2 / Suspicious Ports
SUSPICIOUS_PORTS = {
    4444: {"threat": "Metasploit / Meterpreter / Backdoor", "risk": "High"},
    5555: {"threat": "ADB Remote / Android RAT", "risk": "High"},
    1337: {"threat": "DarkComet / Elite Backdoor", "risk": "High"},
    1604: {"threat": "DarkComet RAT", "risk": "High"},
    200:  {"threat": "Gh0st RAT / Trojan", "risk": "High"},
    7777: {"threat": "Poison Ivy RAT", "risk": "High"},
    6667: {"threat": "IRC Botnet C2 Channel", "risk": "High"},
    31337: {"threat": "Back Orifice Trojan", "risk": "High"},
    1150: {"threat": "SpyNet RAT Default Port", "risk": "High"},
    3389: {"threat": "RDP (Remote Desktop Protocol)", "risk": "Medium"},
    5900: {"threat": "VNC Remote Framebuffer Access", "risk": "Medium"},
    8080: {"threat": "HTTP Alt / Web Shell / Proxy", "risk": "Medium"},
    8888: {"threat": "Custom Proxy / Reverse Shell", "risk": "Medium"},
    9999: {"threat": "Urgent Backdoor / Test Port", "risk": "Medium"},
}

# Suspicious Execution Paths commonly used by droppers and RATs
SUSPICIOUS_PATH_KEYWORDS = [
    r"\appdata\local\temp",
    r"\windows\temp",
    r"\users\public",
    r"\appdata\roaming\microsoft\windows\start menu\programs\startup",
    "/data/local/tmp",
    "/tmp/",
    "/dev/shm/",
]

# Legitimate system processes to avoid false positives
BENIGN_SYSTEM_PROCESSES = {
    "system", "system idle process", "registry", "smss.exe", "csrss.exe", 
    "wininit.exe", "services.exe", "lsass.exe", "svchost.exe", "fontdrvhost.exe",
    "winlogon.exe", "explorer.exe", "taskhostw.exe", "dwm.exe", "searchindexer.exe",
    "runtimebroker.exe", "shellexperiencehost.exe", "applicationframehost.exe",
    "python.exe", "streamlit.exe", "conhost.exe"
}

# Risk Thresholds
RISK_LEVEL_NORMAL = 20
RISK_LEVEL_ELEVATED = 40
RISK_LEVEL_HIGH = 70
