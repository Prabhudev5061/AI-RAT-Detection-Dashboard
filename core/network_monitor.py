"""
Network monitoring telemetry collector using psutil.net_connections,
net_io_counters, and port security threat analysis.
"""
import time
import psutil
import socket
from typing import List, Dict, Any, Optional
import config

# Global cache to compute instantaneous bytes per second rate
_prev_net_io = None
_prev_net_time = None

def get_network_io_stats() -> Dict[str, Any]:
    """Retrieve cumulative and instantaneous network transmission metrics."""
    global _prev_net_io, _prev_net_time

    current_io = psutil.net_io_counters()
    now = time.time()
    
    bytes_sent = current_io.bytes_sent
    bytes_recv = current_io.bytes_recv
    packets_sent = current_io.packets_sent
    packets_recv = current_io.packets_recv

    # Calculate speeds (bytes per second)
    sent_speed = 0.0
    recv_speed = 0.0
    
    if _prev_net_io is not None and _prev_net_time is not None:
        delta_t = now - _prev_net_time
        if delta_t > 0:
            sent_speed = max(0, bytes_sent - _prev_net_io.bytes_sent) / delta_t
            recv_speed = max(0, bytes_recv - _prev_net_io.bytes_recv) / delta_t

    _prev_net_io = current_io
    _prev_net_time = now

    return {
        "bytes_sent": bytes_sent,
        "bytes_recv": bytes_recv,
        "packets_sent": packets_sent,
        "packets_recv": packets_recv,
        "sent_speed_kbps": round(sent_speed / 1024, 2),
        "recv_speed_kbps": round(recv_speed / 1024, 2),
        "sent_mb": round(bytes_sent / (1024 * 1024), 2),
        "recv_mb": round(bytes_recv / (1024 * 1024), 2)
    }

def get_active_connections(limit: int = 50) -> List[Dict[str, Any]]:
    """
    Retrieve active network connections:
    Local Address, Remote Address, Status, PID, Process Name, Protocol.
    """
    connections = []
    
    try:
        net_conns = psutil.net_connections(kind='inet')
    except (psutil.AccessDenied, PermissionError):
        try:
            net_conns = psutil.net_connections(kind='tcp')
        except Exception:
            net_conns = []

    # Map PIDs to process names efficiently
    pid_map = {}
    for conn in net_conns:
        if conn.pid and conn.pid not in pid_map:
            try:
                p = psutil.Process(conn.pid)
                pid_map[conn.pid] = p.name()
            except Exception:
                pid_map[conn.pid] = "System"

    for conn in net_conns:
        protocol = "TCP" if conn.type == socket.SOCK_STREAM else "UDP"
        
        laddr = f"{conn.laddr.ip}:{conn.laddr.port}" if conn.laddr else "0.0.0.0:0"
        
        if conn.raddr:
            raddr = f"{conn.raddr.ip}:{conn.raddr.port}"
            remote_ip = conn.raddr.ip
            remote_port = conn.raddr.port
        else:
            raddr = "0.0.0.0:0"
            remote_ip = "0.0.0.0"
            remote_port = 0

        proc_name = pid_map.get(conn.pid, "Unknown")
        
        # Check if local or remote port is suspicious
        is_suspicious = False
        threat_label = ""
        risk_level = "Low"
        
        check_ports = [conn.laddr.port if conn.laddr else 0, remote_port]
        for p in check_ports:
            if p in config.SUSPICIOUS_PORTS:
                is_suspicious = True
                threat_label = config.SUSPICIOUS_PORTS[p]["threat"]
                risk_level = config.SUSPICIOUS_PORTS[p]["risk"]
                break

        connections.append({
            "pid": conn.pid or 0,
            "process_name": proc_name,
            "protocol": protocol,
            "local_address": laddr,
            "remote_address": raddr,
            "remote_ip": remote_ip,
            "remote_port": remote_port,
            "local_port": conn.laddr.port if conn.laddr else 0,
            "status": conn.status or "ESTABLISHED",
            "is_suspicious": is_suspicious,
            "threat_label": threat_label,
            "risk_level": risk_level
        })

    return connections[:limit]

def get_suspicious_port_detections(connections: Optional[List[Dict[str, Any]]] = None) -> List[Dict[str, Any]]:
    """
    Scan network connections to detect ports matching known RAT,
    reverse shell, or C2 botnet communication ports.
    Accepts an optional pre-fetched connections list to avoid rescanning sockets.
    """
    all_conns = connections if connections is not None else get_active_connections(limit=250)
    suspicious = []
    seen = set()

    for c in all_conns:
        port = c["remote_port"] if c["remote_port"] in config.SUSPICIOUS_PORTS else c["local_port"]
        if port in config.SUSPICIOUS_PORTS:
            key = (port, c["process_name"], c["status"])
            if key not in seen:
                seen.add(key)
                suspicious.append({
                    "port": port,
                    "process": c["process_name"],
                    "pid": c["pid"],
                    "threat": config.SUSPICIOUS_PORTS[port]["threat"],
                    "risk_level": config.SUSPICIOUS_PORTS[port]["risk"],
                    "remote_address": c["remote_address"],
                    "status": c["status"]
                })

    return suspicious
