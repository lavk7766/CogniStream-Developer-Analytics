const items = [
  { id: "overview", label: "Overview" },
  { id: "activity", label: "Activity" },
  { id: "context", label: "Context Switching" },
];

export default function Sidebar({ page, onChange }) {
  return (
    <aside className="w-56 shrink-0 min-h-screen bg-white border-r border-tremor-border p-4">
      <h1 className="text-xl font-bold text-tremor-brand-emphasis mb-6">CogniStream</h1>
      <nav className="flex flex-col gap-1">
        {items.map((i) => (
          <button
            key={i.id}
            onClick={() => onChange(i.id)}
            className={`text-left px-3 py-2 rounded-tremor-default text-tremor-default ${
              page === i.id
                ? "bg-tremor-brand-faint text-tremor-brand-emphasis font-medium"
                : "text-tremor-content hover:bg-tremor-background-subtle"
            }`}
          >
            {i.label}
          </button>
        ))}
      </nav>
    </aside>
  );
}
