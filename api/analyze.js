const { evaluateBehavior, buildTelemetrySnapshot, parseSimParams } = require("./_engine");

module.exports = (req, res) => {
  try {
    const payload = typeof req.body === "string" ? JSON.parse(req.body || "{}") : req.body || {};
    const sims = parseSimParams(payload.sims || req.query || {});
    const snapshot = buildTelemetrySnapshot(sims, { cores: payload.cores ?? req.query?.cores });
    const analysis = evaluateBehavior({
      metrics: payload.metrics || snapshot.metrics,
      processes: payload.processes || snapshot.processes,
      connections: payload.connections || snapshot.connections,
      suspiciousPorts: payload.suspicious_ports || snapshot.suspicious_ports,
      sims
    });
    res.setHeader("Content-Type", "application/json; charset=utf-8");
    res.status(200).send(JSON.stringify(analysis));
  } catch (err) {
    res.setHeader("Content-Type", "application/json; charset=utf-8");
    res.status(400).send(JSON.stringify({ error: "Invalid analysis payload", details: String(err.message || err) }));
  }
};
