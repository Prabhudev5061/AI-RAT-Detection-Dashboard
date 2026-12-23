"""
System & Network Monitoring Dashboard (AI RAT Detection)
Main Streamlit Application
"""
import datetime
import socket
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import psutil
import streamlit as st

# Local imports
import config
from core import system_monitor, network_monitor, behavior_engine, database, report_generator, privacy_monitor

# Streamlit Page Configuration
st.set_page_config(
    page_title="AI RAT Detection — Cyber Security Monitoring",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Initialize SQLite database
database.init_db()

# Load Custom CSS Styling (cached to avoid disk reads on every rerun)
@st.cache_data(show_spinner=False)
def _read_css_file(path_str: str) -> str:
    with open(path_str, "r", encoding="utf-8") as f:
        return f.read()

def load_css(theme="neon"):
    css_path = config.ASSETS_DIR / "style.css"
    if css_path.exists():
        css = _read_css_file(str(css_path))
        if theme == "crimson":
            css += "\nbody, .stApp { background-color: #0c0609 !important; }\n"
            css += ".cyber-card { border-color: rgba(225, 29, 72, 0.35) !important; background: rgba(25, 10, 15, 0.8) !important; }\n"
            css += ".kpi-card { border-color: rgba(225, 29, 72, 0.4) !important; background: rgba(30, 10, 16, 0.85) !important; }\n"
        st.markdown(f"<style>{css}</style>", unsafe_allow_html=True)

# Session State Initialization
if "theme" not in st.session_state:
    st.session_state.theme = "neon"
if "refresh_rate" not in st.session_state:
    st.session_state.refresh_rate = 5
if "simulated_rat_active" not in st.session_state:
    st.session_state.simulated_rat_active = False
if "simulated_camera_active" not in st.session_state:
    st.session_state.simulated_camera_active = False
if "simulated_mic_active" not in st.session_state:
    st.session_state.simulated_mic_active = False
if "simulated_remote_active" not in st.session_state:
    st.session_state.simulated_remote_active = False

load_css(st.session_state.theme)

# Data Collection & Polling (scan connections once and reuse for port analysis)
metrics = system_monitor.get_system_metrics()
logged_user = system_monitor.get_logged_in_user()
net_io = network_monitor.get_network_io_stats()
all_processes = system_monitor.get_running_processes(sort_by="cpu", limit=100)
all_connections = network_monitor.get_active_connections(limit=250)
connections = all_connections[:100]
suspicious_ports = network_monitor.get_suspicious_port_detections(connections=all_connections)

# Privacy Monitoring & Simulation Override
live_privacy = privacy_monitor.get_complete_privacy_snapshot(connections, all_processes)

privacy_override = {
    "camera_active": live_privacy["camera_active"] or st.session_state.simulated_camera_active,
    "camera_apps": list(set(live_privacy["camera_apps"] + (["simulated_camera_feed.exe"] if st.session_state.simulated_camera_active else []))),
    "mic_active": live_privacy["mic_active"] or st.session_state.simulated_mic_active,
    "mic_apps": list(set(live_privacy["mic_apps"] + (["simulated_audio_listener.exe"] if st.session_state.simulated_mic_active else []))),
    "remote_active": live_privacy["remote_active"] or st.session_state.simulated_remote_active,
    "remote_reasons": list(set(live_privacy["remote_reasons"] + (["Simulated AnyDesk Remote Desktop Hook"] if st.session_state.simulated_remote_active else [])))
}

# Inject Simulated RAT if user triggered simulation
if st.session_state.simulated_rat_active:
    suspicious_ports.append({
        "port": 4444,
        "process": "svchost_updater.exe",
        "pid": 3392,
        "threat": "Metasploit / Meterpreter Reverse Shell",
        "risk_level": "High",
        "remote_address": "194.26.29.112:4444",
        "status": "ESTABLISHED"
    })
    connections.insert(0, {
        "pid": 3392,
        "process_name": "svchost_updater.exe",
        "protocol": "TCP",
        "local_address": "192.168.1.105:51204",
        "remote_address": "194.26.29.112:4444",
        "remote_ip": "194.26.29.112",
        "remote_port": 4444,
        "local_port": 51204,
        "status": "ESTABLISHED",
        "is_suspicious": True,
        "threat_label": "Metasploit C2 Reverse Shell",
        "risk_level": "High"
    })

# Compute Behavior Risk Assessment
behavior = behavior_engine.evaluate_system_behavior(metrics, all_processes, connections, suspicious_ports, privacy_override=privacy_override)

# Persist Telemetry to DB
database.log_metric(
    cpu=metrics["cpu_percent"],
    ram=metrics["ram_percent"],
    disk=metrics["disk_percent"],
    process_count=metrics["total_processes"],
    bytes_sent=net_io["bytes_sent"],
    bytes_recv=net_io["bytes_recv"]
)

# Sidebar Navigation
with st.sidebar:
    st.markdown("""
    <div style="display: flex; align-items: center; gap: 12px; margin-bottom: 20px;">
        <div style="width: 44px; height: 44px; border-radius: 12px; background: linear-gradient(135deg, #6366f1, #d946ef); display: flex; align-items: center; justify-content: center; font-size: 24px; box-shadow: 0 0 15px rgba(99,102,241,0.5);">
            🛡️
        </div>
        <div>
            <h3 style="margin: 0; font-size: 1.15rem; color: #fff; font-weight: 800; letter-spacing: -0.02em;">AI RAT Detection</h3>
            <p style="margin: 0; font-size: 0.72rem; color: #94a3b8;">Next-Gen Cyber Security</p>
        </div>
    </div>
    """, unsafe_allow_html=True)

    page = st.radio(
        "NAVIGATION",
        [
            "📊 Dashboard",
            "⚡ Live Monitor",
            "🔍 Process Analysis",
            "🌐 Network Monitor",
            "🛡️ Security Tools",
            "📜 Event Logs",
            "📑 Reports",
            "⚙️ Settings"
        ],
        label_visibility="collapsed"
    )

    st.markdown("---")
    
    # Quick Control Panel
    st.markdown("##### ⚙️ QUICK CONTROLS")
    auto_refresh = st.checkbox("Auto Refresh", value=True)
    if auto_refresh:
        st.caption(f"⚡ Refreshing every {st.session_state.refresh_rate}s")
    if st.button("🔄 Force Refresh Now", use_container_width=True):
        st.rerun()

    st.markdown("---")
    
    # Sidebar footer badge matching reference photo
    st.markdown("""
    <div style="margin-top: 40px; padding: 16px; border-radius: 12px; background: rgba(255,255,255,0.03); border: 1px solid rgba(255,255,255,0.06); text-align: center;">
        <p style="font-size: 0.8rem; font-weight: 800; margin-bottom: 4px; color: #38bdf8; letter-spacing: 0.05em;">
            DETECT · ANALYSE · PREVENT
        </p>
        <p style="font-size: 0.7rem; color: #64748b; margin-bottom: 8px;">
            CYBER SECURITY NEVER SLEEPS
        </p>
        <span style="font-size: 0.65rem; color: #a855f7; font-family: monospace;">v1.0.0 | AI Powered</span>
    </div>
    """, unsafe_allow_html=True)

# Top Bar Header
now_dt = datetime.datetime.now()
now_str = now_dt.strftime("%Y-%m-%d %H:%M:%S")
date_str = now_dt.strftime("%d %b %Y")
time_str = now_dt.strftime("%H:%M:%S %A")

top_col1, top_col2, top_col3, top_col4 = st.columns([4.2, 2.6, 2.5, 2.7], vertical_alignment="center")

with top_col1:
    search_query = st.text_input(
        "Search",
        placeholder="🔍 Search processes, connections, or threats...",
        label_visibility="collapsed"
    )

badge_cls = "top-header-badge-crimson" if st.session_state.theme == "crimson" else ""

with top_col2:
    st.markdown(f"""
    <div class="top-header-badge {badge_cls}">
        <span style="font-size: 1.3rem;">📅</span>
        <div style="line-height: 1.2;">
            <div style="font-size: 0.78rem; font-weight: 700; color: #f8fafc; font-family: monospace;">{date_str}</div>
            <div style="font-size: 0.70rem; color: #94a3b8; font-family: monospace;">{time_str}</div>
        </div>
    </div>
    """, unsafe_allow_html=True)

with top_col3:
    engine_color = "#10b981" if behavior["ai_prediction_safe"] else "#ef4444"
    engine_status = "AI Engine Active" if behavior["ai_prediction_safe"] else "Threat Alert Active"
    refresh_text = f"Auto Refresh: {st.session_state.refresh_rate}s" if auto_refresh else "Auto Refresh: Paused"
    st.markdown(f"""
    <div class="top-header-badge {badge_cls}">
        <span style="height: 11px; width: 11px; min-width: 11px; background-color: {engine_color}; border-radius: 50%; display: inline-block; box-shadow: 0 0 12px {engine_color};"></span>
        <div style="line-height: 1.2;">
            <div style="font-size: 0.78rem; font-weight: 700; color: #f8fafc;">{engine_status}</div>
            <div style="font-size: 0.70rem; color: #94a3b8;">{refresh_text}</div>
        </div>
    </div>
    """, unsafe_allow_html=True)

with top_col4:
    # Phone-Style Surveillance & Privacy Dynamic Island
    sec = behavior["security_status"]
    is_cam = sec.get("camera_active", False)
    is_mic = sec.get("mic_active", False)
    is_remote = sec.get("remote_access", False)

    if is_cam and is_mic:
        cam_name = sec.get("camera_apps", ["App"])[0]
        st.markdown(f"""
        <div class="privacy-pill privacy-pill-camera" title="Camera: {cam_name} | Microphone: Active">
            <span class="privacy-dot privacy-dot-green"></span>
            <span>📹</span>
            <span class="privacy-dot privacy-dot-orange"></span>
            <span>🎙️ CAM+MIC</span>
        </div>
        """, unsafe_allow_html=True)
    elif is_cam:
        cam_name = sec.get("camera_apps", ["App"])[0]
        st.markdown(f"""
        <div class="privacy-pill privacy-pill-camera" title="Camera accessed by {cam_name}">
            <span class="privacy-dot privacy-dot-green"></span>
            <span>📹 CAM: {cam_name[:12]}</span>
        </div>
        """, unsafe_allow_html=True)
    elif is_mic:
        mic_name = sec.get("mic_apps", ["App"])[0]
        st.markdown(f"""
        <div class="privacy-pill privacy-pill-mic" title="Microphone accessed by {mic_name}">
            <span class="privacy-dot privacy-dot-orange"></span>
            <span>🎙️ MIC: {mic_name[:12]}</span>
        </div>
        """, unsafe_allow_html=True)
    elif is_remote:
        st.markdown("""
        <div class="privacy-pill privacy-pill-remote" title="Remote Desktop or Screen Access Active">
            <span class="privacy-dot privacy-dot-red"></span>
            <span>⚠️ REMOTE ACTIVE</span>
        </div>
        """, unsafe_allow_html=True)
    else:
        st.markdown("""
        <div class="privacy-pill privacy-pill-idle" title="No apps accessing Camera, Microphone, or Remote Desktop">
            <span style="font-size: 0.9rem;">🛡️</span>
            <span>Privacy Secure</span>
        </div>
        """, unsafe_allow_html=True)

st.markdown("<div style='margin-bottom: 18px;'></div>", unsafe_allow_html=True)

# ==============================================================================
# PAGE 1: DASHBOARD (Exact Match to Reference Photos)
# ==============================================================================
if page == "📊 Dashboard":
    # --- ROW 1: 4 KPI CARDS ---
    c1, c2, c3, c4 = st.columns(4)
    
    with c1:
        st.markdown(f"""
        <div class="kpi-card kpi-blue">
            <div class="kpi-header">
                <span class="kpi-title">CPU Usage</span>
                <div class="kpi-icon">⚡</div>
            </div>
            <div class="kpi-value">{metrics['cpu_percent']:.1f}%</div>
            <div style="font-size: 0.72rem; color: #94a3b8;">{len(metrics['per_cpu'])} Cores Monitored</div>
        </div>
        """, unsafe_allow_html=True)

    with c2:
        st.markdown(f"""
        <div class="kpi-card kpi-purple">
            <div class="kpi-header">
                <span class="kpi-title">RAM Usage</span>
                <div class="kpi-icon">💾</div>
            </div>
            <div class="kpi-value">{metrics['ram_percent']:.1f}%</div>
            <div style="font-size: 0.72rem; color: #94a3b8;">{metrics['ram_used_gb']} GB / {metrics['ram_total_gb']} GB</div>
        </div>
        """, unsafe_allow_html=True)

    with c3:
        st.markdown(f"""
        <div class="kpi-card kpi-gold">
            <div class="kpi-header">
                <span class="kpi-title">Disk Usage</span>
                <div class="kpi-icon">💽</div>
            </div>
            <div class="kpi-value">{metrics['disk_percent']:.1f}%</div>
            <div style="font-size: 0.72rem; color: #94a3b8;">{metrics['disk_used_gb']} GB / {metrics['disk_total_gb']} GB</div>
        </div>
        """, unsafe_allow_html=True)

    with c4:
        st.markdown(f"""
        <div class="kpi-card kpi-green">
            <div class="kpi-header">
                <span class="kpi-title">Total Processes</span>
                <div class="kpi-icon">⚙️</div>
            </div>
            <div class="kpi-value">{metrics['total_processes']}</div>
            <div style="font-size: 0.72rem; color: #94a3b8;">Active Tasks Running</div>
        </div>
        """, unsafe_allow_html=True)

    st.markdown("<div style='margin-bottom: 16px;'></div>", unsafe_allow_html=True)

    # --- ROW 2: 4 LIVE HISTORY CHARTS ---
    history_rows = database.get_metric_history(limit=25)
    if not history_rows:
        history_rows = [{
            "timestamp": now_str,
            "cpu_percent": metrics["cpu_percent"],
            "ram_percent": metrics["ram_percent"],
            "disk_percent": metrics["disk_percent"],
            "bytes_sent": net_io["bytes_sent"],
            "bytes_recv": net_io["bytes_recv"]
        }]
    df_hist = pd.DataFrame(history_rows)
    df_hist["time_label"] = df_hist["timestamp"].apply(lambda x: str(x)[-8:] if len(str(x)) >= 8 else str(x))

    h1, h2, h3, h4 = st.columns(4)

    chart_bg = "rgba(18, 20, 42, 0.4)" if st.session_state.theme == "neon" else "rgba(25, 10, 15, 0.4)"
    chart_template = "plotly_dark"

    with h1:
        st.markdown("<h6 style='color:#94a3b8; font-size:0.8rem; margin-bottom:4px;'>CPU Usage History</h6>", unsafe_allow_html=True)
        fig_cpu = px.area(df_hist, x="time_label", y="cpu_percent")
        fig_cpu.update_traces(line_color="#00d2ff", fillcolor="rgba(0, 210, 255, 0.15)")
        fig_cpu.update_layout(
            margin=dict(l=5, r=5, t=10, b=10),
            height=140,
            xaxis=dict(showgrid=False, showticklabels=False, title=None),
            yaxis=dict(range=[0, 100], showgrid=True, gridcolor="rgba(255,255,255,0.05)", title=None),
            paper_bgcolor=chart_bg,
            plot_bgcolor=chart_bg,
            template=chart_template
        )
        st.plotly_chart(fig_cpu, use_container_width=True, config={'displayModeBar': False})

    with h2:
        st.markdown("<h6 style='color:#94a3b8; font-size:0.8rem; margin-bottom:4px;'>RAM Usage History</h6>", unsafe_allow_html=True)
        fig_ram = px.area(df_hist, x="time_label", y="ram_percent")
        fig_ram.update_traces(line_color="#d946ef", fillcolor="rgba(217, 70, 239, 0.15)")
        fig_ram.update_layout(
            margin=dict(l=5, r=5, t=10, b=10),
            height=140,
            xaxis=dict(showgrid=False, showticklabels=False, title=None),
            yaxis=dict(range=[0, 100], showgrid=True, gridcolor="rgba(255,255,255,0.05)", title=None),
            paper_bgcolor=chart_bg,
            plot_bgcolor=chart_bg,
            template=chart_template
        )
        st.plotly_chart(fig_ram, use_container_width=True, config={'displayModeBar': False})

    with h3:
        st.markdown("<h6 style='color:#94a3b8; font-size:0.8rem; margin-bottom:4px;'>Disk Usage History</h6>", unsafe_allow_html=True)
        fig_disk = px.area(df_hist, x="time_label", y="disk_percent")
        fig_disk.update_traces(line_color="#ffbe0b", fillcolor="rgba(255, 190, 11, 0.15)")
        fig_disk.update_layout(
            margin=dict(l=5, r=5, t=10, b=10),
            height=140,
            xaxis=dict(showgrid=False, showticklabels=False, title=None),
            yaxis=dict(range=[0, 100], showgrid=True, gridcolor="rgba(255,255,255,0.05)", title=None),
            paper_bgcolor=chart_bg,
            plot_bgcolor=chart_bg,
            template=chart_template
        )
        st.plotly_chart(fig_disk, use_container_width=True, config={'displayModeBar': False})

    with h4:
        st.markdown("<h6 style='color:#94a3b8; font-size:0.8rem; margin-bottom:4px;'>Network Usage (Sent / Recv)</h6>", unsafe_allow_html=True)
        fig_net = go.Figure()
        # Scale to delta or megabytes
        df_hist["sent_mb"] = df_hist["bytes_sent"] / (1024 * 1024)
        df_hist["recv_mb"] = df_hist["bytes_recv"] / (1024 * 1024)
        fig_net.add_trace(go.Scatter(x=df_hist["time_label"], y=df_hist["sent_mb"], mode="lines", name="Sent", line=dict(color="#ef4444", width=2)))
        fig_net.add_trace(go.Scatter(x=df_hist["time_label"], y=df_hist["recv_mb"], mode="lines", name="Received", line=dict(color="#06d6a0", width=2)))
        fig_net.update_layout(
            margin=dict(l=5, r=5, t=10, b=10),
            height=140,
            showlegend=False,
            xaxis=dict(showgrid=False, showticklabels=False, title=None),
            yaxis=dict(showgrid=True, gridcolor="rgba(255,255,255,0.05)", title=None),
            paper_bgcolor=chart_bg,
            plot_bgcolor=chart_bg,
            template=chart_template
        )
        st.plotly_chart(fig_net, use_container_width=True, config={'displayModeBar': False})

    st.markdown("<div style='margin-bottom: 16px;'></div>", unsafe_allow_html=True)

    # --- ROW 3: 3 DATA PANELS ---
    g1, g2, g3 = st.columns([4, 4, 4])

    with g1:
        st.markdown("""
        <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 8px;">
            <h6 style="color: #f8fafc; font-size: 0.9rem; margin: 0;">⚡ Top Active Processes</h6>
            <span style="font-size: 0.72rem; color: #38bdf8;">View All →</span>
        </div>
        """, unsafe_allow_html=True)
        
        top_procs = all_processes
        if search_query:
            q = search_query.strip().lower()
            top_procs = [p for p in top_procs if q in p["name"].lower() or q in str(p["pid"])]
        top_procs = top_procs[:6]
        df_top = pd.DataFrame([{
            "Process": p["name"],
            "PID": p["pid"],
            "CPU (%)": f"{p['cpu_percent']:.1f}",
            "Memory (%)": f"{p['memory_percent']:.1f}"
        } for p in top_procs])
        st.dataframe(df_top, use_container_width=True, hide_index=True)

    with g2:
        st.markdown("""
        <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 8px;">
            <h6 style="color: #f8fafc; font-size: 0.9rem; margin: 0;">🌐 Active Network Connections</h6>
            <span style="font-size: 0.72rem; color: #38bdf8;">View All →</span>
        </div>
        """, unsafe_allow_html=True)

        view_conns = connections
        if search_query:
            q = search_query.strip().lower()
            view_conns = [
                c for c in view_conns
                if q in c["local_address"].lower()
                or q in c["remote_address"].lower()
                or q in c["process_name"].lower()
                or q in c["status"].lower()
            ]
        df_conns_view = pd.DataFrame([{
            "Local Address": c["local_address"],
            "Remote Address": c["remote_address"],
            "Status": c["status"]
        } for c in view_conns[:6]])
        st.dataframe(df_conns_view, use_container_width=True, hide_index=True)

    with g3:
        st.markdown("""
        <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 8px;">
            <h6 style="color: #f8fafc; font-size: 0.9rem; margin: 0;">⚠️ Suspicious Port Detection</h6>
            <span style="font-size: 0.72rem; color: #ef4444;">View All →</span>
        </div>
        """, unsafe_allow_html=True)

        view_suspicious = suspicious_ports
        if search_query:
            q = search_query.strip().lower()
            view_suspicious = [
                sp for sp in view_suspicious
                if q in str(sp["port"]) or q in sp["process"].lower() or q in sp["threat"].lower()
            ]
        if view_suspicious:
            df_sp = pd.DataFrame([{
                "Port": sp["port"],
                "Process": sp["process"],
                "Risk Level": sp["risk_level"]
            } for sp in view_suspicious[:6]])
            st.dataframe(df_sp, use_container_width=True, hide_index=True)
        else:
            st.markdown("""
            <div style="padding: 24px 16px; text-align: center; background: rgba(16, 185, 129, 0.08); border: 1px dashed rgba(16, 185, 129, 0.3); border-radius: 10px;">
                <div style="font-size: 24px; margin-bottom: 4px;">🛡️</div>
                <div style="color: #10b981; font-weight: 600; font-size: 0.85rem;">No Suspicious Ports Active</div>
                <div style="color: #94a3b8; font-size: 0.75rem; margin-top: 2px;">Known RAT/C2 ports (4444, 5555, 1337) clean</div>
            </div>
            """, unsafe_allow_html=True)

    st.markdown("<div style='margin-bottom: 16px;'></div>", unsafe_allow_html=True)

    # --- ROW 4: AI PREDICTION, RISK SCORE, SECURITY STATUS, EVENT TIMELINE ---
    r1, r2, r3, r4 = st.columns([3, 2, 3, 4])

    with r1:
        st.markdown("<h6 style='color:#94a3b8; font-size:0.8rem; margin-bottom:8px;'>AI Prediction</h6>", unsafe_allow_html=True)
        pred_safe = behavior["ai_prediction_safe"]
        pred_color = "#10b981" if pred_safe else "#ef4444"
        pred_title = "System is Safe" if pred_safe else "Threat Detected"
        pred_sub = "No RAT activity detected" if pred_safe else "Suspicious RAT patterns flagged"
        pred_icon = "🛡️" if pred_safe else "⚠️"
        
        st.markdown(f"""
        <div class="cyber-card" style="text-align: center; padding: 22px 14px; border-color: {pred_color}44;">
            <div style="font-size: 44px; margin-bottom: 8px;">{pred_icon}</div>
            <div style="font-size: 1.15rem; font-weight: 800; color: {pred_color}; margin-bottom: 4px;">{pred_title}</div>
            <div style="font-size: 0.75rem; color: #94a3b8;">{pred_sub}</div>
        </div>
        """, unsafe_allow_html=True)

    with r2:
        st.markdown("<h6 style='color:#94a3b8; font-size:0.8rem; margin-bottom:8px;'>Risk Score</h6>", unsafe_allow_html=True)
        r_score = behavior["risk_score"]
        gauge_color = "#10b981" if r_score < 25 else ("#f59e0b" if r_score < 60 else "#ef4444")
        
        fig_gauge = go.Figure(go.Pie(
            values=[r_score, 100 - r_score],
            hole=0.72,
            marker_colors=[gauge_color, "rgba(255,255,255,0.06)"],
            sort=False,
            direction="clockwise",
            hoverinfo="none",
            textinfo="none"
        ))
        fig_gauge.update_layout(
            showlegend=False,
            margin=dict(l=0, r=0, t=0, b=0),
            height=135,
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            annotations=[dict(
                text=f"<b>{r_score}%</b>",
                x=0.5, y=0.5,
                font_size=20,
                font_color=gauge_color,
                showarrow=False
            )]
        )
        st.plotly_chart(fig_gauge, use_container_width=True, config={'displayModeBar': False})

    with r3:
        st.markdown("<h6 style='color:#94a3b8; font-size:0.8rem; margin-bottom:8px;'>Security Status</h6>", unsafe_allow_html=True)
        sec = behavior["security_status"]
        
        def render_sec_item(title, is_active, details=""):
            badge_cls = "badge-high" if is_active else "badge-safe"
            icon = "🔴" if is_active else "🟢"
            if is_active and "Microphone" in title:
                badge_cls = "badge-medium"
                icon = "🟠"
            
            if is_active and details:
                text = f"Active: {details}"
            elif is_active:
                text = "Active Stream"
            else:
                text = "No activity"

            return f"""
            <div class="security-check-row">
                <span class="check-label">{icon} {title}</span>
                <span class="badge {badge_cls}">{text}</span>
            </div>
            """
        
        cam_info = ", ".join(sec.get("camera_apps", []))
        mic_info = ", ".join(sec.get("mic_apps", []))
        remote_info = ", ".join(sec.get("remote_reasons", []))
        if len(remote_info) > 22:
            remote_info = remote_info[:20] + "..."
            
        items_html = render_sec_item("Camera Detection", sec["camera_active"], cam_info)
        items_html += render_sec_item("Microphone Detection", sec["mic_active"], mic_info)
        items_html += render_sec_item("Screen Recording", sec["screen_recording"], "Capture Hook")
        items_html += render_sec_item("Remote Access", sec["remote_access"], remote_info)
        
        st.markdown(items_html, unsafe_allow_html=True)

    with r4:
        st.markdown("""
        <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 8px;">
            <h6 style="color: #94a3b8; font-size: 0.8rem; margin: 0;">🕒 Event Timeline</h6>
            <span style="font-size: 0.72rem; color: #38bdf8;">View All →</span>
        </div>
        """, unsafe_allow_html=True)
        
        recent_events = database.get_recent_events(limit=4)
        df_ev = pd.DataFrame([{
            "Time": ev["timestamp"][-8:],
            "Event": ev["description"][:36],
            "Severity": ev["severity"]
        } for ev in recent_events])
        st.dataframe(df_ev, use_container_width=True, hide_index=True)

    st.markdown("<div style='margin-bottom: 16px;'></div>", unsafe_allow_html=True)

    # --- ROW 5: AI SECURITY RECOMMENDATIONS ---
    st.markdown("<h6 style='color:#94a3b8; font-size:0.8rem; margin-bottom:8px;'>💡 AI Recommendations</h6>", unsafe_allow_html=True)
    rec1, rec2, rec3, rec4 = st.columns(4)

    with rec1:
        st.markdown("""
        <div class="rec-card">
            <div style="font-size: 1.3rem; margin-bottom: 4px;">🔄</div>
            <h5>Keep your system updated</h5>
            <p>Install latest OS security patches to close known kernel and socket vulnerabilities.</p>
        </div>
        """, unsafe_allow_html=True)

    with rec2:
        st.markdown("""
        <div class="rec-card">
            <div style="font-size: 1.3rem; margin-bottom: 4px;">✉️</div>
            <h5>Avoid unknown email attachments</h5>
            <p>Prevent dropper malware and macro-based RAT staging vectors from executing.</p>
        </div>
        """, unsafe_allow_html=True)

    with rec3:
        st.markdown("""
        <div class="rec-card">
            <div style="font-size: 1.3rem; margin-bottom: 4px;">🛡️</div>
            <h5>Monitor startup programs</h5>
            <p>Audit Windows Run registry keys regularly for persistent unauthorized binaries.</p>
        </div>
        """, unsafe_allow_html=True)

    with rec4:
        st.markdown("""
        <div class="rec-card">
            <div style="font-size: 1.3rem; margin-bottom: 4px;">🧱</div>
            <h5>Use a firewall for added protection</h5>
            <p>Enforce strict inbound and outbound port rules to isolate C2 communication channels.</p>
        </div>
        """, unsafe_allow_html=True)

# ==============================================================================
# PAGE 2: LIVE MONITOR
# ==============================================================================
elif page == "⚡ Live Monitor":
    st.markdown("### ⚡ Live System & Network Telemetry")
    st.caption("High-resolution real-time stream of core Windows performance hardware metrics.")
    
    col_sys1, col_sys2 = st.columns([1, 1])
    
    with col_sys1:
        st.markdown("#### Logical CPU Cores Distribution")
        per_core = metrics["per_cpu"]
        core_labels = [f"Core {i+1}" for i in range(len(per_core))]
        df_cores = pd.DataFrame({"Core": core_labels, "Usage (%)": per_core})
        
        fig_cores = px.bar(
            df_cores, x="Usage (%)", y="Core", orientation='h',
            color="Usage (%)",
            color_continuous_scale=["#00d2ff", "#ffbe0b", "#ff3366"],
            range_color=[0, 100]
        )
        fig_cores.update_layout(
            height=320,
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            font=dict(color="#94a3b8"),
            xaxis=dict(range=[0, 100], showgrid=True, gridcolor="rgba(255,255,255,0.08)")
        )
        st.plotly_chart(fig_cores, use_container_width=True)

    with col_sys2:
        st.markdown("#### Network Bandwidth I/O Stream")
        m1, m2 = st.columns(2)
        m1.metric("Upload Speed", f"{net_io['sent_speed_kbps']} KB/s", f"{net_io['sent_mb']} MB total")
        m2.metric("Download Speed", f"{net_io['recv_speed_kbps']} KB/s", f"{net_io['recv_mb']} MB total")
        
        st.markdown("#### System & Environment Status")
        st.markdown(f"""
        <div class="cyber-card">
            <p><b>Host Name:</b> {socket.gethostname()}</p>
            <p><b>Active User:</b> {logged_user['username']} ({logged_user['terminal']})</p>
            <p><b>System Boot Time:</b> {metrics['boot_time']}</p>
            <p><b>Total Running PIDs:</b> {metrics['total_processes']}</p>
        </div>
        """, unsafe_allow_html=True)

# ==============================================================================
# PAGE 3: PROCESS ANALYSIS
# ==============================================================================
elif page == "🔍 Process Analysis":
    st.markdown("### 🔍 Process Analysis & Hierarchy Tree")
    st.caption("Deep inspection of running executables, path verification, and parent-child relationships.")
    
    tab1, tab2 = st.tabs(["Active Process List & Risk", "Parent-Child Process Tree"])
    
    with tab1:
        filter_text = st.text_input("Filter by Process Name / PID", placeholder="e.g. python, explorer, svchost")
        procs_to_show = all_processes
        if filter_text:
            procs_to_show = [p for p in all_processes if filter_text.lower() in p["name"].lower() or filter_text in str(p["pid"])]
        
        df_p = pd.DataFrame([{
            "PID": p["pid"],
            "Name": p["name"],
            "CPU (%)": p["cpu_percent"],
            "Memory (%)": p["memory_percent"],
            "Risk Level": p.get("risk_level", "Low"),
            "User": p["user"],
            "Path": p["exe"]
        } for p in procs_to_show])
        st.dataframe(df_p, use_container_width=True)

        st.markdown("---")
        st.markdown("##### 🛑 Terminate Process")
        kill_col1, kill_col2 = st.columns([3, 1])
        with kill_col1:
            target_pid = st.number_input("Enter PID to Terminate", min_value=1, step=1)
        with kill_col2:
            st.markdown("<div style='margin-top: 28px;'></div>", unsafe_allow_html=True)
            if st.button("Kill Process", type="primary"):
                try:
                    target_proc = psutil.Process(int(target_pid))
                    p_name = target_proc.name()
                    target_proc.terminate()
                    st.success(f"Successfully terminated process {p_name} (PID: {target_pid})")
                    database.log_security_event(
                        event_type="Process Terminated",
                        description=f"User manually terminated process {p_name} (PID {target_pid})",
                        severity="Info",
                        process_name=p_name,
                        pid=target_pid
                    )
                except Exception as e:
                    st.error(f"Failed to terminate PID {target_pid}: {str(e)}")

    with tab2:
        st.markdown("##### Parent-Child Process Relationship Table")
        relationships = system_monitor.get_parent_child_relationships(limit=50)
        df_rel = pd.DataFrame(relationships)
        st.dataframe(df_rel, use_container_width=True)

# ==============================================================================
# PAGE 4: NETWORK MONITOR
# ==============================================================================
elif page == "🌐 Network Monitor":
    st.markdown("### 🌐 Network Socket & Port Inspection")
    st.caption("Active TCP/UDP sockets, remote endpoint telemetry, and suspicious port matches.")

    net_col1, net_col2 = st.columns([2, 1])
    
    with net_col1:
        st.markdown("#### Active Network Sockets")
        df_net_all = pd.DataFrame([{
            "PID": c["pid"],
            "Process": c["process_name"],
            "Protocol": c["protocol"],
            "Local Address": c["local_address"],
            "Remote Address": c["remote_address"],
            "Status": c["status"],
            "Risk": c["risk_level"]
        } for c in connections])
        st.dataframe(df_net_all, use_container_width=True)

    with net_col2:
        st.markdown("#### Protocol Distribution")
        tcp_count = sum(1 for c in connections if c["protocol"] == "TCP")
        udp_count = sum(1 for c in connections if c["protocol"] == "UDP")
        
        fig_proto = px.pie(
            names=["TCP", "UDP"],
            values=[tcp_count, udp_count],
            color=["TCP", "UDP"],
            color_discrete_map={"TCP": "#00d2ff", "UDP": "#b5179e"},
            hole=0.5
        )
        fig_proto.update_layout(
            height=280,
            margin=dict(l=0, r=0, t=20, b=0),
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)"
        )
        st.plotly_chart(fig_proto, use_container_width=True)

    st.markdown("#### 🚨 Suspicious Ports Identified")
    if suspicious_ports:
        df_sp_full = pd.DataFrame(suspicious_ports)
        st.dataframe(df_sp_full, use_container_width=True)
    else:
        st.success("No active sockets matching known RAT ports or reverse shells.")

