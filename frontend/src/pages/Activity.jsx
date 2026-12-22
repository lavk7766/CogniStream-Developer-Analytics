import { Grid, BarChart, DonutChart } from "@tremor/react";
import ChartCard from "../components/ChartCard";
import SourceTable from "../components/SourceTable";
import { SOURCES } from "../config/sources";

export default function Activity({ data }) {
  const share = data.stats.map((s) => ({ name: s.name, events: s.events }));
  return (
    <div className="space-y-6">
      <Grid numItemsLg={2} className="gap-6">
        <ChartCard title="Events by source (stacked)">
          <BarChart className="h-80" data={data.daily} index="date" stack
            categories={SOURCES.map((s) => s.name)}
            colors={SOURCES.map((s) => s.color)} yAxisWidth={48} />
        </ChartCard>
        <ChartCard title="Share of events by source">
          <DonutChart className="h-80" data={share} category="events" index="name"
            colors={SOURCES.map((s) => s.color)} />
        </ChartCard>
      </Grid>
      <ChartCard title="Source comparison">
        <SourceTable stats={data.stats} />
      </ChartCard>
    </div>
  );
}
