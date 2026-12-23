const { evaluateBehavior, defaultEvents } = require("./_engine");

// Lightweight in-memory agent registry (works best during warm lambda sessions;
// for durable multi-region storage, connect Vercel KV / Upstash Redis).
const agentStore = global.__ratAgentStore || (global.__ratAgentStore = new Map());
const AGENT_TTL_MS = 60 * 1000;

function pruneAgents() {
  const now = Date.now();
  for (const [id, entry] of agentStore.entries()) {
    if (now - entry.receivedAt > AGENT_TTL_MS) {
      agentStore.delete(id);
    }
  }
}

function getAgent(id) {
  pruneAgents();
  if (!id) return null;
  return agentStore.get(id) || null;
}

function listAgents() {
  pruneAgents();
  return Array.from(agentStore.entries()).map(([id, entry]) => ({
    id,
    hostname: entry.snapshot.hostname,
    os: entry.snapshot.os_label || "Unknown OS",
    last_seen_ms: Date.now() - entry.receivedAt
  }));
}

module.exports = (req, res) => {
  res.setHeader("Content-Type", "application/json; charset=utf-8");

  if (req.method === "GET") {
    return res.status(200).send(JSON.stringify({ agents: listAgents() }));
  }

  if (req.method !== "POST") {
    return res.status(405).send(JSON.stringify({ error: "Method not allowed" }));
  }

  // Optional API key protection when INGEST_KEY env var is configured on Vercel
  const requiredKey = process.env.INGEST_KEY;
  if (requiredKey) {
    const provided = req.headers["x-agent-key"] || (req.query && req.query.key);
    if (provided !== requiredKey) {
      return res.status(401).send(JSON.stringify({ error: "Unauthorized agent key" }));
    }
  }

  try {
    const body = typeof req.body === "string" ? JSON.parse(req.body || "{}") : req.body || {};
    const deviceId = String(body.device_id || body.hostname || "remote-device").replace(/[^a-zA-Z0-9._-]/g, "").slice(0, 48);
    if (!deviceId || !body.metrics) {
      return res.status(400).send(JSON.stringify({ error: "Missing device_id or metrics payload" }));
    }

    const rawM = body.metrics;
    const toNum = (v, fb = 0) => (Number.isFinite(Number(v)) ? Number(v) : fb);
    const metrics = {
      cpu_percent: toNum(rawM.cpu_percent),
      ram_percent: toNum(rawM.ram_percent),
      ram_used_gb: toNum(rawM.ram_used_gb),
      ram_total_gb: toNum(rawM.ram_total_gb),
      disk_percent: toNum(rawM.disk_percent),
      disk_used_gb: toNum(rawM.disk_used_gb),
      disk_total_gb: toNum(rawM.disk_total_gb),
      total_processes: Math.max(0, Math.round(toNum(rawM.total_processes))),
      per_cpu: Array.isArray(rawM.per_cpu) ? rawM.per_cpu.slice(0, 128).map((v) => toNum(v)) : [],
      boot_time: String(rawM.boot_time || "-"),
      sent_speed_kbps: toNum(rawM.sent_speed_kbps),
      recv_speed_kbps: toNum(rawM.recv_speed_kbps),
      sent_mb: toNum(rawM.sent_mb),
      recv_mb: toNum(rawM.recv_mb),
      timestamp: String(rawM.timestamp || new Date().toISOString().replace("T", " ").slice(0, 19)),
      time_label: String(rawM.time_label || new Date().toTimeString().slice(0, 8))
    };
    const processes = Array.isArray(body.processes) ? body.processes.slice(0, 60) : [];
    const connections = Array.isArray(body.connections) ? body.connections.slice(0, 80) : [];
    const suspiciousPorts = Array.isArray(body.suspicious_ports) ? body.suspicious_ports.slice(0, 30) : [];
    const parentChild = Array.isArray(body.parent_child) ? body.parent_child.slice(0, 40) : [];
    const startupItems = Array.isArray(body.startup_items) ? body.startup_items.slice(0, 30) : [];

    const behavior = evaluateBehavior({
      metrics,
      processes,
      connections,
      suspiciousPorts,
      sims: body.sims || {}
    });

    const snapshot = {
      mode: "live-agent",
      device_id: deviceId,
      device_profile: "agent",
      os_label: String(body.os_label || "Remote OS"),
      hostname: String(body.hostname || deviceId),
      logged_user: body.logged_user || { username: "remote-user", terminal: "Live Agent", login_time: metrics.boot_time || "-" },
      metrics,
      processes,
      connections,
      suspicious_ports: suspiciousPorts,
      parent_child: parentChild,
      startup_items: startupItems,
      behavior,
      baseline_events: defaultEvents()
    };

    agentStore.set(deviceId, { snapshot, receivedAt: Date.now() });
    return res.status(200).send(JSON.stringify({ ok: true, device_id: deviceId, active_agents: listAgents().length }));
  } catch (err) {
    return res.status(400).send(JSON.stringify({ error: "Invalid JSON payload", details: String(err.message || err) }));
  }
};

module.exports.getAgent = getAgent;
module.exports.listAgents = listAgents;
