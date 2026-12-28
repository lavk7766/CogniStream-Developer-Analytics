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
function buildLiveData(rawOverview, rawActivity, rawContextSwitching, dates) {
  const overview = rawOverview && typeof rawOverview === "object" ? rawOverview : {};
  const activity = rawActivity && typeof rawActivity === "object" ? rawActivity : {};
  const contextSwitching = rawContextSwitching && typeof rawContextSwitching === "object"
    ? rawContextSwitching
    : {};

  const missing = [];
  if (overview.total_events == null) missing.push("total_events");
  if (overview.active_developers == null) missing.push("active_developers");
  if (!Array.isArray(activity.daily)) missing.push("daily");
  if (!Array.isArray(activity.source_totals)) missing.push("source_totals");
  if (contextSwitching.total_switches == null) missing.push("total_switches");
  if (!Array.isArray(contextSwitching.daily)) missing.push("context_switching.daily");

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
  const excludedSourceEvents = totalRows
    .filter((item) => !Object.values(sourceFields).includes(item.source))
    .reduce((sum, item) => sum + toCount(item.events), 0);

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

  const switchRows = (Array.isArray(contextSwitching.daily) ? contextSwitching.daily : [])
    .filter((row) => row && typeof row.date === "string");
  const switchesByDate = new Map(switchRows.map((row) => [row.date, toCount(row.switches)]));
  const switches = dates.map((date) => ({
    date: label(date),
    Switches: switchesByDate.get(date) ?? 0,
  }));

  return {
    daily,
    switches,
    stats,
    missing,
    excludedSourceEvents,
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
        title: "Context Switches",
        metric: toCount(contextSwitching.total_switches).toLocaleString("en-US"),
        description: "Live source changes across GitHub, Slack and VS Code",
      },
    ],
  };
}

export default function App() {
  const [page, setPage] = useState("overview");
  const [filters, setFilters] = useState(defaultFilters);
  const [liveData, setLiveData] = useState(null);
  const [liveError, setLiveError] = useState(null);
  const [attempt, setAttempt] = useState(0);

  const apiFilters = useMemo(
    () => ({
      startDate: filters.startDate,
      endDate: filters.endDate,
      source: page === "sources" || page === "context" ? "all" : filters.source,
      developer: filters.developer,
      project: filters.project,
    }),
    [
      filters.startDate,
      filters.endDate,
      filters.source,
      filters.developer,
      filters.project,
      page,
    ]
  );

  const filterKey = JSON.stringify([
    filters.startDate,
    filters.endDate,
    page === "sources" || page === "context" ? "all" : filters.source,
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

    Promise.all([
      api.overview(apiFilters),
      api.activity(apiFilters),
      api.contextSwitching(apiFilters),
    ])
      .then(([overview, activity, contextSwitching]) => {
        if (cancelled) return;

        const result = buildLiveData(
          overview,
          activity,
          contextSwitching,
          dates
        );

        setLiveData({ key: filterKey, data: result });
        setLiveError(null);
      })
      .catch((error) => {
        if (cancelled) return;
        console.warn("Live analytics unavailable; using mock data.", error);
        setLiveError({
          key: filterKey,
          attempt,
          message: error.message || "Something went wrong.",
        });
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

  const needsApi =
    page === "overview" || page === "activity" || page === "sources" || page === "context";

  const activeLiveData =
    liveData?.key === filterKey ? liveData.data : null;

  const requestError =
    liveError?.key === filterKey && liveError?.attempt === attempt;

  const loadingLive =
    USE_API && needsApi && !requestError && activeLiveData === null;

  const usingLiveData =
    activeLiveData !== null && needsApi && !requestError;

  const showErrorBanner = USE_API && needsApi && requestError;

  const data = usingLiveData ? activeLiveData : mockData;

  let emptyMessage = null;

  if (dates.length === 0) {
    emptyMessage = "The start date must be on or before the end date.";
  } else if (usingLiveData && activeLiveData.isEmpty) {
    emptyMessage = "No live activity for the selected filters.";
  } else if (
    !usingLiveData &&
    !loadingLive &&
    (page === "context" ? switchEvents.length === 0 : events.length === 0) &&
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
          hideSource={page === "sources" || page === "context"}
        />

        {showErrorBanner && (
          <ErrorBanner
            message={liveError.message}
            onRetry={() => setAttempt((a) => a + 1)}
          />
        )}

        {usingLiveData && activeLiveData.missing.length > 0 && (
          <PartialNotice fields={activeLiveData.missing} />
        )}

        {page !== "context" && usingLiveData && activeLiveData.excludedSourceEvents > 0 && (
          <p className="mb-4 rounded-tremor-default border border-blue-200 bg-blue-50 px-4 py-2 text-tremor-label text-blue-800">
            {activeLiveData.excludedSourceEvents.toLocaleString("en-US")} event(s)
            from sources not displayed in this dashboard are excluded from the
            source charts. The Total Events KPI includes all sources.
          </p>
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
              <SourceViews
                filters={filters}
                dayCount={dates.length}
                data={activeLiveData}
                usingLiveData={usingLiveData}
              />
            )}
            {page === "context" && <ContextSwitching data={data} />}
          </>
        )}

        <ProxyNote />
      </main>
    </div>
  );
}
