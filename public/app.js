(() => {
  const REFRESH_OPTIONS = [1, 2, 5, 10, 15];
  const MAX_HISTORY = 20;

  const state = {
    page: "dashboard",
    theme: "neon",
    refreshSeconds: 5,
    autoRefresh: true,
    timerId: null,
    search: "",
    procFilter: "",
    severityFilter: "All",
    sims: { rat: false, camera: false, mic: false, remote: false },
    deviceSelection: "auto",
    activeAgentId: "",
    availableAgents: [],
    battery: { supported: false, level: null, charging: null },
    requestSeq: 0,
    killedPids: new Set(),
    events: [],
    eventsSeeded: false,
    history: { labels: [], cpu: [], ram: [], disk: [], up: [], down: [] },
    lastSnapshot: null,
    charts: {}
  };

  const esc = (v) =>
    String(v ?? "").replace(/[&<>"']/g, (ch) => ({
      "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"
    }[ch]));

  const badgeClass = (sev) => {
    const s = String(sev || "Low").toLowerCase();
    if (s === "critical" || s === "high") return "badge-high";
    if (s === "medium" || s === "warning") return "badge-medium";
    if (s === "safe" || s === "optimal") return "badge-safe";
    return "badge-info";
  };

  const fmtNum = (v, d = 1) => {
    const n = Number(v);
    return Number.isFinite(n) ? n.toFixed(d) : (0).toFixed(d);
  };

  const pad = (n) => String(n).padStart(2, "0");
  const nowStamp = () => {
    const d = new Date();
    return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())} ${pad(d.getHours())}:${pad(d.getMinutes())}:${pad(d.getSeconds())}`;
  };

  function detectBrowserHardware() {
    const ua = navigator.userAgent || "";
    const isAndroid = /Android/i.test(ua);
    const isIOS = /iPhone|iPad|iPod/i.test(ua);
    const isMac = /Macintosh|Mac OS X/i.test(ua) && !isIOS;
    const isWin = /Windows/i.test(ua);
    const isLinux = /Linux/i.test(ua) && !isAndroid;

    let osName = "Unknown OS";
    if (isAndroid) osName = "Android";
    else if (isIOS) osName = "iOS";
    else if (isWin) osName = "Windows";
    else if (isMac) osName = "macOS";
    else if (isLinux) osName = "Linux";

    let deviceType = "Desktop / Laptop";
    if (/Mobi|iPhone|Android.*Mobile/i.test(ua)) deviceType = "Mobile Phone";
    else if (/iPad|Tablet|Android(?!.*Mobile)/i.test(ua)) deviceType = "Tablet";

    const conn = navigator.connection || navigator.mozConnection || navigator.webkitConnection;
    return {
      osName,
      deviceType,
      cores: Math.max(1, Math.min(128, Number(navigator.hardwareConcurrency) || 12)),
      ramGb: Number(navigator.deviceMemory) || null,
      screen: `${window.screen.width} × ${window.screen.height} (@${window.devicePixelRatio || 1}x)`,
      online: navigator.onLine ? "Online" : "Offline",
      networkType: conn ? (conn.effectiveType || conn.type || "Unknown").toUpperCase() : "N/A",
      downlink: conn && Number.isFinite(conn.downlink) ? `${conn.downlink} Mbps` : "N/A",
      rtt: conn && Number.isFinite(conn.rtt) ? `${conn.rtt} ms` : "N/A"
    };
  }

  function initBatteryWatcher() {
    if (typeof navigator.getBattery !== "function") return;
    navigator.getBattery().then((bat) => {
      const update = () => {
        state.battery = {
          supported: true,
          level: Math.round(bat.level * 100),
          charging: bat.charging
        };
        render();
      };
      update();
      bat.addEventListener("levelchange", update);
      bat.addEventListener("chargingchange", update);
    }).catch(() => {});
  }

  function simQueryString(includeDevice = false) {
    const p = new URLSearchParams();
    for (const [k, v] of Object.entries(state.sims)) {
      if (v) p.set(k, "1");
    }
    if (includeDevice) {
      if (state.activeAgentId) {
        p.set("agent", state.activeAgentId);
      } else {
        const hw = detectBrowserHardware();
        p.set("device", state.deviceSelection);
        if (state.deviceSelection === "auto") {
          p.set("cores", String(hw.cores));
          p.set("os", hw.osName);
          if (hw.ramGb) p.set("ram", String(hw.ramGb));
        }
      }
    }
    const str = p.toString();
    return str ? `?${str}` : "";
  }

  function addEvent(event_type, severity, process_name, pid, description, details = "") {
    state.events.unshift({
      timestamp: nowStamp(),
      event_type,
      severity,
      process_name,
      pid: pid ?? "-",
      description,
      details
    });
    if (state.events.length > 80) state.events.length = 80;
  }

  // Clock
  function updateClock() {
    const d = new Date();
    const months = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
    const days = ["Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"];
    document.getElementById("clockDate").textContent = `${pad(d.getDate())} ${months[d.getMonth()]} ${d.getFullYear()}`;
    document.getElementById("clockTime").textContent = `${d.toTimeString().slice(0, 8)} ${days[d.getDay()]}`;
  }

  // Chart init
  function initCharts() {
    if (typeof Chart === "undefined") return;
    const sparkOpts = (maxY) => ({
      responsive: true,
      maintainAspectRatio: false,
      animation: { duration: 250 },
      plugins: { legend: { display: false }, tooltip: { mode: "index", intersect: false } },
      scales: {
        x: { display: false },
        y: {
          min: 0,
          ...(maxY ? { max: maxY } : {}),
          grid: { color: "rgba(255,255,255,0.06)" },
          ticks: { color: "#64748b", font: { size: 10 }, maxTicksLimit: 4 }
        }
      },
      elements: { point: { radius: 0 }, line: { tension: 0.35, borderWidth: 2 } }
    });

    state.charts.cpu = new Chart(document.getElementById("chartCpu"), {
      type: "line",
      data: { labels: [], datasets: [{ data: [], borderColor: "#00d2ff", backgroundColor: "rgba(0,210,255,0.16)", fill: true }] },
      options: sparkOpts(100)
    });
    state.charts.ram = new Chart(document.getElementById("chartRam"), {
      type: "line",
      data: { labels: [], datasets: [{ data: [], borderColor: "#d946ef", backgroundColor: "rgba(217,70,239,0.16)", fill: true }] },
      options: sparkOpts(100)
    });
    state.charts.disk = new Chart(document.getElementById("chartDisk"), {
      type: "line",
      data: { labels: [], datasets: [{ data: [], borderColor: "#ffbe0b", backgroundColor: "rgba(255,190,11,0.16)", fill: true }] },
      options: sparkOpts(100)
    });
    state.charts.net = new Chart(document.getElementById("chartNet"), {
      type: "line",
      data: {
        labels: [],
        datasets: [
          { label: "Up", data: [], borderColor: "#ef4444", backgroundColor: "rgba(239,68,68,0.1)", fill: false },
          { label: "Down", data: [], borderColor: "#10b981", backgroundColor: "rgba(16,185,129,0.1)", fill: false }
        ]
      },
      options: sparkOpts(null)
    });

    state.charts.risk = new Chart(document.getElementById("chartRisk"), {
      type: "doughnut",
      data: {
        datasets: [{ data: [5, 95], backgroundColor: ["#10b981", "rgba(255,255,255,0.08)"], borderWidth: 0 }]
      },
      options: { responsive: true, maintainAspectRatio: true, cutout: "76%", plugins: { legend: { display: false }, tooltip: { enabled: false } } }
    });

    state.charts.cores = new Chart(document.getElementById("chartCores"), {
      type: "bar",
      data: { labels: [], datasets: [{ label: "Usage %", data: [], backgroundColor: "#00d2ff", borderRadius: 6 }] },
      options: {
        indexAxis: "y",
        responsive: true,
        maintainAspectRatio: false,
        scales: {
          x: { min: 0, max: 100, grid: { color: "rgba(255,255,255,0.07)" }, ticks: { color: "#94a3b8" } },
          y: { grid: { display: false }, ticks: { color: "#cbd5e1" } }
        },
        plugins: { legend: { display: false } }
      }
    });

    state.charts.proto = new Chart(document.getElementById("chartProto"), {
      type: "doughnut",
      data: {
        labels: ["TCP", "UDP"],
        datasets: [{ data: [1, 1], backgroundColor: ["#00d2ff", "#d946ef"], borderWidth: 0 }]
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        cutout: "58%",
        plugins: { legend: { position: "bottom", labels: { color: "#cbd5e1" } } }
      }
    });
  }

  function pushHistory(m) {
    const h = state.history;
    if (h.labels.length === 0) {
      // Seed a few baseline points so charts look rich immediately
      for (let i = 6; i >= 1; i--) {
        h.labels.push("");
        h.cpu.push(Math.max(4, +(m.cpu_percent + (Math.random() - 0.5) * 8).toFixed(1)));
        h.ram.push(Math.max(20, +(m.ram_percent + (Math.random() - 0.5) * 2).toFixed(1)));
        h.disk.push(m.disk_percent);
        h.up.push(Math.max(5, +(m.sent_speed_kbps + (Math.random() - 0.5) * 18).toFixed(1)));
        h.down.push(Math.max(15, +(m.recv_speed_kbps + (Math.random() - 0.5) * 30).toFixed(1)));
      }
    }
    h.labels.push(m.time_label);
    h.cpu.push(m.cpu_percent);
    h.ram.push(m.ram_percent);
    h.disk.push(m.disk_percent);
    h.up.push(m.sent_speed_kbps);
    h.down.push(m.recv_speed_kbps);
    while (h.labels.length > MAX_HISTORY) {
      h.labels.shift(); h.cpu.shift(); h.ram.shift(); h.disk.shift(); h.up.shift(); h.down.shift();
    }
  }

  function renderSuspiciousBlock(ports) {
    if (!ports.length) {
      return `
        <div class="clean-box">
          <div style="font-size:22px;">🛡️</div>
          <div class="title">No Suspicious Ports Active</div>
          <div class="sub">Known RAT/C2 ports (4444, 5555, 1337) clean</div>
        </div>`;
    }
    return `
      <div class="table-wrap">
        <table>
          <thead><tr><th>Port</th><th>Process</th><th>Threat Signature</th><th>Risk</th></tr></thead>
          <tbody>
            ${ports.map((sp) => `
              <tr>
                <td><strong>${esc(sp.port)}</strong></td>
                <td>${esc(sp.process)}</td>
                <td>${esc(sp.threat)}</td>
                <td><span class="badge ${badgeClass(sp.risk_level)}">${esc(sp.risk_level)}</span></td>
              </tr>`).join("")}
          </tbody>
        </table>
      </div>`;
  }

  function render() {
    const snap = state.lastSnapshot;
    if (!snap) return;

    const { metrics, behavior, suspicious_ports, parent_child, startup_items, hostname, logged_user } = snap;
    const processes = snap.processes.filter((p) => !state.killedPids.has(p.pid));
    const connections = snap.connections;
    const q = state.search.trim().toLowerCase();

    // Header Engine status
    const engineDot = document.getElementById("engineDot");
    const engineText = document.getElementById("engineStatusText");
    engineDot.className = `status-dot ${behavior.ai_prediction_safe ? "safe" : "danger"}`;
    engineText.textContent = behavior.ai_prediction_safe ? "AI Engine Active" : "Threat Alert Active";
    document.getElementById("refreshMetaText").textContent = state.autoRefresh
      ? `Auto Refresh: ${state.refreshSeconds}s`
      : "Auto Refresh: Paused";

    // Privacy Dynamic Island
    const sec = behavior.security_status;
    const pill = document.getElementById("privacyPill");
    if (sec.camera_active && sec.mic_active) {
      pill.className = "privacy-pill privacy-cam";
      pill.innerHTML = `<span class="dot dot-green"></span>📹<span class="dot dot-amber"></span><span>CAM + MIC</span>`;
    } else if (sec.camera_active) {
      pill.className = "privacy-pill privacy-cam";
      pill.innerHTML = `<span class="dot dot-green"></span><span>📹 CAM: ${esc((sec.camera_apps[0] || "App").slice(0, 12))}</span>`;
    } else if (sec.mic_active) {
      pill.className = "privacy-pill privacy-mic";
      pill.innerHTML = `<span class="dot dot-amber"></span><span>🎙️ MIC: ${esc((sec.mic_apps[0] || "App").slice(0, 12))}</span>`;
    } else if (sec.remote_access) {
      pill.className = "privacy-pill privacy-remote";
      pill.innerHTML = `<span class="dot dot-red"></span><span>⚠️ REMOTE ACTIVE</span>`;
    } else {
      pill.className = "privacy-pill privacy-idle";
      pill.innerHTML = `<span>🛡️</span><span>Privacy Secure</span>`;
    }

    // KPI Cards
    document.getElementById("kpiCpu").textContent = `${fmtNum(metrics.cpu_percent, 1)}%`;
    document.getElementById("kpiCpuSub").textContent = `${(metrics.per_cpu || []).length} Cores Monitored`;
    document.getElementById("kpiRam").textContent = `${fmtNum(metrics.ram_percent, 1)}%`;
    document.getElementById("kpiRamSub").textContent = `${metrics.ram_used_gb} GB / ${metrics.ram_total_gb} GB`;
    document.getElementById("kpiDisk").textContent = `${fmtNum(metrics.disk_percent, 1)}%`;
    document.getElementById("kpiDiskSub").textContent = `${metrics.disk_used_gb} GB / ${metrics.disk_total_gb} GB`;
    document.getElementById("kpiProcs").textContent = Math.max(0, Number(metrics.total_processes || 0) - state.killedPids.size);

    // Charts
    if (state.charts.cpu) {
      const h = state.history;
      state.charts.cpu.data.labels = h.labels;
      state.charts.cpu.data.datasets[0].data = h.cpu;
      state.charts.cpu.update();

      state.charts.ram.data.labels = h.labels;
      state.charts.ram.data.datasets[0].data = h.ram;
      state.charts.ram.update();

      state.charts.disk.data.labels = h.labels;
      state.charts.disk.data.datasets[0].data = h.disk;
      state.charts.disk.update();

      state.charts.net.data.labels = h.labels;
      state.charts.net.data.datasets[0].data = h.up;
      state.charts.net.data.datasets[1].data = h.down;
      state.charts.net.update();

      const rs = behavior.risk_score;
      const gColor = rs < 25 ? "#10b981" : rs < 60 ? "#f59e0b" : "#ef4444";
      state.charts.risk.data.datasets[0].data = [rs, 100 - rs];
      state.charts.risk.data.datasets[0].backgroundColor = [gColor, "rgba(255,255,255,0.08)"];
      state.charts.risk.update();

      const coresCanvas = document.getElementById("chartCores");
      const coresBox = coresCanvas?.parentElement;
      if (coresBox) {
        coresBox.style.height = `${Math.max(260, metrics.per_cpu.length * 28)}px`;
      }
      state.charts.cores.data.labels = metrics.per_cpu.map((_, i) => `Core ${i + 1}`);
      state.charts.cores.data.datasets[0].data = metrics.per_cpu;
      state.charts.cores.data.datasets[0].backgroundColor = metrics.per_cpu.map((v) =>
        v > 75 ? "#ef4444" : v > 45 ? "#ffbe0b" : "#00d2ff"
      );
      state.charts.cores.update();

      const tcp = connections.filter((c) => c.protocol === "TCP").length;
      const udp = connections.filter((c) => c.protocol === "UDP").length;
      state.charts.proto.data.datasets[0].data = [tcp, udp];
      state.charts.proto.update();
    }

    // Filtered dashboard panels
    const dashProcs = q
      ? processes.filter((p) => p.name.toLowerCase().includes(q) || String(p.pid).includes(q))
      : processes;
    document.getElementById("dashProcsBody").innerHTML = dashProcs.slice(0, 6).map((p) => `
      <tr>
        <td>${esc(p.name)}</td>
        <td>${esc(p.pid)}</td>
        <td>${fmtNum(p.cpu_percent, 1)}</td>
        <td>${fmtNum(p.memory_percent, 1)}</td>
      </tr>`).join("") || `<tr><td colspan="4" class="muted">No matching processes</td></tr>`;

    const dashConns = q
      ? connections.filter((c) =>
          c.local_address.toLowerCase().includes(q) ||
          c.remote_address.toLowerCase().includes(q) ||
          c.process_name.toLowerCase().includes(q) ||
          c.status.toLowerCase().includes(q))
      : connections;
    document.getElementById("dashConnsBody").innerHTML = dashConns.slice(0, 6).map((c) => `
      <tr>
        <td>${esc(c.local_address)}</td>
        <td>${esc(c.remote_address)}</td>
        <td>${esc(c.status)}</td>
      </tr>`).join("") || `<tr><td colspan="3" class="muted">No matching sockets</td></tr>`;

    const dashPorts = q
      ? suspicious_ports.filter((sp) =>
          String(sp.port).includes(q) || sp.process.toLowerCase().includes(q) || sp.threat.toLowerCase().includes(q))
      : suspicious_ports;
    document.getElementById("dashSuspiciousWrap").innerHTML = renderSuspiciousBlock(dashPorts.slice(0, 4));

    // AI Shield & Risk Score
    const shieldCard = document.getElementById("aiShieldCard");
    const shieldIcon = document.getElementById("aiShieldIcon");
    const shieldTitle = document.getElementById("aiShieldTitle");
    const shieldSub = document.getElementById("aiShieldSub");
    const safe = behavior.ai_prediction_safe;
    shieldCard.className = `card shield-card ${safe ? "safe" : "danger"}`;
    shieldIcon.textContent = safe ? "🛡️" : "⚠️";
    shieldTitle.textContent = safe ? "System is Safe" : "Threat Detected";
    shieldTitle.className = `shield-title ${safe ? "safe" : "danger"}`;
    shieldSub.textContent = behavior.ai_prediction_text;

    const rLabel = document.getElementById("riskScoreLabel");
    rLabel.textContent = `${behavior.risk_score}%`;
    rLabel.className = `gauge-label ${behavior.risk_score < 25 ? "safe" : behavior.risk_score < 60 ? "warn" : "danger"}`;
    document.getElementById("threatLevelLabel").textContent = behavior.threat_level;

    // Security Checklist
    const checkRow = (label, active, detail, isMic = false) => {
      const cls = active ? (isMic ? "badge-medium" : "badge-high") : "badge-safe";
      const icon = active ? (isMic ? "🟠" : "🔴") : "🟢";
      const text = active ? (detail ? `Active: ${detail}` : "Active") : "No activity";
      return `<div class="check-row"><span>${icon} ${esc(label)}</span><span class="badge ${cls}">${esc(text.slice(0, 22))}</span></div>`;
    };
    document.getElementById("securityChecklist").innerHTML = [
      checkRow("Camera Detection", sec.camera_active, sec.camera_apps.join(", ")),
      checkRow("Microphone Detection", sec.mic_active, sec.mic_apps.join(", "), true),
      checkRow("Screen Recording", sec.screen_recording, "Capture Hook"),
      checkRow("Remote Access", sec.remote_access, sec.remote_reasons.join(", "))
    ].join("");

    // Dashboard Event Timeline
    document.getElementById("dashEventsBody").innerHTML = state.events.slice(0, 4).map((ev) => `
      <tr>
        <td>${esc(ev.timestamp.slice(-8))}</td>
        <td title="${esc(ev.description)}">${esc(ev.description.slice(0, 28))}</td>
        <td><span class="badge ${badgeClass(ev.severity)}">${esc(ev.severity)}</span></td>
      </tr>`).join("");

    // Live Monitor Page
    document.getElementById("liveUpSpeed").textContent = `${metrics.sent_speed_kbps} KB/s`;
    document.getElementById("liveUpTotal").textContent = `${metrics.sent_mb} MB total`;
    document.getElementById("liveDownSpeed").textContent = `${metrics.recv_speed_kbps} KB/s`;
    document.getElementById("liveDownTotal").textContent = `${metrics.recv_mb} MB total`;
    const isLiveAgent = snap.mode === "live-agent";
    const chip = document.getElementById("deviceModeChip");
    if (chip) {
      chip.className = `device-mode-chip ${isLiveAgent ? "live" : ""}`;
      chip.textContent = isLiveAgent
        ? `● Live Agent: ${snap.hostname}`
        : `Profile: ${snap.os_label || snap.device_profile || "Cloud"}`;
    }
    document.getElementById("envInfoList").innerHTML = `
      <dt>Host Name</dt><dd>${esc(hostname)}</dd>
      <dt>Operating System</dt><dd>${esc(snap.os_label || "Unknown")}</dd>
      <dt>Active User</dt><dd>${esc(logged_user.username)} (${esc(logged_user.terminal)})</dd>
      <dt>System Boot</dt><dd>${esc(metrics.boot_time)}</dd>
      <dt>Running PIDs</dt><dd>${metrics.total_processes - state.killedPids.size}</dd>
      <dt>Telemetry Source</dt><dd>${isLiveAgent ? "Live Remote Agent (psutil)" : "Browser API + Cloud Profile"}</dd>
    `;

    const hw = detectBrowserHardware();
    const batteryText = state.battery.supported
      ? `${state.battery.level}% ${state.battery.charging ? "(Charging)" : "(Discharging)"}`
      : "Not exposed by browser";
    document.getElementById("browserDeviceList").innerHTML = `
      <dt>Device Type</dt><dd>${esc(hw.deviceType)}</dd>
      <dt>Detected OS</dt><dd>${esc(hw.osName)}</dd>
      <dt>CPU Cores</dt><dd>${hw.cores} logical cores</dd>
      <dt>Approx RAM</dt><dd>${hw.ramGb ? `${hw.ramGb} GB` : "Not exposed by browser"}</dd>
      <dt>Battery</dt><dd>${esc(batteryText)}</dd>
      <dt>Network</dt><dd>${esc(hw.online)} · ${esc(hw.networkType)} (${esc(hw.downlink)}, RTT ${esc(hw.rtt)})</dd>
      <dt>Screen</dt><dd>${esc(hw.screen)}</dd>
    `;

    // Full Process Page
    const pf = state.procFilter.trim().toLowerCase();
    const fullProcs = pf
      ? processes.filter((p) => p.name.toLowerCase().includes(pf) || String(p.pid).includes(pf))
      : processes;
    document.getElementById("fullProcsBody").innerHTML = fullProcs.map((p) => `
      <tr>
        <td>${esc(p.pid)}</td>
        <td><strong>${esc(p.name)}</strong></td>
        <td>${fmtNum(p.cpu_percent, 1)}</td>
        <td>${fmtNum(p.memory_percent, 2)}</td>
        <td><span class="badge ${badgeClass(p.risk_level)}">${esc(p.risk_level || "Low")}</span></td>
        <td>${esc(p.user)}</td>
        <td title="${esc(p.exe)}">${esc(p.exe)}</td>
      </tr>`).join("");

    document.getElementById("parentChildBody").innerHTML = parent_child.map((r) => `
      <tr>
        <td>${esc(r.parent_name)}</td>
        <td>${esc(r.ppid)}</td>
        <td>→</td>
        <td><strong>${esc(r.child_name)}</strong></td>
        <td>${esc(r.pid)}</td>
      </tr>`).join("");

    // Full Network Page
    document.getElementById("fullConnsBody").innerHTML = connections.map((c) => `
      <tr>
        <td>${esc(c.pid)}</td>
        <td>${esc(c.process_name)}</td>
        <td>${esc(c.protocol)}</td>
        <td>${esc(c.local_address)}</td>
        <td>${esc(c.remote_address)}</td>
        <td>${esc(c.status)}</td>
        <td><span class="badge ${badgeClass(c.risk_level)}">${esc(c.risk_level)}</span></td>
      </tr>`).join("");
    document.getElementById("fullSuspiciousWrap").innerHTML = renderSuspiciousBlock(suspicious_ports);

    // Startup Audit
    document.getElementById("startupBody").innerHTML = startup_items.map((item) => `
      <tr>
        <td><strong>${esc(item.name)}</strong></td>
        <td title="${esc(item.path)}">${esc(item.path)}</td>
        <td>${esc(item.source)}</td>
      </tr>`).join("");

    // Simulation Buttons State
    const camBtn = document.getElementById("simCamBtn");
    camBtn.classList.toggle("armed", state.sims.camera);
    camBtn.textContent = state.sims.camera ? "🟢 Disarm Camera" : "🟢 Simulate Camera";

    const micBtn = document.getElementById("simMicBtn");
    micBtn.classList.toggle("armed", state.sims.mic);
    micBtn.textContent = state.sims.mic ? "🟠 Disarm Microphone" : "🟠 Simulate Mic";

    const remBtn = document.getElementById("simRemoteBtn");
    remBtn.classList.toggle("armed", state.sims.remote);
    remBtn.textContent = state.sims.remote ? "🔴 Disarm Remote" : "🔴 Simulate Remote Desktop";

    const ratBtn = document.getElementById("simRatBtn");
    const ratStatus = document.getElementById("simRatStatus");
    ratBtn.textContent = state.sims.rat ? "✅ Disarm RAT Simulation" : "🚨 Simulate Metasploit Reverse Shell (Port 4444)";
    ratStatus.textContent = state.sims.rat ? "⚠️ Active: Port 4444 Reverse Shell Injected" : "Simulation Inactive";
    ratStatus.className = `sim-status ${state.sims.rat ? "armed" : ""}`;

    // Active Alerts
    const alertsWrap = document.getElementById("activeAlertsWrap");
    if (behavior.active_alerts.length) {
      alertsWrap.innerHTML = behavior.active_alerts.map((a) => `
        <div class="alert-item">
          <span><strong>${esc(a.type)}:</strong> ${esc(a.message)}</span>
          <span class="badge ${badgeClass(a.severity)}">${esc(a.severity)}</span>
        </div>`).join("");
    } else {
      alertsWrap.innerHTML = `<div class="clean-box"><div class="title">No Active Threat Alerts</div><div class="sub">Trigger any simulator above to test real-time detection.</div></div>`;
    }

    // Full Event Logs
    const sevFilter = state.severityFilter;
    const filteredEvents = sevFilter === "All"
      ? state.events
      : state.events.filter((e) => e.severity === sevFilter);
    document.getElementById("fullEventsBody").innerHTML = filteredEvents.map((ev) => `
      <tr>
        <td>${esc(ev.timestamp)}</td>
        <td>${esc(ev.event_type)}</td>
        <td><span class="badge ${badgeClass(ev.severity)}">${esc(ev.severity)}</span></td>
        <td>${esc(ev.process_name)}</td>
        <td>${esc(ev.pid)}</td>
        <td title="${esc(ev.description)}">${esc(ev.description)}</td>
        <td title="${esc(ev.details)}">${esc(ev.details)}</td>
      </tr>`).join("") || `<tr><td colspan="7" class="muted">No events matching filter.</td></tr>`;
  }

  function syncAgentOptions(agents = []) {
    const sel = document.getElementById("deviceSelector");
    if (!sel) return;
    sel.querySelectorAll("option[data-agent='1']").forEach((opt) => opt.remove());
    for (const ag of agents) {
      const opt = document.createElement("option");
      opt.value = `agent:${ag.id}`;
      opt.dataset.agent = "1";
      opt.textContent = `🟢 LIVE: ${ag.hostname} (${ag.os})`;
      sel.appendChild(opt);
    }
    if (state.activeAgentId && agents.some((a) => a.id === state.activeAgentId)) {
      sel.value = `agent:${state.activeAgentId}`;
    } else if (state.activeAgentId) {
      state.activeAgentId = "";
      sel.value = state.deviceSelection;
    }
  }

  async function fetchTelemetry() {
    const seq = ++state.requestSeq;
    const ctrl = typeof AbortController === "function" ? new AbortController() : null;
    const timeoutId = ctrl ? setTimeout(() => ctrl.abort(), 8000) : null;
    try {
      const res = await fetch(`/api/telemetry${simQueryString(true)}`, {
        cache: "no-store",
        ...(ctrl ? { signal: ctrl.signal } : {})
      });
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const snap = await res.json();
      // Ignore stale responses if a newer device switch/simulation fetch started
      if (seq !== state.requestSeq) return;
      if (!state.eventsSeeded && Array.isArray(snap.baseline_events)) {
        state.events = snap.baseline_events;
        state.eventsSeeded = true;
      }
      if (Array.isArray(snap.available_agents)) {
        syncAgentOptions(snap.available_agents);
      }
      state.lastSnapshot = snap;
      pushHistory(snap.metrics);
      render();
    } catch (err) {
      if (err?.name !== "AbortError") {
        console.error("Telemetry fetch failed:", err);
      }
    } finally {
      if (timeoutId) clearTimeout(timeoutId);
    }
  }

  function scheduleRefresh() {
    if (state.timerId) clearInterval(state.timerId);
    state.timerId = null;
    if (state.autoRefresh) {
      state.timerId = setInterval(() => {
        if (!document.hidden) fetchTelemetry();
      }, state.refreshSeconds * 1000);
    }
  }

  function setSidebarOpen(open) {
    document.getElementById("sidebar").classList.toggle("open", open);
    document.getElementById("sidebarBackdrop").classList.toggle("open", open);
  }

  function switchPage(page) {
    state.page = page;
    document.querySelectorAll(".nav-btn").forEach((b) => b.classList.toggle("active", b.dataset.page === page));
    document.querySelectorAll(".page").forEach((p) => p.classList.toggle("active", p.id === `page-${page}`));
    setSidebarOpen(false);
    render();
  }

  function wireEvents() {
    document.querySelectorAll(".nav-btn").forEach((b) =>
      b.addEventListener("click", () => switchPage(b.dataset.page))
    );
    document.querySelectorAll("[data-jump]").forEach((b) =>
      b.addEventListener("click", () => switchPage(b.dataset.jump))
    );
    document.getElementById("mobileMenuBtn").addEventListener("click", () => {
      const isOpen = document.getElementById("sidebar").classList.contains("open");
      setSidebarOpen(!isOpen);
    });
    document.getElementById("sidebarBackdrop").addEventListener("click", () => setSidebarOpen(false));
    window.addEventListener("keydown", (e) => {
      if (e.key === "Escape") setSidebarOpen(false);
    });

    // Tabs
    document.querySelectorAll(".tab-btn").forEach((btn) => {
      btn.addEventListener("click", () => {
        const group = btn.dataset.tabGroup;
        const tab = btn.dataset.tab;
        document.querySelectorAll(`.tab-btn[data-tab-group="${group}"]`).forEach((b) => b.classList.toggle("active", b === btn));
        document.querySelectorAll(`.tab-pane[data-tab-pane^="${group}:"]`).forEach((pane) => {
          pane.classList.toggle("active", pane.dataset.tabPane === `${group}:${tab}`);
        });
      });
    });

    // Search / Filters
    document.getElementById("globalSearch").addEventListener("input", (e) => {
      state.search = e.target.value;
      render();
    });
    document.getElementById("procFilter").addEventListener("input", (e) => {
      state.procFilter = e.target.value;
      render();
    });
    document.getElementById("severityFilter").addEventListener("change", (e) => {
      state.severityFilter = e.target.value;
      render();
    });

    // Kill Process (simulated in cloud demo)
    document.getElementById("killProcBtn").addEventListener("click", () => {
      const pid = parseInt(document.getElementById("killPidInput").value, 10);
      const fb = document.getElementById("killFeedback");
      const target = state.lastSnapshot?.processes.find((p) => p.pid === pid && !state.killedPids.has(pid));
      if (!target) {
        fb.className = "feedback-msg error";
        fb.textContent = `PID ${isNaN(pid) ? "?" : pid} not found in active demo process list.`;
        return;
      }
      state.killedPids.add(pid);
      addEvent("Process Terminated", "Info", target.name, pid, `User terminated process ${target.name} (PID ${pid})`, "Cloud demo action");
      fb.className = "feedback-msg";
      fb.textContent = `Terminated ${target.name} (PID: ${pid}).`;
      render();
    });

    // Device Selector
    document.getElementById("deviceSelector").addEventListener("change", (e) => {
      const val = e.target.value;
      if (val.startsWith("agent:")) {
        state.activeAgentId = val.slice(6);
      } else {
        state.activeAgentId = "";
        state.deviceSelection = val;
      }
      state.history = { labels: [], cpu: [], ram: [], disk: [], up: [], down: [] };
      state.killedPids.clear();
      fetchTelemetry();
    });

    // Copy agent.py command
    const copyBtn = document.getElementById("copyAgentCmdBtn");
    if (copyBtn) {
      copyBtn.addEventListener("click", async () => {
        const txt = document.getElementById("agentCmdText").textContent;
        try {
          await navigator.clipboard.writeText(txt);
          copyBtn.textContent = "Copied!";
          setTimeout(() => { copyBtn.textContent = "Copy"; }, 1800);
        } catch {
          copyBtn.textContent = "Select & Copy";
        }
      });
    }

    // Controls
    document.getElementById("autoRefreshToggle").addEventListener("change", (e) => {
      state.autoRefresh = e.target.checked;
      scheduleRefresh();
      render();
    });
    document.getElementById("forceRefreshBtn").addEventListener("click", fetchTelemetry);

    // Simulators
    document.getElementById("simCamBtn").addEventListener("click", () => {
      state.sims.camera = !state.sims.camera;
      if (state.sims.camera) {
        addEvent("Camera Accessed", "High", "simulated_camera_feed.exe", 4102, "Webcam / Camera actively capturing: simulated_camera_feed.exe", "Hardware sensor stream initiated");
      }
      fetchTelemetry();
    });
    document.getElementById("simMicBtn").addEventListener("click", () => {
      state.sims.mic = !state.sims.mic;
      if (state.sims.mic) {
        addEvent("Microphone Accessed", "Medium", "simulated_audio_listener.exe", 4103, "Microphone audio recording in progress: simulated_audio_listener.exe", "Audio capture stream active");
      }
      fetchTelemetry();
    });
    document.getElementById("simRemoteBtn").addEventListener("click", () => {
      state.sims.remote = !state.sims.remote;
      if (state.sims.remote) {
        addEvent("Remote Desktop Active", "Critical", "AnyDesk.exe", 4104, "Simulated active AnyDesk / RDP Remote Control Session", "Remote terminal control established");
      }
      fetchTelemetry();
    });
    document.getElementById("simRatBtn").addEventListener("click", () => {
      state.sims.rat = !state.sims.rat;
      if (state.sims.rat) {
        addEvent("Port Anomaly", "High", "svchost_updater.exe", 3392, "Simulated Metasploit Reverse Shell on Port 4444", "Remote: 194.26.29.112:4444");
      }
      fetchTelemetry();
    });
    document.getElementById("simResetBtn").addEventListener("click", () => {
      state.sims = { rat: false, camera: false, mic: false, remote: false };
      state.killedPids.clear();
      addEvent("Simulation Reset", "Info", "system", 0, "All simulated threats and privacy sensors disarmed", "Baseline restored");
      fetchTelemetry();
    });

    document.getElementById("clearLogsBtn").addEventListener("click", () => {
      state.events = state.lastSnapshot?.baseline_events ? [...state.lastSnapshot.baseline_events] : [];
      render();
    });

    // Reports
    const triggerDownload = (format) => {
      const qs = simQueryString(true);
      const url = `/api/report?format=${encodeURIComponent(format)}${qs ? "&" + qs.slice(1) : ""}`;
      window.location.href = url;
    };
    document.getElementById("downloadPdfBtn").addEventListener("click", () => triggerDownload("pdf"));
    document.getElementById("downloadProcCsvBtn").addEventListener("click", () => triggerDownload("processes"));
    document.getElementById("downloadConnCsvBtn").addEventListener("click", () => triggerDownload("connections"));

    // Theme & Refresh Settings
    document.querySelectorAll('input[name="themeChoice"]').forEach((r) => {
      r.addEventListener("change", (e) => {
        state.theme = e.target.value;
        document.body.className = state.theme === "crimson" ? "theme-crimson" : "theme-neon";
        const meta = document.getElementById("metaThemeColor");
        if (meta) meta.setAttribute("content", state.theme === "crimson" ? "#0a0608" : "#090a16");
      });
    });

    document.getElementById("refreshSlider").addEventListener("input", (e) => {
      const sec = REFRESH_OPTIONS[parseInt(e.target.value, 10)] || 5;
      state.refreshSeconds = sec;
      document.getElementById("refreshRateLabel").textContent = String(sec);
      document.getElementById("settingsRateValue").textContent = `${sec} ${sec === 1 ? "second" : "seconds"}`;
      scheduleRefresh();
      render();
    });
  }

  document.addEventListener("DOMContentLoaded", () => {
    const cmdEl = document.getElementById("agentCmdText");
    if (cmdEl && window.location.origin.startsWith("http")) {
      cmdEl.textContent = `python agent.py --url ${window.location.origin} --device my-device`;
    }
    initBatteryWatcher();
    updateClock();
    setInterval(updateClock, 1000);
    initCharts();
    wireEvents();
    fetchTelemetry();
    scheduleRefresh();
  });
})();
