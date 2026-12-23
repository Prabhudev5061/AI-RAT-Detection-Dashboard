const { buildTelemetrySnapshot, parseSimParams, defaultEvents } = require("./_engine");
const { getAgent, listAgents } = require("./ingest");

module.exports = (req, res) => {
  try {
    const query = req.query || {};
    const sims = parseSimParams(query);
    const agentId = query.agent ? String(query.agent) : "";

    let snapshot;
    if (agentId) {
      const live = getAgent(agentId);
      if (live) {
        snapshot = { ...live.snapshot, available_agents: listAgents() };
        res.setHeader("Content-Type", "application/json; charset=utf-8");
        return res.status(200).send(JSON.stringify(snapshot));
      }
    }

    snapshot = buildTelemetrySnapshot(sims, {
      device: query.device || "auto",
      cores: query.cores,
      ram: query.ram,
      os: query.os
    });
    snapshot.baseline_events = defaultEvents();
    snapshot.available_agents = listAgents();
    res.setHeader("Content-Type", "application/json; charset=utf-8");
    res.status(200).send(JSON.stringify(snapshot));
  } catch (err) {
    res.setHeader("Content-Type", "application/json; charset=utf-8");
    res.status(500).send(JSON.stringify({ error: "Failed to collect telemetry", details: String(err.message || err) }));
  }
};
