import { ShieldCheck, FlaskConical, History, AlertCircle } from "lucide-react";

export function DataOriginBadge({ type }) {
  if (type === "verified_source" || type === "verified_emergency_procedure") {
    return (
      <span className="inline-flex items-center gap-1 rounded-full border border-emerald-500/30 bg-emerald-500/10 px-2 py-0.5 text-[11px] font-medium text-emerald-300">
        <ShieldCheck className="h-3 w-3" />
        Verified Source
      </span>
    );
  }
  if (type === "historical_info") {
    return (
      <span className="inline-flex items-center gap-1 rounded-full border border-sky-500/30 bg-sky-500/10 px-2 py-0.5 text-[11px] font-medium text-sky-300">
        <History className="h-3 w-3" />
        Historical CSB
      </span>
    );
  }
  if (type === "safety_controller_policy") {
    return (
      <span className="inline-flex items-center gap-1 rounded-full border border-rose-500/40 bg-rose-500/15 px-2 py-0.5 text-[11px] font-medium text-rose-300">
        <AlertCircle className="h-3 w-3" />
        Safety Policy Gate
      </span>
    );
  }
  return (
    <span className="inline-flex items-center gap-1 rounded-full border border-amber-500/35 bg-amber-500/10 px-2 py-0.5 text-[11px] font-medium text-amber-300">
      <FlaskConical className="h-3 w-3" />
      Synthetic Fixture
    </span>
  );
}
