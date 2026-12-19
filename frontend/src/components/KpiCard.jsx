import { Card, Metric, Text, Flex, BadgeDelta } from "@tremor/react";

export default function KpiCard({ title, metric, delta, deltaType = "unchanged", description }) {
  return (
    <Card>
      <Flex alignItems="start">
        <Text>{title}</Text>
        {delta && <BadgeDelta deltaType={deltaType}>{delta}</BadgeDelta>}
      </Flex>
      <Metric className="mt-2">{metric}</Metric>
      {description && <Text className="mt-2 text-tremor-label">{description}</Text>}
    </Card>
  );
}
