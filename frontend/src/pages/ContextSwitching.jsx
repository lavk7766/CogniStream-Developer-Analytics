import { LineChart } from "@tremor/react";
import ChartCard from "../components/ChartCard";

export default function ContextSwitching({ data }) {
  return (
    <ChartCard
      title="Context-switching trend"
      description="Live count of source changes between consecutive events for the same developer on the same day. Includes GitHub, Slack and VS Code; Jira is excluded. This is an activity-based proxy, not a measure of mental state."
    >
      <LineChart
        className="h-80"
        data={data.switches}
        index="date"
        categories={["Switches"]}
        colors={["rose"]}
        yAxisWidth={48}
      />
    </ChartCard>
  );
}
