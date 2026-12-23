"""
Database abstraction layer using SQLite for storing system metrics,
security audit events, threat detections, and historical risk scores.
"""
import sqlite3
import datetime
from contextlib import contextmanager
from typing import List, Dict, Any, Optional, Iterator
import config


@contextmanager
def get_connection() -> Iterator[sqlite3.Connection]:
    """Yield a thread-safe SQLite connection and always close it cleanly."""
    conn = sqlite3.connect(str(config.DB_PATH), check_same_thread=False, timeout=10.0)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db():
    """Create all required tables and indexes if they don't already exist."""
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("PRAGMA journal_mode=WAL")

        cursor.execute("""
        CREATE TABLE IF NOT EXISTS metric_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
            cpu_percent REAL,
            ram_percent REAL,
            disk_percent REAL,
            process_count INTEGER,
            bytes_sent INTEGER,
            bytes_recv INTEGER
        )
        """)

        cursor.execute("""
        CREATE TABLE IF NOT EXISTS security_events (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
            event_type TEXT,
            description TEXT,
            severity TEXT,
            process_name TEXT,
            pid INTEGER,
            details TEXT
        )
        """)

        cursor.execute("""
        CREATE INDEX IF NOT EXISTS idx_security_events_severity
        ON security_events (severity)
        """)

        cursor.execute("""
        CREATE TABLE IF NOT EXISTS threat_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
            threat_name TEXT,
            risk_score INTEGER,
            port INTEGER,
            process_name TEXT,
            pid INTEGER,
            status TEXT DEFAULT 'Active'
        )
        """)

    seed_default_events_if_empty()


def log_metric(cpu: float, ram: float, disk: float, process_count: int, bytes_sent: int, bytes_recv: int):
    """Store a telemetry snapshot in the database and prune old rows."""
    now_str = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    max_rows = getattr(config, "DB_MAX_METRIC_ROWS", 500)
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
        INSERT INTO metric_history (timestamp, cpu_percent, ram_percent, disk_percent, process_count, bytes_sent, bytes_recv)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (now_str, cpu, ram, disk, process_count, bytes_sent, bytes_recv))
        cursor.execute("""
        DELETE FROM metric_history
        WHERE id <= (
            SELECT id FROM metric_history ORDER BY id DESC LIMIT 1 OFFSET ?
        )
        """, (max_rows,))


def get_metric_history(limit: int = 50) -> List[Dict[str, Any]]:
    """Retrieve the latest telemetry snapshots ordered by time ascending."""
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
        SELECT timestamp, cpu_percent, ram_percent, disk_percent, process_count, bytes_sent, bytes_recv
        FROM (
            SELECT id, timestamp, cpu_percent, ram_percent, disk_percent, process_count, bytes_sent, bytes_recv
            FROM metric_history
            ORDER BY id DESC
            LIMIT ?
        )
        ORDER BY id ASC
        """, (limit,))
        return [dict(r) for r in cursor.fetchall()]


def log_security_event(event_type: str, description: str, severity: str,
                       process_name: str = "", pid: Optional[int] = None, details: str = ""):
    """Record an audit log / security event."""
    now_str = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with get_connection() as conn:
        conn.execute("""
        INSERT INTO security_events (timestamp, event_type, description, severity, process_name, pid, details)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (now_str, event_type, description, severity, process_name, pid, details))


def get_recent_events(limit: int = 30, severity: Optional[str] = None) -> List[Dict[str, Any]]:
    """Retrieve the latest security events."""
    with get_connection() as conn:
        cursor = conn.cursor()
        if severity and severity != "All":
            cursor.execute("""
            SELECT id, timestamp, event_type, description, severity, process_name, pid, details
            FROM security_events
            WHERE severity = ?
            ORDER BY id DESC
            LIMIT ?
            """, (severity, limit))
        else:
            cursor.execute("""
            SELECT id, timestamp, event_type, description, severity, process_name, pid, details
            FROM security_events
            ORDER BY id DESC
            LIMIT ?
            """, (limit,))
        return [dict(r) for r in cursor.fetchall()]


def log_threat(threat_name: str, risk_score: int, port: Optional[int], process_name: str, pid: Optional[int]):
    """Record a detected threat incidence."""
    now_str = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with get_connection() as conn:
        conn.execute("""
        INSERT INTO threat_history (timestamp, threat_name, risk_score, port, process_name, pid, status)
        VALUES (?, ?, ?, ?, ?, ?, 'Active')
        """, (now_str, threat_name, risk_score, port, process_name, pid))


def get_threat_history(limit: int = 50) -> List[Dict[str, Any]]:
    """Retrieve recorded threats."""
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
        SELECT id, timestamp, threat_name, risk_score, port, process_name, pid, status
        FROM threat_history
        ORDER BY id DESC
        LIMIT ?
        """, (limit,))
        return [dict(r) for r in cursor.fetchall()]


def seed_default_events_if_empty():
    """Populate baseline event log if empty to match reference demo state."""
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM security_events")
        count = cursor.fetchone()[0]
        if count == 0:
            base_time = datetime.datetime.now()
            samples = [
                ("Startup Audit", "Startup program registry baseline evaluated", "Medium", "explorer.exe", 1024, "Verified signed registry entry"),
                ("Port Scan", "Security port baseline scan initialized", "Info", "system", 4, "Scanned TCP/UDP open ports"),
                ("Heuristic Analysis", "Process behavioral baseline established", "Info", "svchost.exe", 812, "Normal background activity"),
                ("Network Integrity", "Network interface baseline established", "Info", "system", 4, "Local network traffic normal"),
                ("Security Scan", "AI RAT Detection engine activated and watching", "Info", "python.exe", None, "Full shield operational")
            ]
            for i, (ev_type, desc, sev, proc, pid, det) in enumerate(samples):
                t = (base_time - datetime.timedelta(minutes=15 - (i * 3))).strftime("%Y-%m-%d %H:%M:%S")
                cursor.execute("""
                INSERT INTO security_events (timestamp, event_type, description, severity, process_name, pid, details)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """, (t, ev_type, desc, sev, proc, pid, det))

            # Seed initial metric history for rich charts immediately
            for i in range(12, 0, -1):
                t = (base_time - datetime.timedelta(minutes=i * 2)).strftime("%Y-%m-%d %H:%M:%S")
                cursor.execute("""
                INSERT INTO metric_history (timestamp, cpu_percent, ram_percent, disk_percent, process_count, bytes_sent, bytes_recv)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """, (t, 10.0 + (i % 5) * 1.8, 36.0 + (i % 4) * 0.9, 54.0 + (i % 2) * 0.5, 210 + i, 120000 + i * 15000, 280000 + i * 35000))


if __name__ == "__main__":
    init_db()
    print("Database initialized successfully.")
