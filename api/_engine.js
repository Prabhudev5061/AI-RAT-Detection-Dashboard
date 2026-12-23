/**
 * Shared telemetry generator, heuristic RAT risk engine, and pure-JS PDF/CSV builder.
 * Mirrors thresholds and signatures from config.py and core/behavior_engine.py
 * so the Vercel cloud deployment runs fast with zero heavy Python dependencies.
 */

const SUSPICIOUS_PORTS = {
  4444: { threat: "Metasploit / Meterpreter / Backdoor", risk: "High" },
  5555: { threat: "ADB Remote / Android RAT", risk: "High" },
  1337: { threat: "DarkComet / Elite Backdoor", risk: "High" },
  1604: { threat: "DarkComet RAT", risk: "High" },
  200: { threat: "Gh0st RAT / Trojan", risk: "High" },
  7777: { threat: "Poison Ivy RAT", risk: "High" },
  6667: { threat: "IRC Botnet C2 Channel", risk: "High" },
  31337: { threat: "Back Orifice Trojan", risk: "High" },
  1150: { threat: "SpyNet RAT Default Port", risk: "High" },
  3389: { threat: "RDP (Remote Desktop Protocol)", risk: "Medium" },
  5900: { threat: "VNC Remote Framebuffer Access", risk: "Medium" },
  8080: { threat: "HTTP Alt / Web Shell / Proxy", risk: "Medium" },
  8888: { threat: "Custom Proxy / Reverse Shell", risk: "Medium" },
  9999: { threat: "Urgent Backdoor / Test Port", risk: "Medium" }
};

const SUSPICIOUS_PATH_KEYWORDS = [
  "\\appdata\\local\\temp",
  "\\windows\\temp",
  "\\users\\public",
  "\\appdata\\roaming\\microsoft\\windows\\start menu\\programs\\startup",
  "/data/local/tmp",
  "/tmp/",
  "/dev/shm/"
];

const BENIGN_SYSTEM_PROCESSES = new Set([
  "system", "system idle process", "registry", "smss.exe", "csrss.exe",
  "wininit.exe", "services.exe", "lsass.exe", "svchost.exe", "fontdrvhost.exe",
  "winlogon.exe", "explorer.exe", "taskhostw.exe", "dwm.exe", "searchindexer.exe",
  "runtimebroker.exe", "shellexperiencehost.exe", "applicationframehost.exe",
  "python.exe", "streamlit.exe", "conhost.exe"
]);

const RISK_LEVEL_ELEVATED = 40;
const RISK_LEVEL_HIGH = 70;

function randBetween(min, max) {
  return min + Math.random() * (max - min);
}

function round1(n) {
  return Math.round(n * 10) / 10;
}

function round2(n) {
  return Math.round(n * 100) / 100;
}

function formatTime(date) {
  return date.toTimeString().slice(0, 8);
}

function formatDateTime(date) {
  const pad = (n) => String(n).padStart(2, "0");
  return `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())} ${pad(date.getHours())}:${pad(date.getMinutes())}:${pad(date.getSeconds())}`;
}

function analyzeProcessRisk(proc) {
  const nameLower = String(proc.name || "").toLowerCase();
  const exeLower = String(proc.exe || "").toLowerCase();
  const cpu = Number(proc.cpu_percent || 0);

  if (BENIGN_SYSTEM_PROCESSES.has(nameLower)) {
    return { score: 0, reasons: ["Legitimate Windows System Process"], level: "Low" };
  }

  let score = 0;
  const reasons = [];

  for (const kw of SUSPICIOUS_PATH_KEYWORDS) {
    if (exeLower.includes(kw)) {
      score += 35;
      reasons.push(`Executes from suspicious directory (${kw})`);
      break;
    }
  }

  if (cpu > 80) {
    score += 25;
    reasons.push(`Abnormally high CPU utilization (${cpu.toFixed(1)}%)`);
  } else if (cpu > 45) {
    score += 10;
    reasons.push(`Elevated CPU consumption (${cpu.toFixed(1)}%)`);
  }

  if (nameLower.endsWith(".scr") || nameLower.endsWith(".vbs") || nameLower.endsWith(".bat")) {
    score += 30;
    reasons.push(`Executes via script/screensaver wrapper: ${nameLower}`);
  }

  score = Math.min(100, score);
  const level = score >= RISK_LEVEL_HIGH ? "High" : score >= RISK_LEVEL_ELEVATED ? "Medium" : "Low";
  return { score, reasons, level };
}

function parsePositiveNumber(value, fallback, minVal, maxVal) {
  const n = Number(value);
  if (!Number.isFinite(n) || n < minVal) return fallback;
  return Math.min(maxVal, n);
}

