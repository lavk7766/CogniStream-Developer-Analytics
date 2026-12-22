// All dashboard numbers are calculated here from event records.
// When the FastAPI endpoints are ready, the data source changes, not the pages.

const MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
const dateOf = (e) => e.event_timestamp.slice(0, 10);

export function label(iso) {
  const [, month, day] = iso.split("-");
  return `${Number(day)} ${MONTHS[Number(month) - 1]}`;
}

export function datesBetween(start, end) {
  const out = [];
  const cur = new Date(`${start}T00:00:00Z`);
  const last = new Date(`${end}T00:00:00Z`);
  while (cur <= last && out.length < 366) {
    out.push(cur.toISOString().slice(0, 10));
    cur.setUTCDate(cur.getUTCDate() + 1);
  }
  return out;
}

export function filterEvents(events, f) {
  return events.filter((e) => {
    const d = dateOf(e);
    if (f.startDate && d < f.startDate) return false;
    if (f.endDate && d > f.endDate) return false;
    if (f.source !== "all" && e.source !== f.source) return false;
    if (f.developer !== "all" && e.user_id !== f.developer) return false;
    if (f.project !== "all" && e.project_id !== f.project) return false;
    return true;
  });
}

export function dailyActivity(events, dates, sourceNames) {
  const rows = new Map(
    dates.map((d) => [d, Object.fromEntries([["date", label(d)], ...sourceNames.map((n) => [n, 0])])])
  );
  for (const e of events) {
    const row = rows.get(dateOf(e));
    if (row && sourceNames.includes(e.source)) row[e.source] += 1;
  }
  return [...rows.values()];
}

// Working definition (pending team confirmation): a context switch is a change of
// source between two consecutive events by the same developer on the same day.
export function contextSwitchesDaily(events, dates) {
  const counts = Object.fromEntries(dates.map((d) => [d, 0]));
  const byUser = {};
  for (const e of events) (byUser[e.user_id] ||= []).push(e);
  for (const list of Object.values(byUser)) {
    list.sort((a, b) => a.event_timestamp.localeCompare(b.event_timestamp));
    for (let i = 1; i < list.length; i++) {
      const prev = list[i - 1];
      const cur = list[i];
      if (prev.source !== cur.source && dateOf(prev) === dateOf(cur) && dateOf(cur) in counts) {
        counts[dateOf(cur)] += 1;
      }
    }
  }
  return dates.map((d) => ({ date: label(d), Switches: counts[d] }));
}

export function sourceStats(events, sourceNames, dayCount) {
  const own = sourceNames.map((name) => ({ name, list: events.filter((e) => e.source === name) }));
  const total = own.reduce((sum, o) => sum + o.list.length, 0);
  return own.map(({ name, list }) => {
    const perDay = {};
    for (const e of list) perDay[dateOf(e)] = (perDay[dateOf(e)] || 0) + 1;
    const peak = Object.entries(perDay).sort((a, b) => b[1] - a[1])[0];
    return {
      name,
      events: list.length,
      share: total ? list.length / total : 0,
      avgPerDay: dayCount ? list.length / dayCount : 0,
      peakDay: peak ? label(peak[0]) : "-",
    };
  });
}

export function buildKpis(events, switchRows) {
  const fmt = (n) => n.toLocaleString("en-US");
  const switches = switchRows.reduce((sum, r) => sum + r.Switches, 0);
  return [
    { title: "Total Events", metric: fmt(events.length), description: "Events matching the selected filters" },
    { title: "Active Developers", metric: fmt(new Set(events.map((e) => e.user_id)).size), description: "Developers with at least one event" },
    { title: "Context Switches", metric: fmt(switches), description: "Source changes between consecutive events (proxy)" },
  ];
}

export function eventTypeBreakdown(events) {
  const counts = {};
  for (const e of events) counts[e.event_type] = (counts[e.event_type] || 0) + 1;
  return Object.entries(counts)
    .sort((a, b) => b[1] - a[1])
    .map(([type, n]) => ({ type: type.replace(/_/g, " "), Events: n }));
}

// Events per UTC hour of the day (mock data covers 09:00 to 17:59).
export function hourlyActivity(events) {
  const counts = {};
  for (const e of events) {
    const h = e.event_timestamp.slice(11, 13);
    counts[h] = (counts[h] || 0) + 1;
  }
  return Array.from({ length: 9 }, (_, i) => {
    const h = String(9 + i).padStart(2, "0");
    return { hour: `${h}:00`, Events: counts[h] || 0 };
  });
}

export function developerBreakdown(events, developers) {
  return developers.map((d) => ({
    developer: d,
    Events: events.filter((e) => e.user_id === d).length,
  }));
}

export function comparisonByDeveloper(events, developers, sourceNames) {
  return developers.map((d) => ({
    developer: d,
    ...Object.fromEntries(
      sourceNames.map((n) => [n, events.filter((e) => e.user_id === d && e.source === n).length])
    ),
  }));
}

// Only events with a recorded duration_seconds are counted (missing duration stays null).
export function durationStats(events) {
  const withDuration = events.filter((e) => e.duration_seconds != null);
  const totalSeconds = withDuration.reduce((sum, e) => sum + e.duration_seconds, 0);
  return {
    count: withDuration.length,
    avgMinutes: withDuration.length ? totalSeconds / withDuration.length / 60 : 0,
  };
}
