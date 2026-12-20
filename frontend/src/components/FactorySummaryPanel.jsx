import { AlertTriangle, Flame, Users, Cpu, FileText } from "lucide-react";
import { DataOriginBadge } from "./DataOriginBadge";

export function FactorySummaryPanel({ summary }) {
  if (!summary) return null;

  const risk = summary.risk_overview;
  const predictions = summary.fire_predictions_vs_detections?.predictions || [];
  const detections = summary.fire_predictions_vs_detections?.confirmed_or_sensor_detections || [];

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-amber-500/30 bg-amber-500/10 px-4 py-2.5 text-xs text-amber-200">
        <span>{summary.data_disclaimer}</span>
        <DataOriginBadge type="synthetic" />
      </div>

      {/* KPI Grid */}
      <div className="grid grid-cols-2 gap-3 md:grid-cols-4">
        <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-3.5">
          <div className="text-[11px] uppercase tracking-wider text-slate-400">Overall Condition</div>
          <div className="mt-1 text-lg font-bold text-amber-400">{risk.overall_condition}</div>
        </div>
        <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-3.5">
          <div className="text-[11px] uppercase tracking-wider text-slate-400">Confirmed Fires</div>
          <div className="mt-1 text-lg font-bold text-emerald-400">
            {risk.confirmed_fire_count} <span className="text-xs font-normal text-slate-400">({risk.fire_prediction_warnings} prediction)</span>
          </div>
        </div>
        <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-3.5">
          <div className="text-[11px] uppercase tracking-wider text-slate-400">Sensor Anomalies</div>
          <div className="mt-1 text-lg font-bold text-rose-400">{risk.sensor_anomalies_count}</div>
        </div>
        <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-3.5">
          <div className="text-[11px] uppercase tracking-wider text-slate-400">Open Incidents</div>
          <div className="mt-1 text-lg font-bold text-amber-300">{risk.unresolved_incidents_count}</div>
        </div>
      </div>

      {/* Predictions vs Confirmed Detections */}
      <div className="rounded-xl border border-slate-800 bg-slate-900/60 p-4">
        <h3 className="mb-2.5 flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-slate-300">
          <Flame className="h-4 w-4 text-amber-400" />
          Fire Predictions vs. Confirmed Detections
        </h3>
        <div className="grid grid-cols-1 gap-3 md:grid-cols-2">
          {predictions.map((p) => (
            <div key={p.id} className="rounded-lg border border-amber-500/30 bg-slate-950 p-3 text-xs">
              <div className="flex items-center justify-between">
                <span className="font-semibold text-amber-300">Prediction ({p.model_source})</span>
                <span className="font-mono text-amber-400">Risk {(p.risk_score * 100).toFixed(0)}%</span>
              </div>
              <p className="mt-1 text-slate-200">{p.predicted_hazard}</p>
              <p className="mt-1 text-slate-400">{p.explanation}</p>
            </div>
          ))}
          {detections.map((d) => (
            <div key={d.id} className="rounded-lg border border-slate-700 bg-slate-950 p-3 text-xs">
              <div className="flex items-center justify-between">
                <span className="font-semibold text-emerald-300">Detector ({d.detector_source})</span>
                <span className="font-mono text-slate-300">Confirmed: {String(d.confirmed)}</span>
              </div>
              <p className="mt-1 text-slate-200">Status: {d.status}</p>
              <p className="mt-1 text-slate-400">Zone: {d.zone_id} | Confidence: {d.confidence}</p>
            </div>
          ))}
        </div>
      </div>

      {/* Zones & Occupancy */}
      <div className="rounded-xl border border-slate-800 bg-slate-900/60 p-4">
        <h3 className="mb-3 flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-slate-300">
          <Users className="h-4 w-4 text-sky-400" />
          Zone Risk, Restricted Access & Occupancy Coverage
        </h3>
        <div className="grid grid-cols-1 gap-2.5 md:grid-cols-2">
          {summary.zones.map((z) => (
            <div key={z.zone_id} className="rounded-lg border border-slate-800 bg-slate-950 p-3 text-xs">
              <div className="flex items-center justify-between gap-2">
                <span className="font-semibold text-slate-100">{z.name}</span>
                <span
                  className={`rounded-full px-2 py-0.5 text-[10px] font-semibold uppercase ${
                    z.risk_level === "high"
                      ? "bg-rose-500/20 text-rose-300 border border-rose-500/30"
                      : z.risk_level === "medium"
                      ? "bg-amber-500/20 text-amber-300 border border-amber-500/30"
                      : "bg-emerald-500/20 text-emerald-300 border border-emerald-500/30"
                  }`}
                >
                  {z.risk_level} risk
                </span>
              </div>
              <div className="mt-1.5 flex flex-wrap gap-3 text-slate-300">
                <span>Occupancy: <strong>{z.current_occupancy}/{z.max_occupancy}</strong></span>
                <span>Confidence: <strong>{(z.occupancy_confidence * 100).toFixed(0)}%</strong></span>
                <span>{z.restricted_access ? `Restricted (${z.clearance_required})` : "Open Floor"}</span>
              </div>
              {z.occupancy_confidence < 0.8 && (
                <div className="mt-2 flex items-start gap-1.5 rounded bg-amber-500/10 p-2 text-[11px] text-amber-200 border border-amber-500/25">
                  <AlertTriangle className="h-3.5 w-3.5 shrink-0 mt-0.5" />
                  <span>{z.coverage_note}</span>
                </div>
              )}
            </div>
          ))}
        </div>
      </div>

      {/* Machinery & Blueprint */}
      <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
        <div className="rounded-xl border border-slate-800 bg-slate-900/60 p-4">
          <h3 className="mb-2.5 flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-slate-300">
            <Cpu className="h-4 w-4 text-amber-400" />
            Machinery Status (Synthetic)
          </h3>
          <div className="space-y-2">
            {summary.machinery.map((m) => (
              <div key={m.asset_id} className="rounded-lg border border-slate-800 bg-slate-950 p-2.5 text-xs">
                <div className="flex items-center justify-between">
                  <span className="font-semibold text-slate-100">{m.asset_name}</span>
                  <span className={m.operating_state === "running_normal" ? "text-emerald-400" : "text-rose-400"}>
                    {m.operating_state}
                  </span>
                </div>
                <div className="mt-1 text-slate-400">
                  Temp: {m.temperature_c} °C | Vib: {m.vibration_rms} mm/s | Current: {m.motor_current_a} A
                </div>
              </div>
            ))}
          </div>
        </div>

        {summary.latest_blueprint && (
          <div className="rounded-xl border border-slate-800 bg-slate-900/60 p-4">
            <h3 className="mb-2.5 flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-slate-300">
              <FileText className="h-4 w-4 text-sky-400" />
              Latest Factory Blueprint Reference
            </h3>
            <div className="rounded-lg border border-slate-800 bg-slate-950 p-3 text-xs space-y-1.5">
              <div className="font-semibold text-slate-100">{summary.latest_blueprint.title}</div>
              <div className="text-slate-400">Version: <span className="font-mono text-amber-300">{summary.latest_blueprint.version}</span></div>
              <div className="text-slate-400">Reference: <span className="font-mono text-slate-300">{summary.latest_blueprint.file_reference}</span></div>
              <div className="text-slate-400">Zones: {summary.latest_blueprint.zones_covered}</div>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
