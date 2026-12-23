# AI RAT Detection — System & Network Monitoring Dashboard

An enterprise-grade, real-time **System & Network Monitoring Dashboard with AI RAT Detection** built for Windows environments. Engineered with Python, Streamlit, psutil, Plotly, SQLite, and ReportLab.

---

## 📸 Overview & Design Matching

The dashboard provides a futuristic cyber operations center aesthetic matching both reference designs:
- **Neon Cyberpunk Theme** (Reference Photo 2): Neon cyan, purple, gold, and green accents with glassmorphic panels.
- **Crimson Red / Blood Cyber Theme** (Reference Photo 1): Deep crimson and black with glowing red threat borders.
- *Switchable dynamically inside the Settings tab.*

---

## 🚀 Key Features

### 1. System Monitoring
- **Real-Time CPU Usage**: Total utilization %, per-core workload distribution bars, and historical time-series.
- **RAM Memory Telemetry**: Usage %, active GB used vs total available GB, and memory history graph.
- **Primary Disk (Storage)**: Space occupied %, GB breakdown, and disk health metrics.
- **Process Enumeration**: Total running tasks, active process table with CPU%, Memory%, User, and file path.
- **Parent-Child Process Tree**: Maps process lineage (`explorer.exe` -> child, `services.exe` -> child) to uncover unauthorized spawned sub-processes.
- **Windows Startup Inspection**: Reads `HKCU\Software\Microsoft\Windows\CurrentVersion\Run` and `HKLM` keys plus the Windows Startup folder to detect persistent malware droppers.
- **Logged-in User Information**: User identity, terminal session, and system boot time.

### 2. Network Monitoring
- **Active Sockets**: Real-time listing of active TCP and UDP connections with Local Address, Remote Address, and Connection Status (`LISTEN`, `ESTABLISHED`, etc.).
- **Protocol Breakdown**: Live donut chart contrasting TCP vs UDP distribution.
- **Bandwidth Stream**: Instantaneous upload and download speeds (KB/s) with total megabytes transferred.
- **Suspicious Port Detection**: Continuous heuristics matching sockets against known Remote Access Trojan (RAT) and C2 channels:
  - `Port 4444`: Metasploit / Meterpreter Reverse Shell
  - `Port 5555`: Android / ADB Remote Access Trojan
  - `Port 1337 / 1604`: DarkComet RAT
  - `Port 200`: Gh0st RAT
  - `Port 3389 / 5900`: RDP & VNC Remote Desktop anomalies
  - `Port 6667`: IRC Botnet Command & Control

### 3. Behavior Monitoring & AI Risk Engine
- **Phone-Style Privacy Indicators**: Real-time detection of active hardware access:
  - 🟢 **Green Glowing Light**: Indicates active **Camera / Webcam** usage with the exact process name (e.g. `chrome.exe`, `Zoom.exe`).
  - 🟠 **Orange Glowing Light**: Indicates active **Microphone** audio capture with process name (e.g. `Discord.exe`).
  - 🔴 **Red Alert Light**: Indicates active **Remote Desktop / Screen Access** (RDP, VNC, AnyDesk, TeamViewer).
- **Physical Desktop Floating Dot**: Standalone `desktop_privacy_overlay.py` that places a phone-style floating green/orange privacy indicator at the top-right of your actual Windows monitor screen.
- **Risk Score Engine**: Computes overall threat score (0% to 100%) by correlating process paths (`%TEMP%`, `%APPDATA%`), CPU spikes, port signatures, unauthorized camera/mic hooks, and connection fan-out.
- **AI Prediction Shield**: Instant status indicator (`System is Safe` vs `Threat Detected`).
- **Security Status Checklist**: Real-time status for Camera, Microphone, Screen Recording, and Remote Access.
- **Event Audit Timeline**: Logged events categorized by severity (`Info`, `Warning`, `Medium`, `High`, `Critical`).
- **Interactive Threat Simulator**: Built-in test triggers under *Security Tools* to safely test Camera (Green Dot), Microphone (Orange Dot), Remote Desktop, and Metasploit Reverse Shell alert handling.

