import { useMemo, useState } from "react";
import Sidebar from "./components/Sidebar";
import PageHeader from "./components/PageHeader";
import FilterBar from "./components/FilterBar";
import ProxyNote from "./components/ProxyNote";
import EmptyState from "./components/EmptyState";
import Overview from "./pages/Overview";
import Activity from "./pages/Activity";
import SourceViews from "./pages/SourceViews";
import ContextSwitching from "./pages/ContextSwitching";
import { SOURCES } from "./config/sources";
import { lastUpdated } from "./data/mockData";
import { mockEvents } from "./data/mockEvents";
import {
  buildKpis,
  contextSwitchesDaily,
  dailyActivity,
  datesBetween,
  filterEvents,
  sourceStats,
} from "./utils/analytics";

const sourceNames = SOURCES.map((s) => s.name);

const pages = {
  overview: { title: "Overview", subtitle: "KPI cards and activity trends for the selected filters" },
  activity: { title: "Activity", subtitle: "How events split across GitHub, Slack and VS Code" },
  sources: { title: "Source Views", subtitle: "Activity in detail for each source" },
  context: { title: "Context Switching", subtitle: "Activity-based context-switching trend" },
};

const defaultFilters = {
  startDate: "2026-12-15",
  endDate: "2026-12-21",
  source: "all",
  developer: "all",
  project: "all",
};

export default function App() {
  const [page, setPage] = useState("overview");
  const [filters, setFilters] = useState(defaultFilters);

  const dates = useMemo(() => datesBetween(filters.startDate, filters.endDate), [filters.startDate, filters.endDate]);
  const events = useMemo(() => filterEvents(mockEvents, filters), [filters]);
  // Context switches need all sources, so the source filter is not applied to them.
  const switchEvents = useMemo(() => filterEvents(mockEvents, { ...filters, source: "all" }), [filters]);

  const data = useMemo(() => {
    const daily = dailyActivity(events, dates, sourceNames);
    const switches = contextSwitchesDaily(switchEvents, dates);
    return {
      daily,
      switches,
      stats: sourceStats(events, sourceNames, dates.length),
      kpis: buildKpis(events, switches),
    };
  }, [events, switchEvents, dates]);

  let emptyMessage = null;
  if (dates.length === 0) emptyMessage = "The start date must be on or before the end date.";
  else if (events.length === 0 && page !== "sources") emptyMessage = "No activity for the selected filters.";

  return (
    <div className="flex flex-col md:flex-row min-h-screen">
      <Sidebar page={page} onChange={setPage} />
      <main className="flex-1 min-w-0 p-4 md:p-8">
        <PageHeader {...pages[page]} lastUpdated={lastUpdated} />
        <FilterBar filters={filters} onChange={setFilters} hideSource={page === "sources"} />
        {emptyMessage ? (
          <EmptyState message={emptyMessage} />
        ) : (
          <>
            {page === "overview" && <Overview data={data} />}
            {page === "activity" && <Activity data={data} />}
            {page === "sources" && <SourceViews filters={filters} dayCount={dates.length} />}
            {page === "context" && <ContextSwitching data={data} />}
          </>
        )}
        <ProxyNote />
      </main>
    </div>
  );
}
