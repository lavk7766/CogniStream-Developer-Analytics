import { Card, Title, AreaChart, BarChart, Grid } from "@tremor/react";
import KpiCards from "../components/KpiCards";
import { dailyEvents, contextSwitches } from "../data/mockData";

export default function Overview() {
  return (
    <div className="space-y-6">
      <KpiCards />
      <Grid numItemsLg={2} className="gap-6">
        <Card>
          <Title>Activity Trend (events per day)</Title>
          <AreaChart className="mt-4 h-72" data={dailyEvents} index="date"
            categories={["GitHub", "Slack", "Jira", "VS Code"]}
            colors={["blue", "emerald", "amber", "violet"]} yAxisWidth={48} />
        </Card>
        <Card>
          <Title>Context Switches per day</Title>
          <BarChart className="mt-4 h-72" data={contextSwitches} index="date"
            categories={["Switches"]} colors={["rose"]} yAxisWidth={48} />
        </Card>
      </Grid>
    </div>
  );
}