# ==============================================================================
# PAGE 5: SECURITY TOOLS & BEHAVIOR MONITORING
# ==============================================================================
elif page == "🛡️ Security Tools":
    st.markdown("### 🛡️ Cyber Security Tools & RAT Behavior Engine")
    st.caption("Inspect Windows startup persistence, suspicious process directories, and test threat detection.")

    t1, t2 = st.tabs(["Startup Persistence Audit", "🧪 Attack Simulation / Test RAT"])

    with t1:
        st.markdown("#### Windows Startup Registry Programs (HKCU/HKLM Run Keys)")
        startup_items = system_monitor.get_startup_programs()
        if startup_items:
            df_start = pd.DataFrame(startup_items)
            st.dataframe(df_start, use_container_width=True)
        else:
            st.info("No startup programs detected or running in non-elevated mode.")

    with t2:
        st.markdown("#### 🧪 Test Threat Detection & Phone-Style Privacy Indicators")
        st.write("Safely test the AI RAT Detection system's real-time alert generation, Risk Scoring, and smartphone-style indicator lights.")
        
        st.markdown("##### 📱 Phone-Style Privacy Indicators Simulation")
        p_col1, p_col2, p_col3, p_col4 = st.columns(4)
        
        with p_col1:
            cam_btn_label = "🟢 Disarm Camera" if st.session_state.simulated_camera_active else "🟢 Simulate Camera (Green Dot)"
            if st.button(cam_btn_label, use_container_width=True):
                st.session_state.simulated_camera_active = not st.session_state.simulated_camera_active
                if st.session_state.simulated_camera_active:
                    database.log_security_event(
                        event_type="Camera Injected",
                        description="Simulated unauthorized Camera access by simulated_camera_feed.exe",
                        severity="High",
                        process_name="simulated_camera_feed.exe",
                        pid=4102,
                        details="Webcam capture initiated"
                    )
                st.rerun()

        with p_col2:
            mic_btn_label = "🟠 Disarm Microphone" if st.session_state.simulated_mic_active else "🟠 Simulate Mic (Orange Dot)"
            if st.button(mic_btn_label, use_container_width=True):
                st.session_state.simulated_mic_active = not st.session_state.simulated_mic_active
                if st.session_state.simulated_mic_active:
                    database.log_security_event(
                        event_type="Microphone Injected",
                        description="Simulated unauthorized Microphone recording by simulated_audio_listener.exe",
                        severity="Medium",
                        process_name="simulated_audio_listener.exe",
                        pid=4103,
                        details="Microphone audio stream initiated"
                    )
                st.rerun()

        with p_col3:
            rem_btn_label = "🔴 Disarm Remote" if st.session_state.simulated_remote_active else "🔴 Simulate Remote Desktop"
            if st.button(rem_btn_label, use_container_width=True):
                st.session_state.simulated_remote_active = not st.session_state.simulated_remote_active
                if st.session_state.simulated_remote_active:
                    database.log_security_event(
                        event_type="Remote Access Injected",
                        description="Simulated active AnyDesk / RDP Remote Control Session",
                        severity="Critical",
                        process_name="AnyDesk.exe",
                        pid=4104,
                        details="Remote desktop terminal control established"
                    )
                st.rerun()

        with p_col4:
            if st.button("🧹 Reset All Privacy Sims", use_container_width=True):
                st.session_state.simulated_camera_active = False
                st.session_state.simulated_mic_active = False
                st.session_state.simulated_remote_active = False
                st.rerun()

        st.markdown("---")
        st.markdown("##### 🚨 Network RAT Attack Simulation")
        sim_col1, sim_col2 = st.columns(2)
        with sim_col1:
            if not st.session_state.simulated_rat_active:
                if st.button("🚨 Simulate Metasploit Reverse Shell (Port 4444)", type="primary"):
                    st.session_state.simulated_rat_active = True
                    database.log_security_event(
                        event_type="Threat Injected",
                        description="Simulated Metasploit Reverse Shell on Port 4444",
                        severity="High",
                        process_name="svchost_updater.exe",
                        pid=3392,
                        details="Remote C2 connection simulated"
                    )
                    st.rerun()
            else:
                st.warning("⚠️ Network attack simulation is active! Check Dashboard to inspect.")
                if st.button("✅ Disarm RAT Simulation"):
                    st.session_state.simulated_rat_active = False
                    st.rerun()

