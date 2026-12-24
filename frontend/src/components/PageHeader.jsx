import MockBadge from "./MockBadge";

export default function PageHeader({
  title,
  subtitle,
  lastUpdated,
  dataMode = "mock",
}) {
  return (
    <div className="flex flex-col sm:flex-row sm:items-end sm:justify-between gap-1 mb-4">
      <div>
        <div className="flex items-center gap-3">
          <h2 className="text-xl md:text-2xl font-semibold text-tremor-content-strong">
            {title}
          </h2>
          <MockBadge dataMode={dataMode} />
        </div>

        {subtitle && (
          <p className="text-tremor-default text-tremor-content">
            {subtitle}
          </p>
        )}
      </div>

      {lastUpdated && (
        <p className="text-tremor-label text-tremor-content">
          Last updated: {lastUpdated}
        </p>
      )}
    </div>
  );
}
