import { Grid } from "@tremor/react";
import KpiCard from "./KpiCard";
import { kpis } from "../data/mockData";

export default function KpiCards() {
  return (
    <Grid numItemsSm={1} numItemsLg={3} className="gap-6">
      {kpis.map((k) => (
        <KpiCard key={k.title} {...k} />
      ))}
    </Grid>
  );
}