### 4. Logs & Forensic Reporting
- **SQLite Persistence**: Automatic storage of metric snapshots, audit logs, and threat alerts in `data/monitor.db`.
- **Forensic PDF Export**: One-click download of a publication-ready PDF security audit report generated with ReportLab.
- **CSV Telemetry Exports**: Export running processes and active sockets for external SIEM or spreadsheet analysis.

---

## 🛠️ Project Structure

```
system_network_monitor/
│
├── app.py                          # Main Streamlit Cyber Dashboard & navigation
├── config.py                       # Threat signatures, RAT ports, and risk weights
├── run.bat                         # One-click Windows startup script
├── desktop_privacy_overlay.py      # Standalone floating desktop phone-style dot
├── run_desktop_overlay.bat         # Launcher for desktop floating privacy dot
├── requirements.txt                # Project dependencies
├── verify_backend.py               # Complete test verification suite
├── README.md                       # Complete documentation and presentation guide
│
├── core/
│   ├── privacy_monitor.py          # Real-time Camera, Mic & Remote Desktop auditor
│   ├── system_monitor.py           # CPU, RAM, Disk, Process list, Parent-Child & Startup
│   ├── network_monitor.py          # Active TCP/UDP sockets, Bandwidth I/O & Port scanner
│   ├── behavior_engine.py          # AI heuristic RAT detection & Risk scoring (0-100%)
│   ├── database.py                 # SQLite schema, metric logging & audit events
│   └── report_generator.py         # ReportLab PDF report generation & CSV exporter
│
├── assets/
│   └── style.css                   # Cyberpunk glassmorphic CSS stylesheet
│
└── data/
    └── monitor.db                  # Persistent SQLite database file
```

---

## 💻 Installation & How to Run

### 1. Requirements
Ensure Python 3.10+ (tested and verified on Python 3.14 on Windows) is installed.

### 2. Install Dependencies
```bash
python -m pip install -r requirements.txt
```

### 3. Quick Run (Local)

- **Linux / macOS:** `./run-dashboard.sh` (creates `.venv`, installs dependencies once, opens `http://localhost:8501`)
- **Windows:** `pip install -r requirements.txt`, then double-click `run.bat` (or `run_desktop_overlay.bat` for the floating privacy dot)

Or launch directly from your terminal:
```bash
python -m streamlit run app.py
```
Open your browser at: `http://localhost:8501`

### 4. Cloud Deployment (Vercel)

Because Streamlit requires persistent WebSockets (not supported on Vercel serverless functions), this repo also includes a Vercel-ready web dashboard (`public/` + zero-dependency Node.js serverless API in `api/` + `vercel.json`) implementing the same heuristic risk engine, privacy sensor simulations, live charts, and PDF/CSV audit exports.

Deploy via Vercel CLI (`npx vercel --prod`) or by importing this GitHub repository in the Vercel dashboard (Framework Preset: **Other**, Output Directory: **public**).

---

## 📊 Presentation & Project Report Notes

### Problem Statement
Traditional task managers (like Windows Task Manager) show resource usage but do not proactively identify Remote Access Trojans (RATs), unauthorized reverse shells, or anomalous port bindings.

### Proposed Solution
An integrated cyber security telemetry dashboard that combines real-time hardware monitoring with heuristic behavioral intrusion detection, persistence auditing, and automated reporting.

### Core Modules:
1. **Telemetry Collector**: Low-overhead `psutil` sampling running on 1–5 second intervals.
2. **Intrusion Detection Engine**: Correlates socket port mappings with a curated blacklist of known Trojan backdoors.
3. **Audit & Reporting Subsystem**: Generates standardized compliance reports in PDF/CSV format for incident response teams.
