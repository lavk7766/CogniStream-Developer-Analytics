import { Grid } from "@tremor/react";
import KpiCard from "./KpiCard";
import { getDashboardData } from "../data/mockData";

export default function KpiCards({ source = "all" }) {
  const { kpis } = getDashboardData(source);

  return (
    <Grid numItemsSm={1} numItemsLg={3} className="gap-6">
      {kpis.map((k) => (
        <KpiCard key={k.title} {...k} />
      ))}
    </Grid>
  );
}
