import { Table, TableHead, TableRow, TableHeaderCell, TableBody, TableCell } from "@tremor/react";
import { SOURCES } from "../config/sources";

export default function SourceTable({ stats }) {
  const colorOf = Object.fromEntries(SOURCES.map((s) => [s.name, s.color]));
  return (
    <div className="overflow-x-auto">
      <Table>
        <TableHead>
          <TableRow>
            <TableHeaderCell>Source</TableHeaderCell>
            <TableHeaderCell className="text-right">Events</TableHeaderCell>
            <TableHeaderCell className="text-right">Share</TableHeaderCell>
            <TableHeaderCell className="text-right">Avg per day</TableHeaderCell>
            <TableHeaderCell className="text-right">Peak day</TableHeaderCell>
          </TableRow>
        </TableHead>
        <TableBody>
          {stats.map((s) => (
            <TableRow key={s.name}>
              <TableCell>
                <span className={`inline-block w-2.5 h-2.5 rounded-full mr-2 bg-${colorOf[s.name]}-500`} />
                {s.name}
              </TableCell>
              <TableCell className="text-right">{s.events.toLocaleString("en-US")}</TableCell>
              <TableCell className="text-right">{(s.share * 100).toFixed(1)}%</TableCell>
              <TableCell className="text-right">{s.avgPerDay.toFixed(1)}</TableCell>
              <TableCell className="text-right">{s.peakDay}</TableCell>
            </TableRow>
          ))}
        </TableBody>
      </Table>
    </div>
  );
}
