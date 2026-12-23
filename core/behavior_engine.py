"""
AI / Heuristic Threat Analysis and Behavior Monitoring Engine.
Analyzes process activity, path provenance, network socket patterns,
CPU spikes, and detects Remote Access Trojan (RAT) behaviors.
Calculates Risk Score (0-100%) and generates real-time security alerts.
"""
from typing import Dict, List, Any, Tuple, Optional
import config
from core import database
from core import privacy_monitor

# Persistent in-memory state for alerted signatures to avoid duplicate log flooding
_alerted_keys = set()

def analyze_process_risk(proc: Dict[str, Any]) -> Tuple[int, List[str], str]:
    """
    Calculate risk score (0-100) and risk level for an individual process
    based on path location, CPU consumption, and execution characteristics.
    """
    score = 0
    reasons = []
    name_lower = proc.get("name", "").lower()
    exe_lower = proc.get("exe", "").lower()
    cpu = proc.get("cpu_percent", 0.0)

    # 1. Check if known benign core system process
    if name_lower in config.BENIGN_SYSTEM_PROCESSES:
        return 0, ["Legitimate Windows System Process"], "Low"

    # 2. Check if running from suspicious or temporary directory
    for suspicious_kw in config.SUSPICIOUS_PATH_KEYWORDS:
        if suspicious_kw in exe_lower:
            score += 35
            reasons.append(f"Executes from suspicious directory ({suspicious_kw})")
            break

    # 3. CPU anomaly detection (Cryptominers / Ransomware / Heavy RAT activity)
    if cpu > 80.0:
        score += 25
        reasons.append(f"Abnormally high CPU utilization ({cpu:.1f}%)")
    elif cpu > 45.0:
        score += 10
        reasons.append(f"Elevated CPU consumption ({cpu:.1f}%)")

    # 4. Unknown or suspicious process names mimicking system files
    if name_lower.endswith(".scr") or name_lower.endswith(".vbs") or name_lower.endswith(".bat"):
        score += 30
        reasons.append(f"Executes via script/screensaver wrapper: {name_lower}")

    # Clamp score
    score = min(100, score)
    
    if score >= config.RISK_LEVEL_HIGH:
        level = "High"
    elif score >= config.RISK_LEVEL_ELEVATED:
        level = "Medium"
    else:
        level = "Low"

    return score, reasons, level

