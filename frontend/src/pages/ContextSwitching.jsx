import { LineChart } from "@tremor/react";
import ChartCard from "../components/ChartCard";

export default function ContextSwitching({ data }) {
  return (
    <ChartCard
      title="Context-switching trend"
      description="Mock data. Working definition: a change of source between two consecutive events by the same developer on the same day (pending team confirmation). Activity-based proxy, not a measure of mental state."
    >
      <LineChart className="h-80" data={data.switches} index="date"
        categories={["Switches"]} colors={["rose"]} yAxisWidth={48} />
    </ChartCard>
  );
}
