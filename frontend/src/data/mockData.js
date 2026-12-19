export const kpis = [
  { title: "Total Events", metric: "48,230", delta: "12.3%", deltaType: "moderateIncrease" },
  { title: "Active Developers", metric: "24", delta: "4.2%", deltaType: "unchanged" },
  { title: "Context Switches", metric: "1,284", delta: "8.1%", deltaType: "moderateDecrease" },
];

export const dailyEvents = [
  { date: "Mon", GitHub: 1200, Slack: 2100, Jira: 640, "VS Code": 3400 },
  { date: "Tue", GitHub: 1450, Slack: 1900, Jira: 700, "VS Code": 3800 },
  { date: "Wed", GitHub: 1100, Slack: 2400, Jira: 820, "VS Code": 3100 },
  { date: "Thu", GitHub: 1600, Slack: 2000, Jira: 560, "VS Code": 4200 },
  { date: "Fri", GitHub: 1350, Slack: 2600, Jira: 900, "VS Code": 3600 },
  { date: "Sat", GitHub: 600, Slack: 800, Jira: 200, "VS Code": 1500 },
];

export const contextSwitches = [
  { date: "Mon", Switches: 210 },
  { date: "Tue", Switches: 185 },
  { date: "Wed", Switches: 260 },
  { date: "Thu", Switches: 170 },
  { date: "Fri", Switches: 230 },
  { date: "Sat", Switches: 90 },
];

export const sourceShare = [
  { name: "VS Code", events: 19600 },
  { name: "Slack", events: 11800 },
  { name: "GitHub", events: 7300 },
  { name: "Jira", events: 3830 },
];

export const lastUpdated = "2026-12-19 09:00 UTC";

export const filterOptions = {
  sources: ["GitHub", "Slack", "Jira", "VS Code"],
  developers: ["DEV01", "DEV02", "DEV03", "DEV04"],
  projects: ["PRJ001", "PRJ002"],
};