function getDeviceProfile(deviceKey = "windows", options = {}) {
  const key = String(deviceKey || "windows").toLowerCase();
  const osHint = String(options.os || "").toLowerCase();
  let resolved = key;
  if (key === "auto") {
    if (osHint.includes("android")) resolved = "android";
    else if (osHint.includes("ios") || osHint.includes("iphone") || osHint.includes("ipad")) resolved = "ios";
    else if (osHint.includes("mac")) resolved = "macos";
    else if (osHint.includes("linux")) resolved = "linux";
    else resolved = "windows";
  }

  const profiles = {
    windows: {
      id: "windows",
      label: "Windows Laptop",
      hostname: "WIN-SOC-LAPTOP",
      os_label: "Windows 11 Pro (x64)",
      user: "SOC-Analyst",
      terminal: "Console",
      defaultCores: 12,
      defaultRam: 16,
      defaultDisk: 512,
      diskRange: [54.1, 54.6],
      procRange: [198, 226],
      ratProc: { pid: 3392, name: "svchost_updater.exe", exe: "C:\\Users\\Analyst\\AppData\\Local\\Temp\\svchost_updater.exe" },
      processes: [
        { pid: 4812, name: "chrome.exe", cpu: [3.2, 9.8], mem: [5.4, 7.1], exe: "C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe", threads: 42 },
        { pid: 2140, name: "Code.exe", cpu: [1.8, 6.2], mem: [4.1, 5.5], exe: "C:\\Users\\Analyst\\AppData\\Local\\Programs\\Microsoft VS Code\\Code.exe", threads: 28 },
        { pid: 1024, name: "explorer.exe", cpu: [0.6, 2.4], mem: [1.9, 2.6], exe: "C:\\Windows\\explorer.exe", threads: 36 },
        { pid: 812, name: "svchost.exe", cpu: [0.4, 1.9], mem: [1.1, 1.8], exe: "C:\\Windows\\System32\\svchost.exe", threads: 24 },
        { pid: 3420, name: "python.exe", cpu: [1.2, 4.5], mem: [1.4, 2.2], exe: "C:\\Python313\\python.exe", threads: 14 },
        { pid: 6190, name: "MsMpEng.exe", cpu: [0.9, 3.8], mem: [2.3, 3.1], exe: "C:\\ProgramData\\Microsoft\\Windows Defender\\MsMpEng.exe", threads: 31 },
        { pid: 1584, name: "dwm.exe", cpu: [0.7, 2.6], mem: [0.9, 1.4], exe: "C:\\Windows\\System32\\dwm.exe", threads: 18 },
        { pid: 4096, name: "Discord.exe", cpu: [0.3, 1.6], mem: [1.6, 2.4], exe: "C:\\Users\\Analyst\\AppData\\Local\\Discord\\Discord.exe", threads: 21 },
        { pid: 720, name: "lsass.exe", cpu: [0.1, 0.5], mem: [0.3, 0.6], exe: "C:\\Windows\\System32\\lsass.exe", threads: 12 },
        { pid: 552, name: "services.exe", cpu: [0.1, 0.4], mem: [0.2, 0.4], exe: "C:\\Windows\\System32\\services.exe", threads: 10 }
      ],
      parentChild: [
        { parent_name: "wininit.exe", child_name: "services.exe", ppid: 492, pid: 552 },
        { parent_name: "services.exe", child_name: "svchost.exe", ppid: 552, pid: 812 },
        { parent_name: "services.exe", child_name: "MsMpEng.exe", ppid: 552, pid: 6190 },
        { parent_name: "userinit.exe", child_name: "explorer.exe", ppid: 940, pid: 1024 },
        { parent_name: "explorer.exe", child_name: "chrome.exe", ppid: 1024, pid: 4812 },
        { parent_name: "explorer.exe", child_name: "Code.exe", ppid: 1024, pid: 2140 }
      ],
      startup: [
        { name: "SecurityHealthSystray", path: "%windir%\\system32\\SecurityHealthSystray.exe", source: "HKLM\\Run" },
        { name: "OneDrive", path: "C:\\Users\\Analyst\\AppData\\Local\\Microsoft\\OneDrive\\OneDrive.exe /background", source: "HKCU\\Run" },
        { name: "Discord", path: "C:\\Users\\Analyst\\AppData\\Local\\Discord\\Update.exe --processStart Discord.exe", source: "HKCU\\Run" }
      ],
      ratStartup: { name: "SystemHostUpdater (Flagged)", path: "C:\\Users\\Analyst\\AppData\\Local\\Temp\\svchost_updater.exe --silent", source: "HKCU\\Run" }
    },
    android: {
      id: "android",
      label: "Android Phone",
      hostname: "ANDROID-MOBILE-01",
      os_label: "Android 15 (ARM64)",
      user: "u0_a241",
      terminal: "Mobile Browser",
      defaultCores: 8,
      defaultRam: 8,
      defaultDisk: 128,
      diskRange: [61.2, 61.5],
      procRange: [132, 158],
      ratProc: { pid: 9412, name: "com.android.updater.apk", exe: "/data/local/tmp/updater.sh" },
      processes: [
        { pid: 1201, name: "system_server", cpu: [2.4, 7.2], mem: [6.8, 8.4], exe: "/system/framework/services.jar", threads: 64 },
        { pid: 1580, name: "com.android.systemui", cpu: [1.5, 5.1], mem: [4.2, 5.5], exe: "/system_ext/priv-app/SystemUI", threads: 32 },
        { pid: 4412, name: "com.android.chrome", cpu: [3.1, 11.2], mem: [7.1, 9.8], exe: "/data/app/com.android.chrome", threads: 46 },
        { pid: 3890, name: "com.whatsapp", cpu: [0.8, 3.4], mem: [3.2, 4.4], exe: "/data/app/com.whatsapp", threads: 28 },
        { pid: 710, name: "surfaceflinger", cpu: [1.2, 4.0], mem: [1.8, 2.3], exe: "/system/bin/surfaceflinger", threads: 16 },
        { pid: 912, name: "netd", cpu: [0.4, 1.5], mem: [0.6, 1.0], exe: "/system/bin/netd", threads: 12 },
        { pid: 2208, name: "com.google.android.gms", cpu: [0.9, 3.1], mem: [4.6, 5.9], exe: "/product/priv-app/GmsCore", threads: 38 },
        { pid: 1122, name: "mediaserver", cpu: [0.2, 1.4], mem: [1.1, 1.6], exe: "/system/bin/mediaserver", threads: 14 }
      ],
      parentChild: [
        { parent_name: "init", child_name: "zygote64", ppid: 1, pid: 620 },
        { parent_name: "zygote64", child_name: "system_server", ppid: 620, pid: 1201 },
        { parent_name: "zygote64", child_name: "com.android.systemui", ppid: 620, pid: 1580 },
        { parent_name: "zygote64", child_name: "com.android.chrome", ppid: 620, pid: 4412 },
        { parent_name: "zygote64", child_name: "com.whatsapp", ppid: 620, pid: 3890 }
      ],
      startup: [
        { name: "GmsCore Boot Receiver", path: "com.google.android.gms/.BootReceiver", source: "BOOT_COMPLETED" },
        { name: "WhatsApp Background Sync", path: "com.whatsapp/.AlarmService", source: "JobScheduler" },
        { name: "System UI Service", path: "com.android.systemui/.SystemUIService", source: "System Persistent" }
      ],
      ratStartup: { name: "UpdaterService (Flagged)", path: "/data/local/tmp/updater.sh", source: "BOOT_COMPLETED" }
    },
    ios: {
      id: "ios",
      label: "iPhone / iPad",
      hostname: "IPHONE-IOS-01",
      os_label: "iOS 18 (ARM64)",
      user: "mobile",
      terminal: "Mobile Safari",
      defaultCores: 6,
      defaultRam: 8,
      defaultDisk: 256,
      diskRange: [48.3, 48.6],
      procRange: [110, 128],
      ratProc: { pid: 8122, name: "profile_helper.scr", exe: "\\Users\\Public\\profile_helper.scr" },
      processes: [
        { pid: 1, name: "launchd", cpu: [0.5, 1.8], mem: [0.9, 1.4], exe: "/sbin/launchd", threads: 18 },
        { pid: 64, name: "SpringBoard", cpu: [2.1, 6.4], mem: [4.8, 6.2], exe: "/System/Library/CoreServices/SpringBoard", threads: 34 },
        { pid: 512, name: "MobileSafari", cpu: [3.2, 9.5], mem: [6.4, 8.9], exe: "/Applications/MobileSafari.app", threads: 38 },
        { pid: 218, name: "backboardd", cpu: [1.1, 3.8], mem: [2.1, 2.9], exe: "/usr/libexec/backboardd", threads: 16 },
        { pid: 404, name: "WhatsApp", cpu: [0.7, 2.8], mem: [3.4, 4.5], exe: "/var/containers/Bundle/WhatsApp", threads: 22 },
        { pid: 182, name: "mDNSResponder", cpu: [0.2, 0.9], mem: [0.4, 0.8], exe: "/usr/sbin/mDNSResponder", threads: 8 }
      ],
      parentChild: [
        { parent_name: "launchd", child_name: "SpringBoard", ppid: 1, pid: 64 },
        { parent_name: "launchd", child_name: "backboardd", ppid: 1, pid: 218 },
        { parent_name: "SpringBoard", child_name: "MobileSafari", ppid: 64, pid: 512 },
        { parent_name: "SpringBoard", child_name: "WhatsApp", ppid: 64, pid: 404 }
      ],
      startup: [
        { name: "SpringBoard", path: "/System/Library/CoreServices/SpringBoard", source: "launchd" },
        { name: "mDNSResponder", path: "/usr/sbin/mDNSResponder", source: "System Daemon" }
      ],
      ratStartup: { name: "Suspicious Config Profile", path: "MDM/Unverified Profile", source: "Configuration Profile" }
    },
    linux: {
      id: "linux",
      label: "Linux Workstation",
      hostname: "LINUX-SOC-BOX",
      os_label: "Ubuntu 24.04 LTS (x86_64)",
      user: "analyst",
      terminal: "tty1 / Web",
      defaultCores: 12,
      defaultRam: 16,
      defaultDisk: 512,
      diskRange: [41.2, 41.7],
      procRange: [240, 290],
      ratProc: { pid: 19402, name: "sys_update.vbs", exe: "/tmp/.hidden/sys_update.vbs" },
      processes: [
        { pid: 1, name: "systemd", cpu: [0.2, 0.9], mem: [0.3, 0.6], exe: "/lib/systemd/systemd", threads: 4 },
        { pid: 2112, name: "gnome-shell", cpu: [2.2, 6.8], mem: [3.8, 5.2], exe: "/usr/bin/gnome-shell", threads: 28 },
        { pid: 4920, name: "chrome", cpu: [3.5, 11.4], mem: [6.4, 8.7], exe: "/opt/google/chrome/chrome", threads: 48 },
        { pid: 3418, name: "python3", cpu: [1.1, 4.2], mem: [1.6, 2.4], exe: "/usr/bin/python3.13", threads: 12 },
        { pid: 1844, name: "NetworkManager", cpu: [0.2, 1.0], mem: [0.4, 0.8], exe: "/usr/sbin/NetworkManager", threads: 6 },
        { pid: 980, name: "sshd", cpu: [0.0, 0.4], mem: [0.2, 0.4], exe: "/usr/sbin/sshd", threads: 2 },
        { pid: 3120, name: "code", cpu: [1.6, 5.4], mem: [4.2, 5.8], exe: "/usr/share/code/code", threads: 30 }
      ],
      parentChild: [
        { parent_name: "systemd", child_name: "NetworkManager", ppid: 1, pid: 1844 },
        { parent_name: "systemd", child_name: "sshd", ppid: 1, pid: 980 },
        { parent_name: "systemd", child_name: "gnome-shell", ppid: 1, pid: 2112 },
        { parent_name: "gnome-shell", child_name: "chrome", ppid: 2112, pid: 4920 },
        { parent_name: "gnome-shell", child_name: "code", ppid: 2112, pid: 3120 }
      ],
      startup: [
        { name: "NetworkManager.service", path: "/usr/sbin/NetworkManager", source: "systemd" },
        { name: "ssh.service", path: "/usr/sbin/sshd -D", source: "systemd" },
        { name: "cron.service", path: "/usr/sbin/cron -f", source: "systemd" }
      ],
      ratStartup: { name: "sys_update (Flagged)", path: "/etc/cron.d/sys_update", source: "cron" }
    },
    macos: {
      id: "macos",
      label: "macOS MacBook",
      hostname: "MACBOOK-PRO-M3",
      os_label: "macOS Sequoia (ARM64)",
      user: "analyst",
      terminal: "zsh / Web",
      defaultCores: 10,
      defaultRam: 16,
      defaultDisk: 512,
      diskRange: [44.8, 45.2],
      procRange: [215, 248],
      ratProc: { pid: 14210, name: "launch_agent.scr", exe: "/tmp/launch_agent.scr" },
      processes: [
        { pid: 1, name: "launchd", cpu: [0.3, 1.1], mem: [0.4, 0.7], exe: "/sbin/launchd", threads: 16 },
        { pid: 310, name: "WindowServer", cpu: [2.4, 7.6], mem: [3.2, 4.4], exe: "/System/Library/PrivateFrameworks/SkyLight", threads: 22 },
        { pid: 812, name: "Safari", cpu: [2.8, 8.9], mem: [5.6, 7.4], exe: "/Applications/Safari.app", threads: 36 },
        { pid: 1420, name: "Finder", cpu: [0.4, 1.6], mem: [1.2, 1.9], exe: "/System/Library/CoreServices/Finder.app", threads: 14 },
        { pid: 2290, name: "Python", cpu: [0.8, 3.1], mem: [1.1, 1.8], exe: "/opt/homebrew/bin/python3", threads: 10 }
      ],
      parentChild: [
        { parent_name: "launchd", child_name: "WindowServer", ppid: 1, pid: 310 },
        { parent_name: "launchd", child_name: "Finder", ppid: 1, pid: 1420 },
        { parent_name: "launchd", child_name: "Safari", ppid: 1, pid: 812 }
      ],
      startup: [
        { name: "com.apple.Finder", path: "/System/Library/CoreServices/Finder.app", source: "LaunchAgent" },
        { name: "com.apple.mDNSResponder", path: "/usr/sbin/mDNSResponder", source: "LaunchDaemon" }
      ],
      ratStartup: { name: "com.unknown.updater (Flagged)", path: "~/Library/LaunchAgents/com.unknown.updater.plist", source: "LaunchAgent" }
    }
  };

  return profiles[resolved] || profiles.windows;
}

