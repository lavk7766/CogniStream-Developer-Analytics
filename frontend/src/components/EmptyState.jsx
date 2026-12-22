import { Card, Text } from "@tremor/react";

export default function EmptyState({ message }) {
  return (
    <Card>
      <Text className="text-center py-10">{message}</Text>
    </Card>
  );
}
