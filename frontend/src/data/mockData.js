import { SOURCES } from "../config/sources";

const sourceNames = SOURCES.map((s) => s.name);

export const dailyEvents = [
  { date: "Mon", GitHub: 1200, Slack: 2100, "VS Code": 3400 },
  { date: "Tue", GitHub: 1450, Slack: 1900, "VS Code": 3800 },
  { date: "Wed", GitHub: 1100, Slack: 2400, "VS Code": 3100 },
  { date: "Thu", GitHub: 1600, Slack: 2000, "VS Code": 4200 },
  { date: "Fri", GitHub: 1350, Slack: 2600, "VS Code": 3600 },
  { date: "Sat", GitHub: 600, Slack: 800, "VS Code": 1500 },
];

export const contextSwitches = [
  { date: "Mon", Switches: 210 },
  { date: "Tue", Switches: 185 },
  { date: "Wed", Switches: 260 },
  { date: "Thu", Switches: 170 },
  { date: "Fri", Switches: 230 },
  { date: "Sat", Switches: 90 },
];

export const sourceShare = sourceNames.map((name) => ({
  name,
  events: dailyEvents.reduce((sum, row) => sum + (row[name] ?? 0), 0),
}));

export const lastUpdated = "2026-12-19 09:00 UTC";

export const filterOptions = {
  sources: sourceNames,
  developers: ["DEV01", "DEV02", "DEV03", "DEV04"],
  projects: ["PRJ001", "PRJ002"],
};

const fmt = (n) => n.toLocaleString("en-US");
const totalEvents = sourceShare.reduce((sum, s) => sum + s.events, 0);
const totalSwitches = contextSwitches.reduce((sum, r) => sum + r.Switches, 0);

// KPI values are calculated from the mock data above so they always match the charts.
export const kpis = [
  { title: "Total Events", metric: fmt(totalEvents), delta: "12.3%", deltaType: "moderateIncrease" },
  { title: "Active Developers", metric: fmt(filterOptions.developers.length), delta: "4.2%", deltaType: "unchanged" },
  { title: "Context Switches", metric: fmt(totalSwitches), delta: "8.1%", deltaType: "moderateDecrease" },
];


// Return chart and KPI values for the selected activity source.
export function getDashboardData(source = "all") {
  const selectedSources =
    source === "all" ? SOURCES : SOURCES.filter((item) => item.name === source);

  const selectedEvents = dailyEvents.map((row) => ({
    date: row.date,
    ...Object.fromEntries(
      selectedSources.map((item) => [item.name, row[item.name] ?? 0])
    ),
  }));

  const selectedSourceShare = selectedSources.map((item) => ({
    name: item.name,
    events: dailyEvents.reduce(
      (sum, row) => sum + (row[item.name] ?? 0),
      0
    ),
  }));

  const totalEvents = selectedSourceShare.reduce(
    (sum, item) => sum + item.events,
    0
  );

  return {
    events: selectedEvents,
    sourceShare: selectedSourceShare,
    sources: selectedSources,
    kpis: [
      {
        title: "Total Events",
        metric: fmt(totalEvents),
        description: "Across selected activity sources",
      },
      {
        title: "Active Developers",
        metric: fmt(filterOptions.developers.length),
        description: "Mock developer count; not source-filtered",
      },
      {
        title: "Context Switches",
        metric: fmt(totalSwitches),
        description: "Across all activity sources",
      },
    ],
  };
}
