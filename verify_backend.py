"""
Verification script for backend telemetry, database persistence,
behavior engine risk calculations, and PDF/CSV report generation.
"""
import sys
import os

# Add project root to sys.path
sys.path.insert(0, os.path.abspath(os.path.dirname(__file__)))

import config
from core import system_monitor, network_monitor, behavior_engine, database, report_generator

def test_database():
    print("Testing Database...")
    database.init_db()
    database.log_metric(12.5, 45.0, 60.0, 180, 1024, 2048)
    history = database.get_metric_history(limit=5)
    assert len(history) > 0, "Metric history should not be empty"
    
    database.log_security_event("Test Event", "System diagnostic test completed", "Info", "verify.exe", 9999)
    events = database.get_recent_events(limit=5)
    assert len(events) > 0, "Security events should not be empty"
    print("[OK] Database operations verified.")

def test_system_monitoring():
    print("Testing System Monitoring...")
    metrics = system_monitor.get_system_metrics()
    assert "cpu_percent" in metrics
    assert "ram_percent" in metrics
    assert "disk_percent" in metrics
    assert metrics["total_processes"] > 0
    print(f"[OK] Metrics captured: CPU={metrics['cpu_percent']}%, RAM={metrics['ram_percent']}%, Procs={metrics['total_processes']}")

    user_info = system_monitor.get_logged_in_user()
    print(f"[OK] Logged-in user: {user_info['username']}")

    procs = system_monitor.get_running_processes(sort_by="cpu", limit=10)
    assert len(procs) > 0
    print(f"[OK] Top process: {procs[0]['name']} (PID: {procs[0]['pid']}, CPU: {procs[0]['cpu_percent']}%)")

    rel = system_monitor.get_parent_child_relationships(limit=5)
    print(f"[OK] Parent-child relationships mapped: {len(rel)} entries")

    startups = system_monitor.get_startup_programs()
    print(f"[OK] Startup programs detected: {len(startups)} entries")

def test_network_monitoring():
    print("Testing Network Monitoring...")
    net_io = network_monitor.get_network_io_stats()
    assert "bytes_sent" in net_io
    print(f"[OK] Network I/O stats: Sent={net_io['sent_mb']} MB, Recv={net_io['recv_mb']} MB")

    conns = network_monitor.get_active_connections(limit=20)
    print(f"[OK] Active network sockets captured: {len(conns)} connections")

    suspicious = network_monitor.get_suspicious_port_detections()
    print(f"[OK] Suspicious port scan completed: {len(suspicious)} suspicious ports detected")

def test_behavior_engine():
    print("Testing Behavior Engine & Risk Scoring...")
    metrics = system_monitor.get_system_metrics()
    procs = system_monitor.get_running_processes(limit=30)
    conns = network_monitor.get_active_connections(limit=30)
    suspicious = network_monitor.get_suspicious_port_detections()

    analysis = behavior_engine.evaluate_system_behavior(metrics, procs, conns, suspicious)
    assert "risk_score" in analysis
    assert "overall_health" in analysis
    assert "threat_level" in analysis
    assert "security_status" in analysis
    print(f"[OK] System Health: {analysis['overall_health']}, Risk Score: {analysis['risk_score']}%, Threat Level: {analysis['threat_level']}")

def test_report_generation():
    print("Testing Report Generation (PDF & CSV)...")
    metrics = system_monitor.get_system_metrics()
    procs = system_monitor.get_running_processes(limit=15)
    conns = network_monitor.get_active_connections(limit=15)
    suspicious = network_monitor.get_suspicious_port_detections()
    analysis = behavior_engine.evaluate_system_behavior(metrics, procs, conns, suspicious)
    events = database.get_recent_events(limit=10)
    user_info = system_monitor.get_logged_in_user()

    pdf_bytes = report_generator.generate_pdf_report(metrics, analysis, events, suspicious, user_info)
    assert len(pdf_bytes) > 1000, "PDF should be generated with content"
    print(f"[OK] PDF Security Report generated successfully ({len(pdf_bytes)} bytes)")

    csv_procs = report_generator.export_processes_csv(procs)
    assert len(csv_procs) > 50
    print("[OK] CSV Process Snapshot generated successfully")

    csv_conns = report_generator.export_connections_csv(conns)
    assert len(csv_conns) > 50
    print("[OK] CSV Connections Snapshot generated successfully")

def test_privacy_monitoring():
    print("Testing Privacy & Surveillance Monitoring (Camera, Mic, Remote)...")
    from core import privacy_monitor
    cam_active, cam_apps = privacy_monitor.get_camera_access_status()
    mic_active, mic_apps = privacy_monitor.get_microphone_access_status()
    remote_active, remote_reasons = privacy_monitor.get_remote_desktop_access_status()
    snapshot = privacy_monitor.get_complete_privacy_snapshot()

    assert "camera_active" in snapshot
    assert "mic_active" in snapshot
    assert "remote_active" in snapshot
    print(f"[OK] Camera Status: Active={cam_active} (Apps: {cam_apps})")
    print(f"[OK] Microphone Status: Active={mic_active} (Apps: {mic_apps})")
    print(f"[OK] Remote Desktop Status: Active={remote_active} (Reasons: {remote_reasons})")

if __name__ == "__main__":
    print("=== STARTING AI RAT DETECTION BACKEND VERIFICATION ===")
    test_database()
    test_system_monitoring()
    test_network_monitoring()
    test_privacy_monitoring()
    test_behavior_engine()
    test_report_generation()
    print("=== ALL VERIFICATION TESTS PASSED SUCCESSFULLY ===")
