import { Grid, AreaChart, BarChart } from "@tremor/react";
import KpiCards from "../components/KpiCards";
import ChartCard from "../components/ChartCard";
import { contextSwitches, getDashboardData } from "../data/mockData";

export default function Overview({ source = "all" }) {
  const { events, sources } = getDashboardData(source);

  return (
    <div className="space-y-6">
      <KpiCards source={source} />
      <Grid numItemsLg={2} className="gap-6">
        <ChartCard title="Activity trend (events per day)">
          <AreaChart className="h-72" data={events} index="date"
            categories={sources.map((s) => s.name)}
            colors={sources.map((s) => s.color)} yAxisWidth={48} />
        </ChartCard>
        <ChartCard title="Context switches per day">
          <BarChart className="h-72" data={contextSwitches} index="date"
            categories={["Switches"]} colors={["rose"]} yAxisWidth={48} />
        </ChartCard>
      </Grid>
    </div>
  );
}
