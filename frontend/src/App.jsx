import { useState } from "react";
import Sidebar from "./components/Sidebar";
import Overview from "./pages/Overview";
import Activity from "./pages/Activity";
import ContextSwitching from "./pages/ContextSwitching";

const titles = { overview: "Overview", activity: "Activity", context: "Context Switching" };

export default function App() {
  const [page, setPage] = useState("overview");
  return (
    <div className="flex">
      <Sidebar page={page} onChange={setPage} />
      <main className="flex-1 p-8">
        <h2 className="text-2xl font-semibold text-tremor-content-strong mb-6">{titles[page]}</h2>
        {page === "overview" && <Overview />}
        {page === "activity" && <Activity />}
        {page === "context" && <ContextSwitching />}
      </main>
    </div>
  );
}
