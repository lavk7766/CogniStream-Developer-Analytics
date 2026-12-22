// Generated mock events. Field names follow the agreed event schema.
// Deterministic (seeded) so the dashboard shows the same numbers on every load.

export const DEVELOPERS = ["DEV01", "DEV02", "DEV03", "DEV04"];
export const PROJECTS = ["PRJ001", "PRJ002"];

const EVENT_TYPES = {
  GitHub: ["commit", "pull_request", "review"],
  Slack: ["message", "thread_reply"],
  "VS Code": ["file_edit", "debug_session"],
};
const WEIGHTS = { GitHub: 0.2, Slack: 0.3, "VS Code": 0.5 };

function mulberry32(seed) {
  return function () {
    let t = (seed += 0x6d2b79f5);
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

const rand = mulberry32(20261221);
const pick = (arr) => arr[Math.floor(rand() * arr.length)];

function pickSource() {
  let r = rand();
  for (const [name, weight] of Object.entries(WEIGHTS)) {
    r -= weight;
    if (r <= 0) return name;
  }
  return "VS Code";
}

function generate() {
  const events = [];
  let id = 1;
  for (let day = 15; day <= 21; day++) {
    const sunday = day === 20;
    for (const dev of DEVELOPERS) {
      const count = (sunday ? 4 : 20) + Math.floor(rand() * (sunday ? 5 : 21));
      for (let i = 0; i < count; i++) {
        const source = pickSource();
        const minutes = 9 * 60 + Math.floor(rand() * 9 * 60);
        const hh = String(Math.floor(minutes / 60)).padStart(2, "0");
        const mm = String(minutes % 60).padStart(2, "0");
        events.push({
          event_id: `EVT${String(id++).padStart(5, "0")}`,
          user_id: dev,
          project_id: pick(PROJECTS),
          source,
          event_type: pick(EVENT_TYPES[source]),
          event_timestamp: `2026-12-${day}T${hh}:${mm}:00Z`,
          duration_seconds: source === "VS Code" ? 60 + Math.floor(rand() * 1740) : null,
        });
      }
    }
  }
  return events.sort((a, b) => a.event_timestamp.localeCompare(b.event_timestamp));
}

export const mockEvents = generate();
