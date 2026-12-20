import { useState } from "react";
import Sidebar from "./components/Sidebar";
import PageHeader from "./components/PageHeader";
import FilterBar from "./components/FilterBar";
import ProxyNote from "./components/ProxyNote";
import Overview from "./pages/Overview";
import Activity from "./pages/Activity";
import ContextSwitching from "./pages/ContextSwitching";
import { lastUpdated } from "./data/mockData";

const pages = {
  overview: { title: "Overview", subtitle: "KPI cards and activity trends for the selected filters" },
  activity: { title: "Activity", subtitle: "How events split across GitHub, Slack and VS Code" },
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
  // Source filtering is connected; other filters await supporting API fields.
  const [filters, setFilters] = useState(defaultFilters);

  return (
    <div className="flex flex-col md:flex-row min-h-screen">
      <Sidebar page={page} onChange={setPage} />
      <main className="flex-1 min-w-0 p-4 md:p-8">
        <PageHeader {...pages[page]} lastUpdated={lastUpdated} />
        <FilterBar filters={filters} onChange={setFilters} />
        {page === "overview" && <Overview source={filters.source} />}
        {page === "activity" && <Activity source={filters.source} />}
        {page === "context" && <ContextSwitching />}
        <ProxyNote />
      </main>
    </div>
  );
}
