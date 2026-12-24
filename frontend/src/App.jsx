import { useEffect, useMemo, useState } from "react";
import Sidebar from "./components/Sidebar";
import PageHeader from "./components/PageHeader";
import FilterBar from "./components/FilterBar";
import ProxyNote from "./components/ProxyNote";
import EmptyState from "./components/EmptyState";
import LoadingState from "./components/LoadingState";
import ErrorBanner from "./components/ErrorBanner";
import PartialNotice from "./components/PartialNotice";
import Overview from "./pages/Overview";
import Activity from "./pages/Activity";
import SourceViews from "./pages/SourceViews";
import ContextSwitching from "./pages/ContextSwitching";
import { SOURCES } from "./config/sources";
import { lastUpdated } from "./data/mockData";
import { mockEvents } from "./data/mockEvents";
import { api, USE_API } from "./services/api";
import {
  buildKpis,
  contextSwitchesDaily,
  dailyActivity,
  datesBetween,
  filterEvents,
  label,
  sourceStats,
} from "./utils/analytics";

const sourceNames = SOURCES.map((s) => s.name);

const sourceFields = {
  GitHub: "github",
  Slack: "slack",
  "VS Code": "vscode",
};

const pages = {
  overview: {
    title: "Overview",
    subtitle: "KPI cards and activity trends for the selected filters",
  },
  activity: {
    title: "Activity",
    subtitle: "How events split across GitHub, Slack and VS Code",
  },
  sources: {
    title: "Source Views",
    subtitle: "Activity in detail for each source",
  },
  context: {
    title: "Context Switching",
    subtitle: "Activity-based context-switching trend",
  },
};

const defaultFilters = {
  startDate: "2026-12-15",
  endDate: "2026-12-21",
  source: "all",
  developer: "all",
  project: "all",
};

const toCount = (value) => {
  const n = Number(value);
  return Number.isFinite(n) ? n : 0;
};

function formatUpdated(iso) {
  if (typeof iso !== "string" || iso === "") return "not available";
  return `${iso.replace("T", " ").slice(0, 16)} UTC`;
}

// Turns the API responses into the shape the pages use.
// Tolerates null, missing or malformed fields and reports what was missing.
function buildLiveData(rawOverview, rawActivity, dates, mockSwitches) {
  const overview = rawOverview && typeof rawOverview === "object" ? rawOverview : {};
  const activity = rawActivity && typeof rawActivity === "object" ? rawActivity : {};

  const missing = [];
  if (overview.total_events == null) missing.push("total_events");
  if (overview.active_developers == null) missing.push("active_developers");
  if (!Array.isArray(activity.daily)) missing.push("daily");
  if (!Array.isArray(activity.source_totals)) missing.push("source_totals");

  const dailyRows = (Array.isArray(activity.daily) ? activity.daily : []).filter(
    (row) => row && typeof row.date === "string"
  );
  const dailyByDate = new Map(dailyRows.map((row) => [row.date, row]));

  const daily = dates.map((date) => {
    const row = dailyByDate.get(date) || {};

    return {
      date: label(date),
      GitHub: toCount(row.github),
      Slack: toCount(row.slack),
      "VS Code": toCount(row.vscode),
    };
  });

  const totalRows = (Array.isArray(activity.source_totals) ? activity.source_totals : []).filter(
    (item) => item && typeof item.source === "string"
  );
  const sourceTotals = new Map(totalRows.map((item) => [item.source, toCount(item.events)]));

  const totals = sourceNames.map((name) => {
    const field = sourceFields[name];
    const dailyTotal = daily.reduce((sum, row) => sum + row[name], 0);

    return {
      name,
      events: sourceTotals.get(field) ?? dailyTotal,
    };
  });

  const totalSourceEvents = totals.reduce(
    (sum, item) => sum + item.events,
    0
  );

  const stats = totals.map((item) => {
    const peak = [...daily].sort(
      (a, b) => b[item.name] - a[item.name]
    )[0];

    return {
      name: item.name,
      events: item.events,
      share: totalSourceEvents ? item.events / totalSourceEvents : 0,
      avgPerDay: dates.length ? item.events / dates.length : 0,
      peakDay: peak && peak[item.name] > 0 ? peak.date : "-",
    };
  });

  const mockSwitchKpi = buildKpis([], mockSwitches)[2];

  return {
    daily,
    switches: mockSwitches,
    stats,
    missing,
    isEmpty: toCount(overview.total_events) === 0 && totalSourceEvents === 0,
    lastUpdated: formatUpdated(overview.last_updated),
    kpis: [
      {
        title: "Total Events",
        metric: toCount(overview.total_events).toLocaleString("en-US"),
        description: "Live events matching the selected filters",
      },
      {
        title: "Active Developers",
        metric: toCount(overview.active_developers).toLocaleString("en-US"),
        description: "Developers with at least one recorded event",
      },
      {
        ...mockSwitchKpi,
        description: "Mock estimate; not supplied by the backend yet",
      },
    ],
  };
}