def evaluate_system_behavior(system_metrics: Dict[str, Any], 
                             processes: List[Dict[str, Any]], 
                             connections: List[Dict[str, Any]],
                             suspicious_ports: List[Dict[str, Any]],
                             privacy_override: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """
    Synthesize all telemetry to calculate Overall System Health,
    Risk Score (0-100%), Threat Level, Active Alerts, and Security Status
    including active Camera, Microphone, and Remote Desktop monitoring.
    """
    global _alerted_keys
    
    risk_score = 5 # baseline healthy score
    active_alerts = []
    suspicious_processes = []

    # 0. Privacy & Surveillance Monitoring (Camera, Mic, Remote Access)
    if privacy_override:
        priv = privacy_override
    else:
        priv = privacy_monitor.get_complete_privacy_snapshot(connections, processes)

    if priv.get("camera_active"):
        c_apps = ", ".join(priv.get("camera_apps", [])) or "Active Process"
        risk_score += 20
        alert_msg = f"Webcam / Camera actively capturing: {c_apps}"
        active_alerts.append({
            "severity": "High",
            "message": alert_msg,
            "type": "Camera Active"
        })
        alert_key = f"camera_{c_apps}"
        if alert_key not in _alerted_keys:
            _alerted_keys.add(alert_key)
            database.log_security_event(
                event_type="Camera Accessed",
                description=alert_msg,
                severity="High",
                process_name=c_apps,
                pid=None,
                details="Hardware sensor stream initiated"
            )

    if priv.get("mic_active"):
        m_apps = ", ".join(priv.get("mic_apps", [])) or "Active Process"
        risk_score += 15
        alert_msg = f"Microphone audio recording in progress: {m_apps}"
        active_alerts.append({
            "severity": "Medium",
            "message": alert_msg,
            "type": "Microphone Active"
        })
        alert_key = f"mic_{m_apps}"
        if alert_key not in _alerted_keys:
            _alerted_keys.add(alert_key)
            database.log_security_event(
                event_type="Microphone Accessed",
                description=alert_msg,
                severity="Medium",
                process_name=m_apps,
                pid=None,
                details="Audio capture stream active"
            )

    if priv.get("remote_active"):
        r_reasons = ", ".join(priv.get("remote_reasons", [])) or "Remote Control Protocol"
        risk_score += 35
        alert_msg = f"Remote Desktop / Screen Access Session Active: {r_reasons}"
        active_alerts.append({
            "severity": "Critical",
            "message": alert_msg,
            "type": "Remote Desktop Intrusion"
        })
        alert_key = f"remote_{r_reasons[:30]}"
        if alert_key not in _alerted_keys:
            _alerted_keys.add(alert_key)
            database.log_security_event(
                event_type="Remote Desktop Active",
                description=alert_msg,
                severity="Critical",
                process_name="RemoteAccess",
                pid=None,
                details=r_reasons
            )
            database.log_threat(
                threat_name="Remote Desktop / VNC / AnyDesk Control",
                risk_score=90,
                port=3389,
                process_name="RemoteHost",
                pid=None
            )
    
    # 1. Analyze Suspicious Ports
    if suspicious_ports:
        for sp in suspicious_ports:
            risk_score += 25
            alert_msg = f"Suspicious RAT/C2 port {sp['port']} active by {sp['process']} (PID: {sp['pid']})"
            active_alerts.append({
                "severity": sp["risk_level"],
                "message": alert_msg,
                "type": "Network Anomaly"
            })
            
            # Log to DB if new
            alert_key = f"port_{sp['port']}_{sp['pid']}"
            if alert_key not in _alerted_keys:
                _alerted_keys.add(alert_key)
                database.log_security_event(
                    event_type="Port Anomaly",
                    description=alert_msg,
                    severity=sp["risk_level"],
                    process_name=sp["process"],
                    pid=sp["pid"],
                    details=f"Port: {sp['port']}, Remote: {sp.get('remote_address')}"
                )
                database.log_threat(
                    threat_name=sp["threat"],
                    risk_score=85 if sp["risk_level"] == "High" else 55,
                    port=sp["port"],
                    process_name=sp["process"],
                    pid=sp["pid"]
                )

    # 2. Analyze Processes provenance and compute process risk
    for p in processes:
        p_score, reasons, level = analyze_process_risk(p)
        p["risk_score"] = p_score
        p["risk_level"] = level
        p["risk_reasons"] = reasons
        
        if p_score >= config.RISK_LEVEL_ELEVATED:
            suspicious_processes.append(p)
            risk_score += (15 if level == "High" else 8)
            
            alert_key = f"proc_{p['name']}_{p['pid']}"
            if alert_key not in _alerted_keys:
                _alerted_keys.add(alert_key)
                database.log_security_event(
                    event_type="Suspicious Process",
                    description=f"Process {p['name']} flagged: {', '.join(reasons)}",
                    severity=level,
                    process_name=p["name"],
                    pid=p["pid"],
                    details=f"Path: {p['exe']}"
                )

    # 3. Detect Multiple Outbound Connections per process
    outbound_by_proc = {}
    for conn in connections:
        if conn.get("remote_ip") not in ("0.0.0.0", "127.0.0.1", ""):
            proc_name = conn.get("process_name", "Unknown")
            outbound_by_proc[proc_name] = outbound_by_proc.get(proc_name, 0) + 1

    for proc_name, count in outbound_by_proc.items():
        if count > 20 and proc_name.lower() not in ("chrome.exe", "msedge.exe", "firefox.exe", "brave.exe", "python.exe", "code.exe"):
            risk_score += 15
            active_alerts.append({
                "severity": "Medium",
                "message": f"Process {proc_name} has high outbound connection fan-out ({count} connections)",
                "type": "Outbound Flood"
            })

    # 4. Global CPU Stress Analysis
    cpu_val = system_metrics.get("cpu_percent", 0.0)
    if cpu_val > 90.0:
        risk_score += 10
        active_alerts.append({
            "severity": "Warning",
            "message": f"Overall CPU usage critical at {cpu_val:.1f}%",
            "type": "Resource Spike"
        })

    # Cap overall risk score between 5% and 98%
    risk_score = max(5, min(98, risk_score))
    
    # Determine Threat Level & AI Prediction
    if risk_score >= 70:
        threat_level = "Critical Threat"
        ai_prediction_safe = False
        ai_prediction_text = "RAT / Malicious Activity Suspected"
        system_health = "Critical Risk"
    elif risk_score >= 40:
        threat_level = "Elevated Risk"
        ai_prediction_safe = False
        ai_prediction_text = "Suspicious Anomalies Detected"
        system_health = "Warning"
    else:
        threat_level = "Normal"
        ai_prediction_safe = True
        ai_prediction_text = "System is Safe"
        system_health = "Optimal"

    # Security Status Check (Camera, Microphone, Screen Recording, Remote Access)
    screen_tools = {"obs64.exe", "obs32.exe", "camtasia.exe", "bandicam.exe", "action.exe", "sharex.exe"}
    detected_screen = any(p.get("name", "").lower() in screen_tools for p in processes)

    security_status = {
        "camera_active": priv.get("camera_active", False),
        "camera_apps": priv.get("camera_apps", []),
        "mic_active": priv.get("mic_active", False),
        "mic_apps": priv.get("mic_apps", []),
        "screen_recording": detected_screen or priv.get("remote_active", False),
        "remote_access": priv.get("remote_active", False),
        "remote_reasons": priv.get("remote_reasons", [])
    }

    return {
        "overall_health": system_health,
        "risk_score": risk_score,
        "threat_level": threat_level,
        "ai_prediction_safe": ai_prediction_safe,
        "ai_prediction_text": ai_prediction_text,
        "active_alerts": active_alerts,
        "suspicious_processes": suspicious_processes,
        "security_status": security_status
    }
