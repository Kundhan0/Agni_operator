const API_BASE = import.meta.env.VITE_API_BASE_URL || "/api/v1/operator";

async function requestJson(path, options = {}) {
  const res = await fetch(`${API_BASE}${path}`, {
    headers: {
      "Content-Type": "application/json",
      ...(options.headers || {}),
    },
    ...options,
  });
  if (!res.ok) {
    let detail = `HTTP ${res.status}`;
    try {
      const errBody = await res.json();
      detail = errBody.detail || detail;
    } catch {
      // ignore non-json error bodies
    }
    throw new Error(detail);
  }
  return res.json();
}

export const operatorApi = {
  getHealth: () => requestJson("/health"),
  getFactorySummary: () => requestJson("/factory/summary"),
  getSensorsSummary: () => requestJson("/sensors/summary"),
  getIncidents: () => requestJson("/incidents"),
  getConversations: () => requestJson("/conversations"),
  searchKnowledge: (q, category = "") => {
    const params = new URLSearchParams({ q, top_k: "6" });
    if (category) params.set("category", category);
    return requestJson(`/knowledge/search?${params.toString()}`);
  },
  sendChat: (message, conversationId = null, categoryFilter = null) =>
    requestJson("/chat", {
      method: "POST",
      body: JSON.stringify({
        message,
        conversation_id: conversationId,
        category_filter: categoryFilter || null,
      }),
    }),
};
