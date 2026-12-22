import { Grid } from "@tremor/react";
import KpiCard from "./KpiCard";

export default function KpiCards({ kpis }) {
  return (
    <Grid numItemsSm={1} numItemsLg={3} className="gap-6">
      {kpis.map((k) => (
        <KpiCard key={k.title} {...k} />
      ))}
    </Grid>
  );
}
