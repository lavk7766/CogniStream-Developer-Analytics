import { Card, Title, Text } from "@tremor/react";

export default function ChartCard({ title, description, children }) {
  return (
    <Card>
      <Title>{title}</Title>
      {description && <Text className="mt-1">{description}</Text>}
      <div className="mt-4">{children}</div>
    </Card>
  );
}
