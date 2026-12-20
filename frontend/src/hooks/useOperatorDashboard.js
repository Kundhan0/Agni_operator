import { useCallback, useEffect, useState } from "react";
import { operatorApi } from "../services/api";

export function useOperatorDashboard() {
  const [health, setHealth] = useState(null);
  const [factorySummary, setFactorySummary] = useState(null);
  const [sensorsSummary, setSensorsSummary] = useState(null);
  const [incidentsData, setIncidentsData] = useState(null);
  const [conversations, setConversations] = useState([]);
  const [loadingDashboard, setLoadingDashboard] = useState(true);
  const [dashboardError, setDashboardError] = useState(null);

  const refreshAll = useCallback(async () => {
    setLoadingDashboard(true);
    setDashboardError(null);
    try {
      const [h, f, s, inc, convs] = await Promise.all([
        operatorApi.getHealth(),
        operatorApi.getFactorySummary(),
        operatorApi.getSensorsSummary(),
        operatorApi.getIncidents(),
        operatorApi.getConversations(),
      ]);
      setHealth(h);
      setFactorySummary(f);
      setSensorsSummary(s);
      setIncidentsData(inc);
      setConversations(convs.conversations || []);
    } catch (err) {
      setDashboardError(err.message || "Failed to connect to AGNI-OPERATOR backend.");
    } finally {
      setLoadingDashboard(false);
    }
  }, []);

  useEffect(() => {
    refreshAll();
  }, [refreshAll]);

  return {
    health,
    factorySummary,
    sensorsSummary,
    incidentsData,
    conversations,
    loadingDashboard,
    dashboardError,
    refreshAll,
    setConversations,
  };
}
