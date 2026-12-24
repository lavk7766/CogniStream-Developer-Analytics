import { Button } from "@tremor/react";

export default function ErrorBanner({ message, onRetry }) {
  return (
    <div
      className="mb-4 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-2 rounded-tremor-default border border-red-300 bg-red-50 px-4 py-3"
      role="alert"
    >
      <p className="text-tremor-default text-red-800">
        Live API unavailable ({String(message).replace(/[.]$/, "")}). Showing mock data instead.
      </p>
      <Button size="xs" variant="secondary" onClick={onRetry}>Try again</Button>
    </div>
  );
}
