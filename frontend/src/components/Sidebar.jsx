import { useState } from "react";

const items = [
  { id: "overview", label: "Overview" },
  { id: "activity", label: "Activity" },
  { id: "sources", label: "Source Views" },
  { id: "context", label: "Context Switching" },
];

export default function Sidebar({ page, onChange }) {
  const [open, setOpen] = useState(false);

  const select = (id) => {
    onChange(id);
    setOpen(false);
  };

  return (
    <aside className="w-full md:w-56 md:shrink-0 md:min-h-screen bg-white border-b md:border-b-0 md:border-r border-tremor-border">
      <div className="flex items-center justify-between px-4 py-3 md:py-4">
        <h1 className="text-xl font-bold text-tremor-brand-emphasis">CogniStream</h1>
        <button
          className="md:hidden px-3 py-1.5 rounded-tremor-default border border-tremor-border text-tremor-default text-tremor-content-emphasis"
          onClick={() => setOpen(!open)}
          aria-expanded={open}
          aria-label="Toggle navigation menu"
        >
          {open ? "Close" : "Menu"}
        </button>
      </div>
      <nav className={`${open ? "flex" : "hidden"} md:flex flex-col gap-1 px-4 pb-4`}>
        {items.map((i) => (
          <button
            key={i.id}
            onClick={() => select(i.id)}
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