# ==============================================================================
# PAGE 6: EVENT LOGS
# ==============================================================================
elif page == "📜 Event Logs":
    st.markdown("### 📜 Security Event Audit Trail")
    st.caption("Persistent SQLite security audit records and threat incident history.")

    filter_sev = st.selectbox("Filter by Severity", ["All", "Critical", "High", "Medium", "Warning", "Info"])
    events = database.get_recent_events(limit=50, severity=filter_sev)
    
    if events:
        df_events = pd.DataFrame([{
            "ID": ev["id"],
            "Timestamp": ev["timestamp"],
            "Event Type": ev["event_type"],
            "Severity": ev["severity"],
            "Process": ev["process_name"],
            "PID": ev["pid"],
            "Description": ev["description"],
            "Details": ev["details"]
        } for ev in events])
        st.dataframe(df_events, use_container_width=True)
    else:
        st.info("No events found matching criteria.")

# ==============================================================================
# PAGE 7: REPORTS & EXPORTS
# ==============================================================================
elif page == "📑 Reports":
    st.markdown("### 📑 Security Reports & Data Export")
    st.caption("Generate downloadable PDF forensic summaries and CSV data snapshots.")

    rep1, rep2 = st.columns(2)

    with rep1:
        st.markdown("#### 📄 Forensic PDF Audit Report")
        st.write("Generate a printable, executive-ready cyber security audit report containing system health, active threats, and audit logs.")
        
        recent_evs = database.get_recent_events(limit=20)
        pdf_data = report_generator.generate_pdf_report(
            system_metrics=metrics,
            behavior_analysis=behavior,
            events=recent_evs,
            suspicious_ports=suspicious_ports,
            logged_user=logged_user
        )

        st.download_button(
            label="⬇️ Download PDF Security Report",
            data=pdf_data,
            file_name=f"Security_Report_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf",
            mime="application/pdf",
            type="primary"
        )

    with rep2:
        st.markdown("#### 📊 CSV Data Snapshots")
        st.write("Export raw process and network telemetry for SIEM ingestion or offline spreadsheet analysis.")
        
        csv_procs = report_generator.export_processes_csv(all_processes)
        st.download_button(
            label="⬇️ Export Running Processes (CSV)",
            data=csv_procs,
            file_name=f"Processes_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
            mime="text/csv"
        )

        csv_conns = report_generator.export_connections_csv(connections)
        st.download_button(
            label="⬇️ Export Active Sockets (CSV)",
            data=csv_conns,
            file_name=f"Network_Sockets_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
            mime="text/csv"
        )

