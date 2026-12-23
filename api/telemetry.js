const { buildTelemetrySnapshot, parseSimParams, defaultEvents } = require("./_engine");

module.exports = (req, res) => {
  try {
    const query = req.query || {};
    const sims = parseSimParams(query);
    const snapshot = buildTelemetrySnapshot(sims, { cores: query.cores });
    snapshot.baseline_events = defaultEvents();
    res.setHeader("Content-Type", "application/json; charset=utf-8");
    res.status(200).send(JSON.stringify(snapshot));
  } catch (err) {
    res.setHeader("Content-Type", "application/json; charset=utf-8");
    res.status(500).send(JSON.stringify({ error: "Failed to collect telemetry", details: String(err.message || err) }));
  }
};