function buildTelemetrySnapshot(sims = {}, options = {}) {
  const now = new Date();
  const profile = getDeviceProfile(options.device || "windows", options);
  const coreCount = Math.round(parsePositiveNumber(options.cores, profile.defaultCores, 1, 128));
  const perCpu = Array.from({ length: coreCount }, () => round1(randBetween(6, 38) + (sims.rat ? randBetween(12, 26) : 0)));
  const cpuPercent = round1(Math.min(99, perCpu.reduce((a, b) => a + b, 0) / perCpu.length));
  const ramTotal = round1(parsePositiveNumber(options.ram, profile.defaultRam, 1, 256));
  const ramPercent = round1(randBetween(38, 56) + (sims.rat ? 8 : 0));
  const ramUsed = round2((ramPercent / 100) * ramTotal);
  const diskTotal = profile.defaultDisk;
  const diskPercent = round1(randBetween(profile.diskRange[0], profile.diskRange[1]));
  const diskUsed = round1((diskPercent / 100) * diskTotal);
  const totalProcesses = Math.floor(randBetween(profile.procRange[0], profile.procRange[1])) + (sims.rat ? 2 : 0);

  const sentSpeed = round2(randBetween(18, 95) + (sims.rat ? randBetween(140, 290) : 0));
  const recvSpeed = round2(randBetween(64, 240) + (sims.camera ? 180 : 0) + (sims.remote ? 260 : 0));

  const processes = profile.processes.map((p) => ({
    pid: p.pid,
    name: p.name,
    cpu_percent: round1(randBetween(p.cpu[0], p.cpu[1])),
    memory_percent: round2(randBetween(p.mem[0], p.mem[1])),
    exe: p.exe,
    user: profile.user,
    status: "running",
    threads: p.threads
  }));

  if (sims.rat) {
    processes.unshift({
      pid: profile.ratProc.pid,
      name: profile.ratProc.name,
      cpu_percent: round1(randBetween(52, 86)),
      memory_percent: round2(randBetween(2.8, 4.9)),
      exe: profile.ratProc.exe,
      user: profile.user,
      status: "running",
      threads: 9
    });
  }

  const primaryProc = processes[sims.rat ? 1 : 0] || { pid: 1000, name: "browser" };
  const secondProc = processes[sims.rat ? 2 : 1] || primaryProc;
  const connections = [
    { pid: primaryProc.pid, process_name: primaryProc.name, protocol: "TCP", local_address: "192.168.1.105:52410", remote_address: "142.250.195.14:443", remote_ip: "142.250.195.14", remote_port: 443, local_port: 52410, status: "ESTABLISHED" },
    { pid: primaryProc.pid, process_name: primaryProc.name, protocol: "UDP", local_address: "192.168.1.105:58102", remote_address: "172.217.163.46:443", remote_ip: "172.217.163.46", remote_port: 443, local_port: 58102, status: "ESTABLISHED" },
    { pid: secondProc.pid, process_name: secondProc.name, protocol: "TCP", local_address: "192.168.1.105:53118", remote_address: "13.107.246.40:443", remote_ip: "13.107.246.40", remote_port: 443, local_port: 53118, status: "ESTABLISHED" },
    { pid: 3420, process_name: profile.id === "windows" ? "python.exe" : secondProc.name, protocol: "TCP", local_address: "127.0.0.1:8501", remote_address: "0.0.0.0:0", remote_ip: "0.0.0.0", remote_port: 0, local_port: 8501, status: "LISTEN" },
    { pid: secondProc.pid, process_name: secondProc.name, protocol: "UDP", local_address: "192.168.1.105:60442", remote_address: "162.159.130.233:443", remote_ip: "162.159.130.233", remote_port: 443, local_port: 60442, status: "ESTABLISHED" },
    { pid: 812, process_name: primaryProc.name, protocol: "UDP", local_address: "192.168.1.105:5353", remote_address: "0.0.0.0:0", remote_ip: "0.0.0.0", remote_port: 0, local_port: 5353, status: "NONE" }
  ];

  if (sims.rat) {
    connections.unshift({
      pid: profile.ratProc.pid,
      process_name: profile.ratProc.name,
      protocol: "TCP",
      local_address: "192.168.1.105:51204",
      remote_address: "194.26.29.112:4444",
      remote_ip: "194.26.29.112",
      remote_port: 4444,
      local_port: 51204,
      status: "ESTABLISHED"
    });
  }

  if (sims.remote) {
    connections.unshift({
      pid: 4104,
      process_name: "AnyDesk",
      protocol: "TCP",
      local_address: "192.168.1.105:7070",
      remote_address: "185.220.101.44:7070",
      remote_ip: "185.220.101.44",
      remote_port: 7070,
      local_port: 7070,
      status: "ESTABLISHED"
    });
  }

  const annotatedConnections = connections.map((c) => {
    const matchPort = SUSPICIOUS_PORTS[c.remote_port] ? c.remote_port : SUSPICIOUS_PORTS[c.local_port] ? c.local_port : null;
    if (matchPort) {
      return {
        ...c,
        is_suspicious: true,
        threat_label: SUSPICIOUS_PORTS[matchPort].threat,
        risk_level: SUSPICIOUS_PORTS[matchPort].risk
      };
    }
    return { ...c, is_suspicious: false, threat_label: "", risk_level: "Low" };
  });

  const suspiciousPorts = [];
  const seen = new Set();
  for (const c of annotatedConnections) {
    const port = SUSPICIOUS_PORTS[c.remote_port] ? c.remote_port : SUSPICIOUS_PORTS[c.local_port] ? c.local_port : null;
    if (port) {
      const key = `${port}-${c.process_name}-${c.status}`;
      if (!seen.has(key)) {
        seen.add(key);
        suspiciousPorts.push({
          port,
          process: c.process_name,
          pid: c.pid,
          threat: SUSPICIOUS_PORTS[port].threat,
          risk_level: SUSPICIOUS_PORTS[port].risk,
          remote_address: c.remote_address,
          status: c.status
        });
      }
    }
  }

  const parentChild = [...profile.parentChild];
  if (sims.rat) {
    parentChild.unshift({ parent_name: "shell", child_name: profile.ratProc.name, ppid: 3011, pid: profile.ratProc.pid });
  }

  const startupItems = [...profile.startup];
  if (sims.rat) {
    startupItems.unshift(profile.ratStartup);
  }

  const metrics = {
    cpu_percent: cpuPercent,
    ram_percent: ramPercent,
    ram_used_gb: ramUsed,
    ram_total_gb: ramTotal,
    disk_percent: diskPercent,
    disk_used_gb: diskUsed,
    disk_total_gb: diskTotal,
    total_processes: totalProcesses,
    per_cpu: perCpu,
    boot_time: "2026-12-23 08:14:22",
    sent_speed_kbps: sentSpeed,
    recv_speed_kbps: recvSpeed,
    sent_mb: round2(142.8 + (now.getMinutes() % 60) * 0.45),
    recv_mb: round2(864.2 + (now.getMinutes() % 60) * 1.12),
    timestamp: formatDateTime(now),
    time_label: formatTime(now)
  };

  const behavior = evaluateBehavior({ metrics, processes, connections: annotatedConnections, suspiciousPorts, sims });

  return {
    mode: "cloud-demo",
    device_profile: profile.id,
    os_label: options.os_label || profile.os_label,
    hostname: options.hostname || profile.hostname,
    logged_user: { username: profile.user, terminal: profile.terminal, login_time: metrics.boot_time },
    metrics,
    processes,
    connections: annotatedConnections,
    suspicious_ports: suspiciousPorts,
    parent_child: parentChild,
    startup_items: startupItems,
    behavior
  };
}

