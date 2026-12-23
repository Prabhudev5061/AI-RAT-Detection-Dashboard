# Project Report & Presentation Guide
## Project Title: System & Network Monitoring Dashboard (AI RAT Detection)

---

## 1. Executive Summary & Objective
The primary objective of this project is to develop a Windows-based, real-time cyber security and telemetry monitoring system. Modern operating systems are increasingly targeted by stealthy malware such as Remote Access Trojans (RATs), reverse shells, and fileless droppers that exploit open network sockets and blend into legitimate operating system processes. 

This project solves this challenge by integrating high-frequency hardware metrics (`CPU`, `RAM`, `Disk`, `I/O`), socket inspections, behavior heuristic analysis, persistent SQLite audit logging, and forensic PDF report generation into a cyber-themed command center.

---

## 2. System Architecture & Technologies Used

```
┌────────────────────────────────────────────────────────┐
│                   Streamlit Web UI                     │
│  (Cyberpunk Glassmorphic Dashboard, Charts & Gauges)   │
└───────────────▲────────────────────────▲───────────────┘
                │                        │
┌───────────────┴───────────────┐ ┌──────┴───────────────┐
│       Core Telemetry          │ │   Behavior Engine    │
│  - psutil system monitor      │ │  - RAT Port Blacklist│
│  - Active TCP/UDP Sockets     │ │  - Path Provenance   │
│  - Parent-Child Process Tree  │ │  - Risk Score (0-100)│
│  - Windows Startup Registry   │ │  - Anomaly Detection │
└───────────────┬───────────────┘ └──────┬───────────────┘
                │                        │
┌───────────────▼────────────────────────▼───────────────┐
│               Data Persistence & Reporting             │
│  - SQLite Database (monitor.db)                        │
│  - ReportLab PDF Generation                            │
│  - CSV Snapshots Exporter                              │
└────────────────────────────────────────────────────────┘
```

### Technologies:
- **Python**: Primary programming language.
- **Streamlit**: Web presentation layer and real-time reactive UI.
- **psutil**: Cross-platform system and process telemetry gathering.
- **SQLite**: Zero-configuration, serverless database for metric history and event logging.
- **Plotly Express / Graph Objects**: High-performance interactive data visualizations.
- **ReportLab**: PDF engine for forensic audit generation.

---

## 3. Core Modules & Implementation Details

### Module 1: System Monitor (`core/system_monitor.py`)
- Real-time CPU utilization (total % and per logical core).
- RAM usage (allocated GB vs total capacity).
- Primary disk storage metrics.
- Active process cataloging (PID, Name, CPU %, Memory %, user account, exe path).
- Parent-child process relationships (`explorer.exe` -> child, `services.exe` -> child) to spot unauthorized child processes.
- Startup items detection via Windows Registry (`HKCU` & `HKLM` `\Software\Microsoft\Windows\CurrentVersion\Run`) and Startup directories.
- Logged-in user and boot time detection.

### Module 2: Network Monitor (`core/network_monitor.py`)
- Live socket scanning (`psutil.net_connections`).
- IP & port extraction (Source IP:Port, Destination IP:Port).
- Status tracking (`LISTEN`, `ESTABLISHED`, `CLOSE_WAIT`).
- Bandwidth I/O speed measurement (Upload & Download KB/s rates).
- Port security scanner matching connections against a database of known RAT ports (e.g., 4444, 5555, 1337, 1604, 200, 3389, 5900).

### Module 3: Behavior & AI Detection Engine (`core/behavior_engine.py`)
- **Risk Score Algorithm**: Dynamically scores the system from 0% (healthy) to 100% (compromised) by evaluating:
  1. Active listeners or outbound connections on flagged C2 ports (+25).
  2. Executables executing from temporary directories like `%TEMP%` or `%APPDATA%` (+35).
  3. Abnormally sustained CPU utilization indicative of cryptominers (+25).
  4. Outbound socket flooding (+15).
- **Threat Level Stratification**: `Normal` (<25%), `Elevated Risk` (25–60%), `Critical Threat` (>60%).
- **Security Checklist**: Proactive checks for unauthorized webcam, microphone, screen recording, and remote desktop access.

### Module 4: Database & Event Logging (`core/database.py`)
- SQLite storage schema: `metric_history`, `security_events`, `threat_history`.
- Automatic incident audit logging whenever anomalies are triggered.

### Module 5: Forensic Reporting (`core/report_generator.py`)
- Automatic PDF document generation compiling executive summary, resource stats, detected threats, and event logs.
- One-click CSV exports of process states and active sockets.

---

## 4. Presentation Slide Deck Outline (For Viva / Defense)

- **Slide 1: Title Slide**
  - Title: AI RAT Detection — System & Network Monitoring Dashboard
  - Presenter Name & Date
- **Slide 2: Motivation & Problem Statement**
  - The stealth nature of modern Remote Access Trojans (RATs).
  - Limitations of conventional OS task managers.
- **Slide 3: Proposed Architecture**
  - Architecture diagram showing Telemetry -> Engine -> SQLite -> Dashboard.
- **Slide 4: Key Features & Threat Detection Capabilities**
  - Hardware telemetry, Socket scanning, Parent-child tree, Startup persistence audit.
- **Slide 5: Behavioral Heuristics & Risk Scoring**
  - How the 0–100% risk score is calculated in real time.
- **Slide 6: Live Demonstration & Attack Simulation**
  - Showcase the Dashboard in normal state (8% risk score).
  - Trigger the built-in Metasploit port 4444 simulator to watch real-time alert generation and risk elevation.
- **Slide 7: Forensic Reports & Logging**
  - Demonstration of SQLite audit trail and downloadable PDF report.
- **Slide 8: Conclusion & Future Scope**
  - Machine learning anomaly classifiers, cloud SIEM integration (e.g. Splunk), automated process quarantine.
