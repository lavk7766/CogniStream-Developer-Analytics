import { Card, Title, Text, LineChart } from "@tremor/react";
import { contextSwitches } from "../data/mockData";

export default function ContextSwitching() {
  return (
    <Card>
      <Title>Context-Switching Trend</Title>
      <Text>Mock data. Activity-based proxy, not a measure of mental state.</Text>
      <LineChart className="mt-4 h-80" data={contextSwitches} index="date"
        categories={["Switches"]} colors={["rose"]} yAxisWidth={48} />
    </Card>
  );
}