function evaluateBehavior({ metrics, processes, connections, suspiciousPorts, sims = {} }) {
  let riskScore = 5;
  const activeAlerts = [];
  const suspiciousProcesses = [];

  const cameraApps = sims.camera ? ["simulated_camera_feed.exe"] : [];
  const micApps = sims.mic ? ["simulated_audio_listener.exe"] : [];
  const remoteReasons = sims.remote ? ["Simulated AnyDesk Remote Desktop Hook"] : [];

  if (sims.camera) {
    riskScore += 20;
    activeAlerts.push({
      severity: "High",
      type: "Camera Active",
      message: `Webcam / Camera actively capturing: ${cameraApps.join(", ")}`
    });
  }

  if (sims.mic) {
    riskScore += 15;
    activeAlerts.push({
      severity: "Medium",
      type: "Microphone Active",
      message: `Microphone audio recording in progress: ${micApps.join(", ")}`
    });
  }

  if (sims.remote) {
    riskScore += 35;
    activeAlerts.push({
      severity: "Critical",
      type: "Remote Desktop Intrusion",
      message: `Remote Desktop / Screen Access Session Active: ${remoteReasons.join(", ")}`
    });
  }

  for (const sp of suspiciousPorts || []) {
    riskScore += 25;
    activeAlerts.push({
      severity: sp.risk_level,
      type: "Network Anomaly",
      message: `Suspicious RAT/C2 port ${sp.port} active by ${sp.process} (PID: ${sp.pid})`
    });
  }

  for (const p of processes || []) {
    const analysis = analyzeProcessRisk(p);
    p.risk_score = analysis.score;
    p.risk_level = analysis.level;
    p.risk_reasons = analysis.reasons;
    if (analysis.score >= RISK_LEVEL_ELEVATED) {
      suspiciousProcesses.push(p);
      riskScore += analysis.level === "High" ? 15 : 8;
    }
  }

  const outbound = {};
  for (const c of connections || []) {
    if (c.remote_ip && !["0.0.0.0", "127.0.0.1"].includes(c.remote_ip)) {
      outbound[c.process_name] = (outbound[c.process_name] || 0) + 1;
    }
  }
  for (const [name, count] of Object.entries(outbound)) {
    if (count > 20 && !["chrome.exe", "msedge.exe", "firefox.exe", "brave.exe", "python.exe", "code.exe"].includes(name.toLowerCase())) {
      riskScore += 15;
      activeAlerts.push({
        severity: "Medium",
        type: "Outbound Flood",
        message: `Process ${name} has high outbound connection fan-out (${count} connections)`
      });
    }
  }

  const cpuVal = Number(metrics?.cpu_percent || 0);
  if (cpuVal > 90) {
    riskScore += 10;
    activeAlerts.push({
      severity: "Warning",
      type: "Resource Spike",
      message: `Overall CPU usage critical at ${cpuVal.toFixed(1)}%`
    });
  }

  riskScore = Math.max(5, Math.min(98, riskScore));

  let threatLevel = "Normal";
  let aiPredictionSafe = true;
  let aiPredictionText = "System is Safe";
  let overallHealth = "Optimal";

  if (riskScore >= RISK_LEVEL_HIGH) {
    threatLevel = "Critical Threat";
    aiPredictionSafe = false;
    aiPredictionText = "RAT / Malicious Activity Suspected";
    overallHealth = "Critical Risk";
  } else if (riskScore >= RISK_LEVEL_ELEVATED) {
    threatLevel = "Elevated Risk";
    aiPredictionSafe = false;
    aiPredictionText = "Suspicious Anomalies Detected";
    overallHealth = "Warning";
  }

  return {
    overall_health: overallHealth,
    risk_score: riskScore,
    threat_level: threatLevel,
    ai_prediction_safe: aiPredictionSafe,
    ai_prediction_text: aiPredictionText,
    active_alerts: activeAlerts,
    suspicious_processes: suspiciousProcesses,
    security_status: {
      camera_active: Boolean(sims.camera),
      camera_apps: cameraApps,
      mic_active: Boolean(sims.mic),
      mic_apps: micApps,
      screen_recording: Boolean(sims.remote),
      remote_access: Boolean(sims.remote),
      remote_reasons: remoteReasons
    }
  };
}

