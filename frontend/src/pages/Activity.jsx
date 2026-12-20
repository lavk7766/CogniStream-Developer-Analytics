import { Grid, BarChart, DonutChart } from "@tremor/react";
import ChartCard from "../components/ChartCard";
import { getDashboardData } from "../data/mockData";

export default function Activity({ source = "all" }) {
  const { events, sourceShare, sources } = getDashboardData(source);

  return (
    <Grid numItemsLg={2} className="gap-6">
      <ChartCard title="Events by source">
        <BarChart className="h-80" data={events} index="date" stack
          categories={sources.map((s) => s.name)}
          colors={sources.map((s) => s.color)} yAxisWidth={48} />
      </ChartCard>
      <ChartCard title="Share of events by source">
        <DonutChart className="h-80" data={sourceShare} category="events" index="name"
          colors={sources.map((s) => s.color)} />
      </ChartCard>
    </Grid>
  );
}
