const API_BASE_URL = (
  import.meta.env.VITE_API_BASE_URL || "http://localhost:8000"
).replace(/\/+$/, "");

async function apiGet(endpoint) {
  const response = await fetch(`${API_BASE_URL}${endpoint}`, {
    method: "GET",
    headers: {
      Accept: "application/json",
    },
  });

  if (!response.ok) {
    throw new Error(`API request failed (${response.status})`);
  }

  return response.json();
}

export const api = {
  health: () => apiGet("/health"),
  overview: () => apiGet("/api/v1/analytics/overview"),
  activity: () => apiGet("/api/v1/analytics/activity"),
  sessions: () => apiGet("/api/v1/analytics/sessions"),
  contextSwitches: () => apiGet("/api/v1/analytics/context-switches"),
};
