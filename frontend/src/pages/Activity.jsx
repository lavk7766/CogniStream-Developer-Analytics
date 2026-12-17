import { Card, Title, BarChart, DonutChart, Grid } from "@tremor/react";
import { dailyEvents, sourceShare } from "../data/mockData";

export default function Activity() {
  return (
    <Grid numItemsLg={2} className="gap-6">
      <Card>
        <Title>Events by Source (stacked)</Title>
        <BarChart className="mt-4 h-80" data={dailyEvents} index="date" stack
          categories={["GitHub", "Slack", "Jira", "VS Code"]}
          colors={["blue", "emerald", "amber", "violet"]} yAxisWidth={48} />
      </Card>
      <Card>
        <Title>Share of Events by Source</Title>
        <DonutChart className="mt-4 h-80" data={sourceShare} category="events" index="name"
          colors={["violet", "emerald", "blue", "amber"]} />
      </Card>
    </Grid>
  );
}