export default function App() {
  const [page, setPage] = useState("overview");
  const [filters, setFilters] = useState(defaultFilters);
  const [liveData, setLiveData] = useState(null);
  const [liveStatus, setLiveStatus] = useState(USE_API ? "loading" : "off");
  const [liveError, setLiveError] = useState(null);
  const [attempt, setAttempt] = useState(0);

  const apiFilters = useMemo(
    () => ({
      startDate: filters.startDate,
      endDate: filters.endDate,
      source: filters.source,
      developer: filters.developer,
      project: filters.project,
    }),
    [
      filters.startDate,
      filters.endDate,
      filters.source,
      filters.developer,
      filters.project,
    ]
  );

  const filterKey = JSON.stringify([
    filters.startDate,
    filters.endDate,
    filters.source,
    filters.developer,
    filters.project,
  ]);

  const dates = useMemo(
    () => datesBetween(filters.startDate, filters.endDate),
    [filters.startDate, filters.endDate]
  );

  const events = useMemo(
    () => filterEvents(mockEvents, filters),
    [filters]
  );

  // Context switches need all sources, so the source filter is not applied.
  const switchEvents = useMemo(
    () => filterEvents(mockEvents, { ...filters, source: "all" }),
    [filters]
  );

  const mockData = useMemo(() => {
    const daily = dailyActivity(events, dates, sourceNames);
    const switches = contextSwitchesDaily(switchEvents, dates);

    return {
      daily,
      switches,
      stats: sourceStats(events, sourceNames, dates.length),
      kpis: buildKpis(events, switches),
    };
  }, [events, switchEvents, dates]);

  useEffect(() => {
    if (!USE_API || dates.length === 0) return undefined;

    let cancelled = false;
    setLiveStatus("loading");
    setLiveError(null);

    Promise.all([
      api.overview(apiFilters),
      api.activity(apiFilters),
    ])
      .then(([overview, activity]) => {
        if (cancelled) return;

        const result = buildLiveData(
          overview,
          activity,
          dates,
          mockData.switches
        );

        setLiveData({ key: filterKey, data: result });
        setLiveStatus("live");
      })
      .catch((error) => {
        if (cancelled) return;
        console.warn("Live analytics unavailable; using mock data.", error);
        setLiveError(error.message || "Something went wrong.");
        setLiveStatus("error");
      });

    return () => {
      cancelled = true;
    };
  }, [
    apiFilters,
    dates,
    mockData.switches,
    filterKey,
    attempt,
  ]);

  const needsApi = page === "overview" || page === "activity";

  const activeLiveData =
    liveData?.key === filterKey ? liveData.data : null;

  const loadingLive =
    USE_API && needsApi && liveStatus !== "error" && activeLiveData === null;

  const usingLiveData =
    activeLiveData !== null && needsApi && liveStatus !== "error";

  const showErrorBanner = USE_API && needsApi && liveStatus === "error";

  const data = usingLiveData ? activeLiveData : mockData;

  let emptyMessage = null;

  if (dates.length === 0) {
    emptyMessage = "The start date must be on or before the end date.";
  } else if (usingLiveData && activeLiveData.isEmpty) {
    emptyMessage = "No live activity for the selected filters.";
  } else if (
    !usingLiveData &&
    !loadingLive &&
    events.length === 0 &&
    page !== "sources"
  ) {
    emptyMessage = "No activity for the selected filters.";
  }

  const updatedAt = usingLiveData ? activeLiveData.lastUpdated : lastUpdated;

  return (
    <div className="flex flex-col md:flex-row min-h-screen">
      <Sidebar page={page} onChange={setPage} />

      <main className="flex-1 min-w-0 p-4 md:p-8">
        <PageHeader
          {...pages[page]}
          lastUpdated={updatedAt}
          dataMode={usingLiveData ? "live" : "mock"}
        />

        <FilterBar
          filters={filters}
          onChange={setFilters}
          hideSource={page === "sources"}
        />

        {showErrorBanner && (
          <ErrorBanner
            message={liveError}
            onRetry={() => setAttempt((a) => a + 1)}
          />
        )}

        {usingLiveData && activeLiveData.missing.length > 0 && (
          <PartialNotice fields={activeLiveData.missing} />
        )}

        {emptyMessage ? (
          <EmptyState message={emptyMessage} />
        ) : loadingLive ? (
          <LoadingState />
        ) : (
          <>
            {page === "overview" && <Overview data={data} />}
            {page === "activity" && <Activity data={data} />}
            {page === "sources" && (
              <SourceViews filters={filters} dayCount={dates.length} />
            )}
            {page === "context" && <ContextSwitching data={data} />}
          </>
        )}

        <ProxyNote />
      </main>
    </div>
  );
}
