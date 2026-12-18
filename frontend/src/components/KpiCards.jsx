import { Card, Metric, Text, Flex, BadgeDelta, Grid } from "@tremor/react";
import { kpis } from "../data/mockData";

export default function KpiCards() {
  return (
    <Grid numItemsSm={1} numItemsLg={3} className="gap-6">
      {kpis.map((k) => (
        <Card key={k.title}>
          <Flex alignItems="start">
            <Text>{k.title}</Text>
            <BadgeDelta deltaType={k.deltaType}>{k.delta}</BadgeDelta>
          </Flex>
          <Metric className="mt-2">{k.metric}</Metric>
        </Card>
      ))}
    </Grid>
  );
}
