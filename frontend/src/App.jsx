import { useState } from "react";
import Sidebar from "./components/Sidebar";
import Overview from "./pages/Overview";
import Activity from "./pages/Activity";
import ContextSwitching from "./pages/ContextSwitching";

const titles = { overview: "Overview", activity: "Activity", context: "Context Switching" };

export default function App() {
  const [page, setPage] = useState("overview");
  return (
    <div className="flex flex-col md:flex-row min-h-screen">
      <Sidebar page={page} onChange={setPage} />
      <main className="flex-1 min-w-0 p-4 md:p-8">
        <h2 className="text-xl md:text-2xl font-semibold text-tremor-content-strong mb-4 md:mb-6">
          {titles[page]}
        </h2>
        {page === "overview" && <Overview />}
        {page === "activity" && <Activity />}
        {page === "context" && <ContextSwitching />}
      </main>
    </div>
  );
}
