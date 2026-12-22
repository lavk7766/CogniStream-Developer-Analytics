import { SOURCES } from "../config/sources";
import { DEVELOPERS, PROJECTS } from "./mockEvents";

export const lastUpdated = "2026-12-21 09:00 UTC";

export const filterOptions = {
  sources: SOURCES.map((s) => s.name),
  developers: DEVELOPERS,
  projects: PROJECTS,
};