function defaultEvents() {
  const now = Date.now();
  const mk = (minsAgo, event_type, severity, process_name, pid, description, details) => ({
    id: 100 - minsAgo,
    timestamp: formatDateTime(new Date(now - minsAgo * 60000)),
    event_type,
    severity,
    process_name,
    pid,
    description,
    details
  });
  return [
    mk(2, "Security Scan", "Info", "python.exe", 3420, "AI RAT Detection engine activated and watching", "Full shield operational"),
    mk(5, "Network Integrity", "Info", "system", 4, "Network interface baseline established", "Local network traffic normal"),
    mk(8, "Heuristic Analysis", "Info", "svchost.exe", 812, "Process behavioral baseline established", "Normal background activity"),
    mk(11, "Port Scan", "Info", "system", 4, "Security port baseline scan initialized", "Scanned TCP/UDP open ports"),
    mk(14, "Startup Audit", "Medium", "explorer.exe", 1024, "Startup program registry baseline evaluated", "Verified signed registry entry")
  ];
}

function parseSimParams(query = {}) {
  const truthy = (v) => v === "1" || v === "true" || v === true;
  return {
    rat: truthy(query.rat),
    camera: truthy(query.camera),
    mic: truthy(query.mic),
    remote: truthy(query.remote)
  };
}

