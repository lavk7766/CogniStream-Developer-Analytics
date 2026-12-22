import { Select, SelectItem } from "@tremor/react";
import { filterOptions } from "../data/mockData";

const dateClass =
  "w-full rounded-tremor-default border border-tremor-border bg-white px-3 py-2 text-tremor-default text-tremor-content-emphasis shadow-tremor-input";

export default function FilterBar({ filters, onChange, hideSource = false }) {
  const set = (key) => (value) => onChange({ ...filters, [key]: value });
  const cols = hideSource ? "lg:grid-cols-4" : "lg:grid-cols-5";

  return (
    <div className={`grid grid-cols-1 sm:grid-cols-2 ${cols} gap-3 mb-6`}>
      <input
        type="date"
        className={dateClass}
        value={filters.startDate}
        onChange={(e) => set("startDate")(e.target.value)}
        aria-label="Start date"
      />
      <input
        type="date"
        className={dateClass}
        value={filters.endDate}
        onChange={(e) => set("endDate")(e.target.value)}
        aria-label="End date"
      />
      {!hideSource && (
        <Select value={filters.source} onValueChange={set("source")}>
          <SelectItem value="all">All sources</SelectItem>
          {filterOptions.sources.map((s) => (
            <SelectItem key={s} value={s}>{s}</SelectItem>
          ))}
        </Select>
      )}
      <Select value={filters.developer} onValueChange={set("developer")}>
        <SelectItem value="all">All developers</SelectItem>
        {filterOptions.developers.map((d) => (
          <SelectItem key={d} value={d}>{d}</SelectItem>
        ))}
      </Select>
      <Select value={filters.project} onValueChange={set("project")}>
        <SelectItem value="all">All projects</SelectItem>
        {filterOptions.projects.map((p) => (
          <SelectItem key={p} value={p}>{p}</SelectItem>
        ))}
      </Select>
    </div>
  );
}
