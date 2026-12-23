const {
  buildTelemetrySnapshot,
  parseSimParams,
  defaultEvents,
  buildProcessesCsv,
  buildConnectionsCsv,
  buildPdfReport
} = require("./_engine");
const { getAgent } = require("./ingest");

module.exports = (req, res) => {
  try {
    const query = req.query || {};
    const format = String(query.format || "pdf").toLowerCase();
    const sims = parseSimParams(query);
    const live = query.agent ? getAgent(String(query.agent)) : null;
    const snapshot = live
      ? live.snapshot
      : buildTelemetrySnapshot(sims, {
          device: query.device || "auto",
          cores: query.cores,
          ram: query.ram,
          os: query.os
        });
    const stamp = new Date().toISOString().replace(/[-:T]/g, "").slice(0, 14);

    if (format === "processes") {
      const csv = buildProcessesCsv(snapshot.processes);
      res.setHeader("Content-Type", "text/csv; charset=utf-8");
      res.setHeader("Content-Disposition", `attachment; filename="Processes_${stamp}.csv"`);
      return res.status(200).send(csv);
    }

    if (format === "connections") {
      const csv = buildConnectionsCsv(snapshot.connections);
      res.setHeader("Content-Type", "text/csv; charset=utf-8");
      res.setHeader("Content-Disposition", `attachment; filename="Network_Sockets_${stamp}.csv"`);
      return res.status(200).send(csv);
    }

    const events = defaultEvents();
    if (sims.camera) {
      events.unshift({ timestamp: snapshot.metrics.timestamp, event_type: "Camera Accessed", severity: "High", process_name: "simulated_camera_feed.exe", description: "Webcam / Camera actively capturing" });
    }
    if (sims.mic) {
      events.unshift({ timestamp: snapshot.metrics.timestamp, event_type: "Microphone Accessed", severity: "Medium", process_name: "simulated_audio_listener.exe", description: "Microphone audio recording in progress" });
    }
    if (sims.remote) {
      events.unshift({ timestamp: snapshot.metrics.timestamp, event_type: "Remote Desktop Active", severity: "Critical", process_name: "AnyDesk.exe", description: "Remote Desktop / Screen Access active" });
    }
    if (sims.rat) {
      events.unshift({ timestamp: snapshot.metrics.timestamp, event_type: "Port Anomaly", severity: "High", process_name: "svchost_updater.exe", description: "Suspicious RAT/C2 port 4444 active" });
    }

    const pdfBuffer = buildPdfReport(snapshot, events);
    res.setHeader("Content-Type", "application/pdf");
    res.setHeader("Content-Disposition", `attachment; filename="Security_Report_${stamp}.pdf"`);
    return res.status(200).send(pdfBuffer);
  } catch (err) {
    res.setHeader("Content-Type", "application/json; charset=utf-8");
    res.status(500).send(JSON.stringify({ error: "Report generation failed", details: String(err.message || err) }));
  }
};
