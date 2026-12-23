"""
System monitoring telemetry collector using psutil and Windows APIs.
Collects CPU, Memory, Disk, Process list, Parent-Child process tree,
Startup programs, and Logged-in user information.
"""
import os
import sys
import psutil
import datetime
from typing import List, Dict, Any

# Windows-specific registry access for Startup Programs
if sys.platform == "win32":
    import winreg
else:
    winreg = None

def get_system_metrics() -> Dict[str, Any]:
    """Collect real-time CPU, RAM, Disk, and Process stats."""
    cpu_percent = psutil.cpu_percent(interval=0.1)
    
    mem = psutil.virtual_memory()
    ram_percent = mem.percent
    ram_used_gb = round(mem.used / (1024 ** 3), 2)
    ram_total_gb = round(mem.total / (1024 ** 3), 2)
    
    # Primary disk
    try:
        disk = psutil.disk_usage('C:\\' if sys.platform == 'win32' else '/')
        disk_percent = disk.percent
        disk_used_gb = round(disk.used / (1024 ** 3), 1)
        disk_total_gb = round(disk.total / (1024 ** 3), 1)
    except Exception:
        disk_percent = 0.0
        disk_used_gb = 0.0
        disk_total_gb = 0.0

    pids = psutil.pids()
    total_processes = len(pids)

    # Per-core CPU utilization
    per_cpu = psutil.cpu_percent(interval=None, percpu=True)
    
    # System boot time
    boot_time = datetime.datetime.fromtimestamp(psutil.boot_time()).strftime("%Y-%m-%d %H:%M:%S")

    return {
        "cpu_percent": cpu_percent,
        "ram_percent": ram_percent,
        "ram_used_gb": ram_used_gb,
        "ram_total_gb": ram_total_gb,
        "disk_percent": disk_percent,
        "disk_used_gb": disk_used_gb,
        "disk_total_gb": disk_total_gb,
        "total_processes": total_processes,
        "per_cpu": per_cpu,
        "boot_time": boot_time
    }

def get_logged_in_user() -> Dict[str, Any]:
    """Retrieve currently logged-in user information."""
    username = "Unknown"
    terminal = "Console"
    login_time = "N/A"
    
    try:
        username = os.getlogin()
    except Exception:
        pass
        
    try:
        users = psutil.users()
        if users:
            u = users[0]
            username = u.name
            terminal = u.terminal or "Console"
            login_time = datetime.datetime.fromtimestamp(u.started).strftime("%Y-%m-%d %H:%M:%S")
    except Exception:
        pass

    return {
        "username": username,
        "terminal": terminal,
        "login_time": login_time
    }

def get_running_processes(sort_by: str = "cpu", limit: int = 50) -> List[Dict[str, Any]]:
    """
    Retrieve active running processes with PID, Name, CPU %, Memory %,
    executable path, username, and status.
    """
    procs = []
    for p in psutil.process_iter(['pid', 'name', 'cpu_percent', 'memory_percent', 'exe', 'username', 'status', 'num_threads']):
        try:
            info = p.info
            name = info.get('name') or "Unknown"
            pid = info.get('pid')
            cpu = info.get('cpu_percent') or 0.0
            mem = round(info.get('memory_percent') or 0.0, 2)
            exe = info.get('exe') or "N/A"
            user = info.get('username') or "N/A"
            status = info.get('status') or "running"
            threads = info.get('num_threads') or 1
            
            procs.append({
                "pid": pid,
                "name": name,
                "cpu_percent": cpu,
                "memory_percent": mem,
                "exe": exe,
                "user": user,
                "status": status,
                "threads": threads
            })
        except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
            continue

    if sort_by == "cpu":
        procs.sort(key=lambda x: x["cpu_percent"], reverse=True)
    elif sort_by == "memory":
        procs.sort(key=lambda x: x["memory_percent"], reverse=True)
    elif sort_by == "pid":
        procs.sort(key=lambda x: x["pid"])
    else:
        procs.sort(key=lambda x: x["cpu_percent"], reverse=True)

    return procs[:limit]

def get_parent_child_relationships(limit: int = 25) -> List[Dict[str, Any]]:
    """
    Map parent-child process tree relationships for forensic process analysis
    using a single process snapshot to avoid N+1 OS lookups.
    """
    snapshot = []
    pid_to_name: Dict[int, str] = {}
    for p in psutil.process_iter(['pid', 'name', 'ppid']):
        try:
            pid = p.info['pid']
            name = p.info['name'] or "Unknown"
            ppid = p.info.get('ppid') or 0
            pid_to_name[pid] = name
            snapshot.append((pid, name, ppid))
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue

    relationships = []
    for pid, name, ppid in snapshot:
        if ppid <= 0:
            continue
        parent_name = pid_to_name.get(ppid, f"PID {ppid}")
        relationships.append({
            "parent_name": parent_name,
            "child_name": name,
            "pid": pid,
            "ppid": ppid
        })

    return relationships[:limit]

def get_startup_programs() -> List[Dict[str, str]]:
    """
    Inspect Windows Startup Registry keys and Startup folders
    to detect persistence mechanisms used by RATs/Malware.
    """
    startup_list = []
    
    if not winreg:
        return [{"name": "Mock Startup Hook (Demo)", "path": r"C:\Windows\explorer.exe", "source": "HKCU\\Run"}]

    registry_targets = [
        (winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Run", "HKCU\\Run"),
        (winreg.HKEY_LOCAL_MACHINE, r"Software\Microsoft\Windows\CurrentVersion\Run", "HKLM\\Run")
    ]

    for root, subkey, label in registry_targets:
        try:
            with winreg.OpenKey(root, subkey, 0, winreg.KEY_READ) as key:
                i = 0
                while True:
                    try:
                        name, value, _ = winreg.EnumValue(key, i)
                        startup_list.append({
                            "name": name,
                            "path": str(value),
                            "source": label
                        })
                        i += 1
                    except OSError:
                        break
        except Exception:
            continue

    # Startup Folder check
    try:
        appdata = os.environ.get("APPDATA")
        if appdata:
            startup_folder = os.path.join(appdata, r"Microsoft\Windows\Start Menu\Programs\Startup")
            if os.path.exists(startup_folder):
                for item in os.listdir(startup_folder):
                    if item.lower() != "desktop.ini":
                        startup_list.append({
                            "name": item,
                            "path": os.path.join(startup_folder, item),
                            "source": "Startup Folder"
                        })
    except Exception:
        pass

    return startup_list