function csvCell(val) {
  let s = String(val ?? "");
  if (/^[=+\-@\t\r]/.test(s) && Number.isNaN(Number(s))) {
    s = "'" + s;
  }
  return /[",\n\r]/.test(s) ? `"${s.replace(/"/g, '""')}"` : s;
}

function buildProcessesCsv(processes) {
  const header = ["PID", "Name", "CPU (%)", "Memory (%)", "Risk Level", "Executable Path", "Status", "User"];
  const rows = processes.map((p) => [
    p.pid, p.name, p.cpu_percent, p.memory_percent, p.risk_level || "Low", p.exe, p.status, p.user
  ].map(csvCell).join(","));
  return [header.join(","), ...rows].join("\n");
}

function buildConnectionsCsv(connections) {
  const header = ["PID", "Process", "Protocol", "Local Address", "Remote Address", "Status", "Suspicious", "Threat"];
  const rows = connections.map((c) => [
    c.pid, c.process_name, c.protocol, c.local_address, c.remote_address, c.status, c.is_suspicious, c.threat_label
  ].map(csvCell).join(","));
  return [header.join(","), ...rows].join("\n");
}

function escapePdfText(str) {
  return String(str ?? "")
    .replace(/[^\x20-\x7E]/g, " ")
    .replace(/\\/g, "\\\\")
    .replace(/\(/g, "\\(")
    .replace(/\)/g, "\\)");
}

/**
 * Generates a valid single-page PDF 1.4 forensic audit report with zero external libraries.
 */
function buildPdfReport(snapshot, events = []) {
  const { metrics, behavior, suspicious_ports, hostname, logged_user } = snapshot;
  const cmds = [];
  const line = (text, x, y, size = 9, bold = false, rgb = "0.15 0.19 0.27") => {
    const font = bold ? "/F2" : "/F1";
    cmds.push(`BT ${font} ${size} Tf ${rgb} rg 1 0 0 1 ${x} ${y} Tm (${escapePdfText(text)}) Tj ET`);
  };
  const rect = (x, y, w, h, rgb) => {
    cmds.push(`${rgb} rg ${x} ${y} ${w} ${h} re f`);
  };

  // Header banner
  rect(0, 720, 612, 72, "0.06 0.09 0.16");
  line("CYBER SECURITY AUDIT & SYSTEM REPORT", 36, 760, 17, true, "1 1 1");
  line(`AI RAT Detection Engine  |  Generated: ${metrics.timestamp}  |  Host: ${hostname}`, 36, 738, 9, false, "0.65 0.72 0.85");
  rect(36, 712, 540, 2.5, "0.39 0.40 0.95");

  // Overview box
  rect(36, 636, 540, 64, "0.96 0.97 0.99");
  const riskColor = behavior.risk_score >= 70 ? "0.86 0.15 0.15" : behavior.risk_score >= 40 ? "0.85 0.47 0.02" : "0.06 0.62 0.42";
  line(`Overall Health: ${behavior.overall_health}`, 48, 680, 10, true);
  line(`Risk Score: ${behavior.risk_score}% (${behavior.threat_level})`, 320, 680, 10, true, riskColor);
  line(`AI Prediction: ${behavior.ai_prediction_text}`, 48, 662, 9.5);
  line(`Active Processes: ${metrics.total_processes}`, 320, 662, 9.5);
  const modeLabel = snapshot.mode === "live-agent"
    ? "Live Remote Agent (psutil)"
    : "Cloud Demo (Vercel Serverless)";
  line(`User / Session: ${logged_user?.username || "unknown"} (${logged_user?.terminal || "-"})`, 48, 644, 9.5);
  line(`Deployment Mode: ${modeLabel}`, 320, 644, 9.5);

  // Section 1: Hardware Telemetry
  line("1. Hardware Resource Telemetry", 36, 608, 12, true, "0.06 0.09 0.16");
  rect(36, 586, 540, 18, "0.12 0.16 0.25");
  line("Metric", 46, 592, 8.5, true, "1 1 1");
  line("Observed", 190, 592, 8.5, true, "1 1 1");
  line("Capacity / Baseline", 310, 592, 8.5, true, "1 1 1");
  line("Status", 495, 592, 8.5, true, "1 1 1");

  const coreLen = Array.isArray(metrics?.per_cpu) ? metrics.per_cpu.length : 0;
  const resRows = [
    ["CPU Utilization", `${metrics.cpu_percent}%`, `${coreLen} Logical Cores`, metrics.cpu_percent > 85 ? "High" : "Monitored"],
    ["RAM Memory", `${metrics.ram_percent}%`, `${metrics.ram_used_gb} GB / ${metrics.ram_total_gb} GB`, metrics.ram_percent > 85 ? "High" : "Optimal"],
    ["Primary Storage", `${metrics.disk_percent}%`, `${metrics.disk_used_gb} GB / ${metrics.disk_total_gb} GB`, "Healthy"],
    ["Network Bandwidth", `${metrics.sent_speed_kbps} / ${metrics.recv_speed_kbps} KB/s`, `Up ${metrics.sent_mb} MB | Down ${metrics.recv_mb} MB`, "Active"]
  ];
  let y = 570;
  resRows.forEach((row, idx) => {
    if (idx % 2 === 1) rect(36, y - 4, 540, 17, "0.95 0.96 0.98");
    line(row[0], 46, y, 8.5);
    line(row[1], 190, y, 8.5);
    line(row[2], 310, y, 8.5);
    line(row[3], 495, y, 8.5, true);
    y -= 17;
  });

  // Section 2: Suspicious Ports
  y -= 18;
  line("2. Port Security & Network Threat Inspection", 36, y, 12, true, "0.06 0.09 0.16");
  y -= 20;
  if (suspicious_ports.length > 0) {
    rect(36, y - 4, 540, 18, "0.86 0.15 0.15");
    line("Port", 46, y + 2, 8.5, true, "1 1 1");
    line("Process", 95, y + 2, 8.5, true, "1 1 1");
    line("PID", 215, y + 2, 8.5, true, "1 1 1");
    line("Threat Signature", 260, y + 2, 8.5, true, "1 1 1");
    line("Risk", 510, y + 2, 8.5, true, "1 1 1");
    y -= 18;
    for (const sp of suspicious_ports.slice(0, 6)) {
      rect(36, y - 4, 540, 17, "1 0.95 0.95");
      line(String(sp.port), 46, y, 8.5, true);
      line(sp.process, 95, y, 8.5);
      line(String(sp.pid), 215, y, 8.5);
      line(sp.threat.slice(0, 44), 260, y, 8.5);
      line(sp.risk_level, 510, y, 8.5, true, "0.86 0.15 0.15");
      y -= 17;
    }
  } else {
    rect(36, y - 6, 540, 22, "0.92 0.99 0.95");
    line("No suspicious C2/RAT ports actively communicating. Network perimeter clean.", 46, y + 2, 9, true, "0.04 0.45 0.30");
    y -= 22;
  }

  // Section 3: Privacy & Surveillance Status
  y -= 18;
  line("3. Privacy & Surveillance Sensors", 36, y, 12, true, "0.06 0.09 0.16");
  y -= 18;
  const sec = behavior.security_status;
  line(`Camera: ${sec.camera_active ? "ACTIVE (" + sec.camera_apps.join(", ") + ")" : "Secure (Idle)"}`, 46, y, 9, sec.camera_active, sec.camera_active ? "0.04 0.55 0.35" : "0.20 0.25 0.33");
  line(`Microphone: ${sec.mic_active ? "ACTIVE (" + sec.mic_apps.join(", ") + ")" : "Secure (Idle)"}`, 310, y, 9, sec.mic_active, sec.mic_active ? "0.80 0.45 0.02" : "0.20 0.25 0.33");
  y -= 16;
  line(`Screen Recording: ${sec.screen_recording ? "ACTIVE" : "No Activity"}`, 46, y, 9, sec.screen_recording);
  line(`Remote Access: ${sec.remote_access ? "ALERT ACTIVE" : "No Activity"}`, 310, y, 9, sec.remote_access, sec.remote_access ? "0.86 0.15 0.15" : "0.20 0.25 0.33");

  // Section 4: Event Audit Trail
  y -= 24;
  line("4. Recent Security Events Audit Trail", 36, y, 12, true, "0.06 0.09 0.16");
  y -= 20;
  rect(36, y - 4, 540, 18, "0.12 0.16 0.25");
  line("Time", 46, y + 2, 8.5, true, "1 1 1");
  line("Type", 104, y + 2, 8.5, true, "1 1 1");
  line("Severity", 205, y + 2, 8.5, true, "1 1 1");
  line("Process", 262, y + 2, 8.5, true, "1 1 1");
  line("Description", 360, y + 2, 8.5, true, "1 1 1");
  y -= 18;
  for (const [idx, ev] of events.slice(0, 10).entries()) {
    if (y < 52) break;
    if (idx % 2 === 1) rect(36, y - 4, 540, 16, "0.95 0.96 0.98");
    line(String(ev.timestamp || "").slice(-8), 46, y, 7.8);
    line(String(ev.event_type || "").slice(0, 18), 104, y, 7.8);
    line(String(ev.severity || ""), 205, y, 7.8, true);
    line(String(ev.process_name || "-").slice(0, 18), 262, y, 7.8);
    line(String(ev.description || "").slice(0, 42), 360, y, 7.8);
    y -= 16;
  }

  // Footer
  line("AI RAT Detection Dashboard  |  Automated Forensic Security Summary", 36, 26, 8, false, "0.45 0.50 0.58");
  line("Page 1 of 1", 530, 26, 8, false, "0.45 0.50 0.58");

  const stream = cmds.join("\n");
  const objects = [
    "1 0 obj << /Type /Catalog /Pages 2 0 R >> endobj",
    "2 0 obj << /Type /Pages /Kids [3 0 R] /Count 1 >> endobj",
    "3 0 obj << /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 4 0 R /Resources << /Font << /F1 5 0 R /F2 6 0 R >> >> >> endobj",
    `4 0 obj << /Length ${Buffer.byteLength(stream, "ascii")} >> stream\n${stream}\nendstream endobj`,
    "5 0 obj << /Type /Font /Subtype /Type1 /BaseFont /Helvetica >> endobj",
    "6 0 obj << /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold >> endobj"
  ];

  let pdf = "%PDF-1.4\n";
  const offsets = [0];
  for (const obj of objects) {
    offsets.push(Buffer.byteLength(pdf, "ascii"));
    pdf += obj + "\n";
  }
  const xrefOffset = Buffer.byteLength(pdf, "ascii");
  pdf += `xref\n0 ${objects.length + 1}\n`;
  pdf += "0000000000 65535 f \n";
  for (let i = 1; i < offsets.length; i++) {
    pdf += String(offsets[i]).padStart(10, "0") + " 00000 n \n";
  }
  pdf += `trailer << /Size ${objects.length + 1} /Root 1 0 R >>\nstartxref\n${xrefOffset}\n%%EOF\n`;
  return Buffer.from(pdf, "ascii");
}

module.exports = {
  SUSPICIOUS_PORTS,
  buildTelemetrySnapshot,
  evaluateBehavior,
  defaultEvents,
  parseSimParams,
  buildProcessesCsv,
  buildConnectionsCsv,
  buildPdfReport
};
