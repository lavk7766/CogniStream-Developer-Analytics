import { LineChart } from "@tremor/react";
import ChartCard from "../components/ChartCard";
import { contextSwitches } from "../data/mockData";

export default function ContextSwitching() {
  return (
    <ChartCard title="Context-switching trend" description="Mock data. Activity-based proxy, not a measure of mental state.">
      <LineChart className="h-80" data={contextSwitches} index="date"
        categories={["Switches"]} colors={["rose"]} yAxisWidth={48} />
    </ChartCard>
  );
}