# ==============================================================================
# PAGE 8: SETTINGS
# ==============================================================================
elif page == "⚙️ Settings":
    st.markdown("### ⚙️ System Settings & Customization")
    
    st.markdown("#### 🎨 Theme Selection")
    theme_choice = st.radio(
        "Choose Dashboard Style",
        ["Neon Cyberpunk (Reference Photo 2)", "Crimson Red / Blood Cyber (Reference Photo 1)"],
        index=0 if st.session_state.theme == "neon" else 1
    )
    new_theme = "neon" if "Neon" in theme_choice else "crimson"
    if new_theme != st.session_state.theme:
        st.session_state.theme = new_theme
        st.rerun()

    st.markdown("#### ⏱️ Auto Refresh Cadence")
    ref_choice = st.select_slider(
        "Select Polling Interval (Seconds)",
        options=[1, 2, 5, 10, 15],
        value=st.session_state.refresh_rate
    )
    if ref_choice != st.session_state.refresh_rate:
        st.session_state.refresh_rate = ref_choice
        st.success(f"Refresh interval set to {ref_choice} seconds.")

    st.markdown("#### 🛡️ Database Status")
    st.write(f"Database File: `{config.DB_PATH}`")

# Automatic Client-Side Refresh Handling
if auto_refresh and st.session_state.refresh_rate > 0:
    # Use JavaScript setTimeout in component for seamless, non-flicker reload
    refresh_ms = st.session_state.refresh_rate * 1000
    st.components.v1.html(
        f"""
        <script>
            setTimeout(function() {{
                window.parent.postMessage({{type: 'streamlit:rerun'}}, '*');
            }}, {refresh_ms});
        </script>
        """,
        height=0
    )
