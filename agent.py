#!/usr/bin/env python3
"""
Lightweight Remote Telemetry Agent for AI RAT Detection Dashboard.
Streams real live OS metrics (CPU, per-core %, RAM, Disk, Processes, Sockets,
Suspicious Ports, Parent-Child Tree) from ANY Windows, Linux, macOS, or
Android (Termux) device to your deployed Vercel dashboard.

Usage:
    pip install psutil
    python agent.py --url https://ai-rat-detection-dashboard.vercel.app --device my-laptop
"""
import argparse
import datetime
import json
import os
import platform
import socket
import sys
import time
import urllib.error
import urllib.request

try:
    import psutil
except ImportError:
    print("ERROR: psutil is required. Install it with: pip install psutil")
    sys.exit(1)

sys.path.insert(0, os.path.abspath(os.path.dirname(__file__)))
from core import system_monitor, network_monitor


def build_payload(device_id: str) -> dict:
    metrics = system_monitor.get_system_metrics()
    net_io = network_monitor.get_network_io_stats()
    now = datetime.datetime.now()
    metrics["sent_speed_kbps"] = net_io["sent_speed_kbps"]
    metrics["recv_speed_kbps"] = net_io["recv_speed_kbps"]
    metrics["sent_mb"] = net_io["sent_mb"]
    metrics["recv_mb"] = net_io["recv_mb"]
    metrics["timestamp"] = now.strftime("%Y-%m-%d %H:%M:%S")
    metrics["time_label"] = now.strftime("%H:%M:%S")

    processes = system_monitor.get_running_processes(sort_by="cpu", limit=40)
    connections = network_monitor.get_active_connections(limit=60)
    suspicious_ports = network_monitor.get_suspicious_port_detections(connections=connections)
    parent_child = system_monitor.get_parent_child_relationships(limit=25)
    startup_items = system_monitor.get_startup_programs()
    logged_user = system_monitor.get_logged_in_user()

    return {
        "device_id": device_id,
        "hostname": socket.gethostname(),
        "os_label": f"{platform.system()} {platform.release()}",
        "logged_user": logged_user,
        "metrics": metrics,
        "processes": processes,
        "connections": connections,
        "suspicious_ports": suspicious_ports,
        "parent_child": parent_child,
        "startup_items": startup_items,
    }


def main():
    parser = argparse.ArgumentParser(description="Stream real OS telemetry to AI RAT Detection Dashboard")
    parser.add_argument("--url", required=True, help="Base Vercel URL, e.g. https://ai-rat-detection-dashboard.vercel.app")
    parser.add_argument("--device", default=socket.gethostname(), help="Device ID shown in dashboard selector")
    parser.add_argument("--interval", type=float, default=3.0, help="Push interval in seconds (default: 3.0)")
    parser.add_argument("--key", default="", help="Optional INGEST_KEY if configured on Vercel")
    args = parser.parse_args()

    endpoint = args.url.rstrip("/") + "/api/ingest"
    headers = {"Content-Type": "application/json"}
    if args.key:
        headers["x-agent-key"] = args.key

    print(f"Streaming live telemetry for '{args.device}' -> {endpoint}")
    print("Press Ctrl+C to stop.\n")

    # Prime psutil CPU deltas
    psutil.cpu_percent(interval=None)
    try:
        while True:
            try:
                payload = build_payload(args.device)
                data = json.dumps(payload).encode("utf-8")
                req = urllib.request.Request(endpoint, data=data, headers=headers, method="POST")
                with urllib.request.urlopen(req, timeout=8) as resp:
                    print(f"[{payload['metrics']['time_label']}] HTTP {resp.status} | CPU {payload['metrics']['cpu_percent']}% | RAM {payload['metrics']['ram_percent']}% | Procs {payload['metrics']['total_processes']}")
            except urllib.error.HTTPError as e:
                print(f"[ERROR] HTTP {e.code}: {e.read().decode('utf-8', errors='replace')}")
            except Exception as e:
                print(f"[ERROR] {e}")
            time.sleep(max(1.0, args.interval))
    except KeyboardInterrupt:
        print("\nAgent stopped.")


if __name__ == "__main__":
    main()
