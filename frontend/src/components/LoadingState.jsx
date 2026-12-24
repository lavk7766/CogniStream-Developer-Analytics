export default function LoadingState() {
  return (
    <div className="space-y-6" role="status" aria-label="Loading dashboard data">
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {[0, 1, 2].map((i) => (
          <div key={i} className="h-28 rounded-tremor-default bg-gray-200 animate-pulse" />
        ))}
      </div>
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {[0, 1].map((i) => (
          <div key={i} className="h-72 rounded-tremor-default bg-gray-200 animate-pulse" />
        ))}
      </div>
      <p className="text-center text-tremor-default text-tremor-content">Loading data...</p>
    </div>
  );
}
