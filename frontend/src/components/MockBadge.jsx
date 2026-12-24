export default function MockBadge({ dataMode = "mock" }) {
  const isLive = dataMode === "live";

  return (
    <span
      className={`inline-block rounded-full border px-2 py-0.5 text-tremor-label font-medium ${
        isLive
          ? "border-emerald-300 bg-emerald-50 text-emerald-800"
          : "border-amber-300 bg-amber-50 text-amber-800"
      }`}
    >
      {isLive ? "Live API" : "Mock data"}
    </span>
  );
}
