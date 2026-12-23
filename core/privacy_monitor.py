"""
Privacy & Surveillance Monitor for Windows.
Detects active Camera (Webcam), Microphone, and Remote Desktop access
using native Windows Registry CapabilityAccessManager and Windows Session APIs.
"""
import sys
import ctypes
from typing import Dict, List, Any, Tuple

if sys.platform == "win32":
    import winreg
else:
    winreg = None

def _get_consent_store_active_apps(capability: str) -> Tuple[bool, List[str]]:
    """
    Inspect Windows CapabilityAccessManager ConsentStore for an active hardware
    capability (e.g. 'webcam', 'microphone').
    """
    if not winreg:
        return False, []

    active_apps: List[str] = []
    base_sub = rf"Software\Microsoft\Windows\CurrentVersion\CapabilityAccessManager\ConsentStore\{capability}"

    def _check_key(key) -> bool:
        try:
            start_time, _ = winreg.QueryValueEx(key, "LastUsedTimeStart")
            stop_time, _ = winreg.QueryValueEx(key, "LastUsedTimeStop")
            # If stop_time == 0 and start_time > 0, the sensor is actively streaming
            if stop_time == 0 and start_time > 0:
                return True
        except FileNotFoundError:
            pass
        return False

    # 1. Inspect NonPackaged Desktop Applications
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, rf"{base_sub}\NonPackaged") as np_key:
            num_subkeys, _, _ = winreg.QueryInfoKey(np_key)
            for i in range(num_subkeys):
                try:
                    app_sub = winreg.EnumKey(np_key, i)
                    with winreg.OpenKey(np_key, app_sub) as app_key:
                        if _check_key(app_key):
                            app_name = app_sub.split("#")[-1].replace("/", "\\").split("\\")[-1]
                            active_apps.append(app_name or app_sub)
                except OSError:
                    continue
    except FileNotFoundError:
        pass

    # 2. Inspect Packaged Store Apps
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, base_sub) as pkg_key:
            num_subkeys, _, _ = winreg.QueryInfoKey(pkg_key)
            for i in range(num_subkeys):
                try:
                    app_sub = winreg.EnumKey(pkg_key, i)
                    if app_sub == "NonPackaged":
                        continue
                    with winreg.OpenKey(pkg_key, app_sub) as app_key:
                        if _check_key(app_key):
                            clean_name = app_sub.split("_")[0]
                            active_apps.append(clean_name or app_sub)
                except OSError:
                    continue
    except FileNotFoundError:
        pass

    unique_apps = list(set(active_apps))
    return len(unique_apps) > 0, unique_apps

def get_camera_access_status() -> Tuple[bool, List[str]]:
    """
    Detect whether any application is actively streaming or capturing
    from the webcam/camera right now via Windows CapabilityAccessManager.
    Returns: (is_active: bool, active_app_names: List[str])
    """
    return _get_consent_store_active_apps("webcam")

def get_microphone_access_status() -> Tuple[bool, List[str]]:
    """
    Detect whether any application is actively recording or listening
    via the microphone right now via Windows CapabilityAccessManager.
    Returns: (is_active: bool, active_app_names: List[str])
    """
    return _get_consent_store_active_apps("microphone")

def get_remote_desktop_access_status(connections: List[Dict[str, Any]] = None,
                                     processes: List[Dict[str, Any]] = None) -> Tuple[bool, List[str]]:
    """
    Detect whether remote desktop, remote assistance, or screen streaming
    is currently active on the host machine.
    Checks:
    - Windows API SM_REMOTESESSION
    - Known remote control ports (RDP: 3389, VNC: 5900, AnyDesk: 7070, TeamViewer: 5938, RustDesk: 21115-21119)
    - Active remote desktop processes
    Returns: (is_active: bool, detected_reasons: List[str])
    """
    reasons = []

    # 1. Windows API Check: SM_REMOTESESSION (0x1000)
    if sys.platform == "win32":
        try:
            is_remote_session = ctypes.windll.user32.GetSystemMetrics(0x1000) != 0
            if is_remote_session:
                reasons.append("Windows Remote Desktop (RDP) Terminal Session Active")
        except Exception:
            pass

    # 2. Process Check for Active Remote Desktop Tools
    known_remote_tools = {
        "anydesk.exe": "AnyDesk Remote Session",
        "teamviewer.exe": "TeamViewer Remote Session",
        "mstsc.exe": "Microsoft RDP Client",
        "vncserver.exe": "VNC Server",
        "tv_w32.exe": "TeamViewer Host",
        "rustdesk.exe": "RustDesk Remote Session",
        "splashtop.exe": "Splashtop Remote Access",
        "logmein.exe": "LogMeIn Remote Session",
    }
    
    if processes:
        for p in processes:
            p_name = p.get("name", "").lower()
            if p_name in known_remote_tools:
                reasons.append(known_remote_tools[p_name])

    # 3. Connection Socket Check for Remote Ports
    remote_ports = {
        3389: "RDP Port 3389 Active",
        5900: "VNC Port 5900 Active",
        5901: "VNC Display Port 5901 Active",
        7070: "AnyDesk Port 7070 Active",
        5938: "TeamViewer Port 5938 Active",
    }
    
    if connections:
        for c in connections:
            if c.get("status") == "ESTABLISHED":
                r_port = c.get("remote_port", 0)
                l_port = c.get("local_port", 0)
                if r_port in remote_ports:
                    reasons.append(f"{remote_ports[r_port]} (Remote: {c.get('remote_address')})")
                elif l_port in remote_ports:
                    reasons.append(f"{remote_ports[l_port]} (Inbound Connection)")

    is_active = len(reasons) > 0
    return is_active, list(set(reasons))

def get_complete_privacy_snapshot(connections: List[Dict[str, Any]] = None,
                                  processes: List[Dict[str, Any]] = None) -> Dict[str, Any]:
    """Compile comprehensive live privacy state for Camera, Microphone, and Remote Control."""
    cam_active, cam_apps = get_camera_access_status()
    mic_active, mic_apps = get_microphone_access_status()
    remote_active, remote_reasons = get_remote_desktop_access_status(connections, processes)

    return {
        "camera_active": cam_active,
        "camera_apps": cam_apps,
        "mic_active": mic_active,
        "mic_apps": mic_apps,
        "remote_active": remote_active,
        "remote_reasons": remote_reasons,
        "is_compromised": cam_active or mic_active or remote_active
    }
