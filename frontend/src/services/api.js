const API_BASE_URL = (
  import.meta.env.VITE_API_BASE_URL || "http://localhost:8000"
).replace(/\/+$/, "");

const REQUEST_TIMEOUT_MS = 8000;

// Set VITE_DATA_SOURCE=mock in .env.local to skip the API and show mock data only.
export const USE_API = import.meta.env.VITE_DATA_SOURCE !== "mock";

export class ApiError extends Error {
  constructor(message, status = 0) {
    super(message);
    this.name = "ApiError";
    this.status = status;
  }
}

function buildQueryParams(filters = {}) {
  const params = new URLSearchParams();

  if (filters.startDate) params.set("start_date", filters.startDate);
  if (filters.endDate) params.set("end_date", filters.endDate);

  if (filters.source && filters.source !== "all") {
    const sourceMap = {
      GitHub: "github",
      Slack: "slack",
      "VS Code": "vscode",
    };

    params.set(
      "source",
      sourceMap[filters.source] || filters.source.toLowerCase()
    );
  }

  if (filters.developer && filters.developer !== "all") {
    params.set("user_id", filters.developer);
  }

  if (filters.project && filters.project !== "all") {
    params.set("project_id", filters.project);
  }

  return params.toString();
}

async function apiGet(endpoint, filters = {}) {
  const query = buildQueryParams(filters);
  const url = `${API_BASE_URL}${endpoint}${query ? `?${query}` : ""}`;

  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), REQUEST_TIMEOUT_MS);

  let response;
  try {
    response = await fetch(url, {
      method: "GET",
      headers: {
        Accept: "application/json",
      },
      signal: controller.signal,
    });
  } catch (err) {
    if (err.name === "AbortError") {
      throw new ApiError("The API took too long to respond.", 0);
    }
    throw new ApiError("Cannot reach the API server. Check that the backend is running.", 0);
  } finally {
    clearTimeout(timer);
  }

  if (!response.ok) {
    let body = null;

    try {
      body = await response.json();
    } catch {
      // The response may not contain JSON.
    }

    const databaseDetail = body?.detail;
    let detail;

    if (
      databaseDetail &&
      typeof databaseDetail === "object" &&
      databaseDetail.database === "ClickHouse" &&
      databaseDetail.status === "unhealthy"
    ) {
      detail = "ClickHouse database is unavailable. Live analytics could not be loaded.";
    } else if (response.status >= 500) {
      detail = `Analytics API server error (HTTP ${response.status}). Live data is unavailable.`;
    } else if (typeof databaseDetail === "string") {
      detail = databaseDetail;
    } else {
      detail = `API request failed (${response.status}).`;
    }

    throw new ApiError(detail, response.status);
  }

  try {
    return await response.json();
  } catch {
    throw new ApiError("The API returned an invalid response.", response.status);
  }
}

export const api = {
  health: () => apiGet("/health"),
  databaseHealth: () => apiGet("/health/database"),
  overview: (filters) => apiGet("/api/v1/analytics/overview", filters),
  activity: (filters) => apiGet("/api/v1/analytics/activity", filters),
  contextSwitching: (filters) =>
    apiGet("/api/v1/analytics/context-switching", {
      ...filters,
      source: "all",
    }),
};
