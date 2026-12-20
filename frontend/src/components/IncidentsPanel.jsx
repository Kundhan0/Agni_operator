import { AlertOctagon, ExternalLink } from "lucide-react";
import { DataOriginBadge } from "./DataOriginBadge";

export function IncidentsPanel({ incidentsData }) {
  if (!incidentsData) return null;

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-amber-500/30 bg-amber-500/10 px-4 py-2.5 text-xs text-amber-200">
        <span>{incidentsData.data_disclaimer}</span>
        <DataOriginBadge type="synthetic" />
      </div>

      {/* Synthetic Plant Incidents */}
      <div className="space-y-2.5">
        <h3 className="flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-slate-300">
          <AlertOctagon className="h-4 w-4 text-rose-400" />
          Recent Factory Incidents (Synthetic Test Fixtures)
        </h3>
        {incidentsData.operational_incidents.map((inc) => (
          <div key={inc.incident_id} className="rounded-xl border border-slate-800 bg-slate-900/60 p-4 text-xs">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div className="flex items-center gap-2">
                <span className="font-mono text-amber-300">{inc.incident_id}</span>
                <span className="font-semibold text-sm text-slate-100">{inc.title}</span>
              </div>
              <div className="flex items-center gap-2">
                <DataOriginBadge type="synthetic" />
                <span className="rounded-full border border-rose-500/40 bg-rose-500/15 px-2 py-0.5 text-[10px] font-semibold uppercase text-rose-300">
                  {inc.severity}
                </span>
                <span className="rounded-full border border-slate-700 bg-slate-800 px-2 py-0.5 text-[10px] text-slate-300">
                  {inc.status}
                </span>
              </div>
            </div>
            <div className="mt-1.5 text-slate-400">
              Location: {inc.location} | Occurred: {new Date(inc.occurred_at).toLocaleString()}
            </div>
            <p className="mt-2 text-slate-200">{inc.summary}</p>
            <p className="mt-1.5 text-emerald-300">Recommended Action: {inc.corrective_action}</p>
          </div>
        ))}
      </div>

      {/* Verified Historical CSB Reports */}
      <div className="space-y-2.5">
        <div className="flex items-center justify-between">
          <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-300">
            Historical Public Incident Knowledge (U.S. CSB Investigations)
          </h3>
          <DataOriginBadge type="historical_info" />
        </div>
        <div className="grid grid-cols-1 gap-3 md:grid-cols-2">
          {incidentsData.historical_csb_incidents.map((h) => (
            <div key={h.incident_id} className="rounded-xl border border-slate-800 bg-slate-950 p-3.5 text-xs space-y-1.5">
              <div className="flex items-center justify-between gap-2">
                <span className="font-semibold text-slate-100">{h.title}</span>
                <a
                  href={h.source_url}
                  target="_blank"
                  rel="noreferrer"
                  className="inline-flex items-center gap-1 shrink-0 text-sky-400 hover:text-sky-300"
                >
                  CSB PDF <ExternalLink className="h-3 w-3" />
                </a>
              </div>
              <div className="text-slate-400">
                Report {h.report_number} | {h.location} | {h.industry}
              </div>
              <p className="text-slate-300">{h.lessons_learned}</p>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
