import { useMemo, useState } from "react";
import { Grid, BarChart, TabGroup, TabList, Tab } from "@tremor/react";
import ChartCard from "../components/ChartCard";
import KpiCard from "../components/KpiCard";
import EmptyState from "../components/EmptyState";
import { SOURCES } from "../config/sources";
import { mockEvents, DEVELOPERS } from "../data/mockEvents";
import {
  filterEvents,
  eventTypeBreakdown,
  hourlyActivity,
  developerBreakdown,
  comparisonByDeveloper,
  durationStats,
} from "../utils/analytics";

const sourceNames = SOURCES.map((s) => s.name);

export default function SourceViews({
  filters,
  dayCount,
  data,
  usingLiveData = false,
}) {
  const [index, setIndex] = useState(0);
  const source = SOURCES[index];

  // This page has its own source tabs, so the global source filter is not applied.
  const allSources = useMemo(() => filterEvents(mockEvents, { ...filters, source: "all" }), [filters]);
  const events = useMemo(() => allSources.filter((e) => e.source === source.name), [allSources, source.name]);

  if (usingLiveData) {
    const sourceStats = (data?.stats || []).find(
      (item) => item.name === source.name
    );

    const eventCount = sourceStats?.events ?? 0;
    const avgPerDay = dayCount ? eventCount / dayCount : 0;

    const dailyRows = (data?.daily || []).map((row) => ({
      date: row.date,
      Events: Number(row[source.name] || 0),
    }));

    return (
      <div className="space-y-6">
        <TabGroup index={index} onIndexChange={setIndex}>
          <TabList variant="solid">
            {SOURCES.map((s) => (
              <Tab key={s.name}>{s.name}</Tab>
            ))}
          </TabList>
        </TabGroup>

        {eventCount > 0 ? (
          <>
            <Grid numItemsSm={1} numItemsLg={2} className="gap-6">
              <KpiCard
                title={`${source.name} events`}
                metric={eventCount.toLocaleString("en-US")}
                description="Live events matching the selected date range"
              />
              <KpiCard
                title="Average per day"
                metric={avgPerDay.toFixed(1)}
                description="Average recorded events per calendar day"
              />
            </Grid>

            <ChartCard
              title={`${source.name} daily activity`}
              description="Live event counts returned by the Activity API."
            >
              <BarChart
                className="h-80"
                data={dailyRows}
                index="date"
                categories={["Events"]}
                colors={[source.color]}
                yAxisWidth={48}
              />
            </ChartCard>
          </>
        ) : (
          <EmptyState
            message={`No live ${source.name} activity for the selected date range.`}
          />
        )}

        <p className="rounded-tremor-default border border-amber-300 bg-amber-50 px-4 py-3 text-tremor-label text-amber-800">
          Event-type, hourly and developer-level breakdowns are not provided
          by the current Activity API. These details are not represented as
          live data.
        </p>
      </div>
    );
  }

  const developers = new Set(events.map((e) => e.user_id)).size;
  const avgPerDay = dayCount ? events.length / dayCount : 0;
  const duration = durationStats(events);

  const cards = [
    { title: `${source.name} events`, metric: events.length.toLocaleString("en-US"), description: "Events matching the selected filters" },
    { title: "Active developers", metric: String(developers), description: "Developers with at least one event" },
    { title: "Average per day", metric: avgPerDay.toFixed(1), description: "Events per day in the selected range" },
  ];
  if (duration.count > 0) {
    cards.push({
      title: "Average event duration",
      metric: `${duration.avgMinutes.toFixed(1)} min`,
      description: `${duration.count} events with a recorded duration`,
    });
  }

  return (
    <div className="space-y-6">
      <TabGroup index={index} onIndexChange={setIndex}>
        <TabList variant="solid">
          {SOURCES.map((s) => (
            <Tab key={s.name}>{s.name}</Tab>
          ))}
        </TabList>
      </TabGroup>

      {events.length === 0 ? (
        <EmptyState message={`No ${source.name} activity for the selected filters.`} />
      ) : (
        <>
          <Grid numItemsSm={1} numItemsLg={cards.length} className="gap-6">
            {cards.map((c) => (
              <KpiCard key={c.title} {...c} />
            ))}
          </Grid>
          <Grid numItemsLg={2} className="gap-6">
            <ChartCard title={`${source.name} events by type`}>
              <BarChart className="h-72" data={eventTypeBreakdown(events)} index="type"
                categories={["Events"]} colors={[source.color]} yAxisWidth={48} />
            </ChartCard>
            <ChartCard title={`${source.name} activity by hour (UTC)`}>
              <BarChart className="h-72" data={hourlyActivity(events)} index="hour"
                categories={["Events"]} colors={[source.color]} yAxisWidth={48} />
            </ChartCard>
          </Grid>
          <ChartCard title={`${source.name} events by developer`}>
            <BarChart className="h-72" data={developerBreakdown(events, DEVELOPERS)} index="developer"
              categories={["Events"]} colors={[source.color]} yAxisWidth={48} />
          </ChartCard>
        </>
      )}

      {allSources.length > 0 && (
        <ChartCard title="Source comparison by developer" description="Events per developer for each source.">
          <BarChart className="h-80" data={comparisonByDeveloper(allSources, DEVELOPERS, sourceNames)} index="developer"
            categories={sourceNames} colors={SOURCES.map((s) => s.color)} yAxisWidth={48} />
        </ChartCard>
      )}
    </div>
  );
}
