import { Grid, BarChart, DonutChart } from "@tremor/react";
import ChartCard from "../components/ChartCard";
import { SOURCES } from "../config/sources";
import { dailyEvents, sourceShare } from "../data/mockData";

export default function Activity() {
  return (
    <Grid numItemsLg={2} className="gap-6">
      <ChartCard title="Events by source (stacked)">
        <BarChart className="h-80" data={dailyEvents} index="date" stack
          categories={SOURCES.map((s) => s.name)}
          colors={SOURCES.map((s) => s.color)} yAxisWidth={48} />
      </ChartCard>
      <ChartCard title="Share of events by source">
        <DonutChart className="h-80" data={sourceShare} category="events" index="name"
          colors={SOURCES.map((s) => s.color)} />
      </ChartCard>
    </Grid>
  );
}
