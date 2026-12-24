// Fake CogniStream API for testing the dashboard states without the real backend.
// Usage: node dev-tools/fake-api.mjs [mode] [port]
// Modes: ok (default), slow, empty, error, partial, null
import http from "node:http";

const mode = process.argv[2] || "ok";
const port = Number(process.argv[3] || 8000);
const SOURCES = ["github", "slack", "vscode"];
const BASE = { github: 20, slack: 35, vscode: 60 };

function datesBetween(start, end) {
  const out = [];
  const cur = new Date(`${start}T00:00:00Z`);
  const last = new Date(`${end}T00:00:00Z`);
  while (cur <= last && out.length < 366) {
    out.push(cur.toISOString().slice(0, 10));
    cur.setUTCDate(cur.getUTCDate() + 1);
  }
  return out;
}

function build(params) {
  const start = params.get("start_date") || "2026-12-15";
  const end = params.get("end_date") || "2026-12-21";
  const source = (params.get("source") || "").toLowerCase();
  const user = params.get("user_id");
  const project = params.get("project_id");

  if (source && !SOURCES.includes(source)) {
    return { status: 400, body: { detail: "Unsupported source. Use github, slack or vscode." } };
  }
  if (start > end) {
    return { status: 400, body: { detail: "start_date cannot be after end_date." } };
  }

  const scale = (user ? 0.25 : 1) * (project ? 0.5 : 1);
  const active = SOURCES.filter((s) => !source || s === source);
  const daily = datesBetween(start, end).map((date, i) => {
    const row = { date };
    for (const s of active) {
      row[s] = Math.round(BASE[s] * scale * (0.7 + ((i * 7 + s.length * 3) % 5) / 10));
    }
    return row;
  });
  const sourceTotals = active.map((s) => ({
    source: s,
    events: daily.reduce((sum, row) => sum + (row[s] || 0), 0),
  }));
  const total = sourceTotals.reduce((sum, t) => sum + t.events, 0);

  return {
    status: 200,
    overview: { total_events: total, active_developers: user ? 1 : 4, last_updated: "2026-12-21T17:59:00" },
    activity: { daily, source_totals: sourceTotals },
  };
}

const server = http.createServer(async (req, res) => {
  const url = new URL(req.url, `http://localhost:${port}`);
  const headers = { "Content-Type": "application/json", "Access-Control-Allow-Origin": "*" };
  const send = (status, body) => {
    res.writeHead(status, headers);
    res.end(JSON.stringify(body));
  };

  if (req.method === "OPTIONS") {
    res.writeHead(204, { ...headers, "Access-Control-Allow-Headers": "*" });
    return res.end();
  }
  if (mode === "slow") await new Promise((resolve) => setTimeout(resolve, 3000));

  if (url.pathname === "/health") return send(200, { status: "ok" });

  if (url.pathname.startsWith("/api/v1/analytics/")) {
    if (mode === "error") return send(500, { detail: "Simulated server error" });
    const built = build(url.searchParams);
    if (built.status !== 200) return send(built.status, built.body);

    if (url.pathname.endsWith("/overview")) {
      if (mode === "empty") return send(200, { total_events: 0, active_developers: 0, last_updated: null });
      if (mode === "partial") return send(200, { total_events: built.overview.total_events });
      if (mode === "null") return send(200, null);
      return send(200, built.overview);
    }
    if (url.pathname.endsWith("/activity")) {
      if (mode === "empty") return send(200, { daily: [], source_totals: [] });
      if (mode === "partial") {
        return send(200, { daily: built.activity.daily.map((row, i) => (i % 2 ? { date: row.date } : row)) });
      }
      if (mode === "null") return send(200, null);
      return send(200, built.activity);
    }
  }
  return send(404, { detail: "Not found" });
});

server.listen(port, () => {
  console.log(`Fake CogniStream API (mode: ${mode}) listening on http://localhost:${port}`);
});
