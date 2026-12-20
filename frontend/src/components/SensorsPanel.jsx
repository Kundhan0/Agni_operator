import { Activity, ExternalLink } from "lucide-react";
import { DataOriginBadge } from "./DataOriginBadge";

export function SensorsPanel({ sensorsData }) {
  if (!sensorsData) return null;

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-amber-500/30 bg-amber-500/10 px-4 py-2.5 text-xs text-amber-200">
        <span>{sensorsData.data_disclaimer}</span>
        <DataOriginBadge type="synthetic" />
      </div>

      <div className="overflow-x-auto rounded-xl border border-slate-800 bg-slate-900/60">
        <table className="w-full text-left text-xs">
          <thead className="border-b border-slate-800 bg-slate-950/70 text-[11px] uppercase tracking-wider text-slate-400">
            <tr>
              <th className="px-3.5 py-2.5">Sensor ID</th>
              <th className="px-3.5 py-2.5">Zone</th>
              <th className="px-3.5 py-2.5">Type / Model</th>
              <th className="px-3.5 py-2.5">Latest Reading</th>
              <th className="px-3.5 py-2.5">Normal Range</th>
              <th className="px-3.5 py-2.5">State</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-800/70">
            {sensorsData.sensors.map((s) => (
              <tr key={s.sensor_id} className="hover:bg-slate-800/30">
                <td className="px-3.5 py-2.5 font-mono text-amber-300">{s.sensor_id}</td>
                <td className="px-3.5 py-2.5 text-slate-200">{s.zone_name}</td>
                <td className="px-3.5 py-2.5 text-slate-300">
                  <div>{s.sensor_type}</div>
                  <div className="text-[11px] text-slate-500">{s.model_reference}</div>
                </td>
                <td className="px-3.5 py-2.5 font-mono font-semibold text-slate-100">
                  {s.latest_value} {s.unit}
                </td>
                <td className="px-3.5 py-2.5 text-slate-400">{s.normal_range}</td>
                <td className="px-3.5 py-2.5">
                  <span
                    className={`rounded-full px-2 py-0.5 text-[10px] font-semibold uppercase ${
                      s.is_anomaly
                        ? "bg-rose-500/20 text-rose-300 border border-rose-500/30"
                        : "bg-emerald-500/20 text-emerald-300 border border-emerald-500/30"
                    }`}
                  >
                    {s.severity}
                  </span>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {/* Verified Manufacturer Datasheets */}
      <div className="rounded-xl border border-slate-800 bg-slate-900/60 p-4">
        <div className="mb-3 flex items-center justify-between">
          <h3 className="flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-slate-300">
            <Activity className="h-4 w-4 text-emerald-400" />
            Verified Sensor Datasheet Knowledge Base
          </h3>
          <DataOriginBadge type="verified_source" />
        </div>
        <div className="grid grid-cols-1 gap-3 md:grid-cols-2">
          {(sensorsData.verified_datasheet_references || []).map((ref) => (
            <div key={ref.sensor_id} className="rounded-lg border border-slate-800 bg-slate-950 p-3 text-xs space-y-1">
              <div className="flex items-center justify-between gap-2">
                <span className="font-semibold text-slate-100">{ref.sensor_type}</span>
                <a
                  href={ref.source_url}
                  target="_blank"
                  rel="noreferrer"
                  className="inline-flex items-center gap-1 text-[11px] text-sky-400 hover:text-sky-300"
                >
                  Datasheet <ExternalLink className="h-3 w-3" />
                </a>
              </div>
              <div className="text-amber-300">{ref.model_reference}</div>
              <div className="text-slate-400">Range: {ref.operating_range}</div>
              <div className="text-slate-400">Limitations: {ref.limitations}</div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
