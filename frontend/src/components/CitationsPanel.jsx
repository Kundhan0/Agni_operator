import { ExternalLink, BookOpen } from "lucide-react";
import { DataOriginBadge } from "./DataOriginBadge";

export function CitationsPanel({ citations }) {
  if (!citations || citations.length === 0) {
    return null;
  }

  return (
    <div className="mt-3 rounded-xl border border-slate-800 bg-slate-950/70 p-3">
      <div className="mb-2 flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wider text-slate-400">
        <BookOpen className="h-3.5 w-3.5 text-amber-400" />
        Retrieved Citations ({citations.length})
      </div>
      <div className="grid grid-cols-1 gap-2 md:grid-cols-2">
        {citations.map((cit) => (
          <div
            key={cit.chunk_id}
            className="flex flex-col justify-between rounded-lg border border-slate-800/90 bg-slate-900/70 p-2.5 text-xs"
          >
            <div>
              <div className="mb-1 flex flex-wrap items-center justify-between gap-1.5">
                <span className="font-mono text-[11px] text-amber-300">{cit.chunk_id}</span>
                <DataOriginBadge type={cit.source_classification} />
              </div>
              <p className="font-medium text-slate-200 line-clamp-1">{cit.topic}</p>
              <p className="mt-1 text-[11px] text-slate-400 line-clamp-2">{cit.excerpt}</p>
            </div>
            <div className="mt-2 flex items-center justify-between border-t border-slate-800 pt-1.5 text-[11px] text-slate-400">
              <span className="truncate pr-2">{cit.source}</span>
              <div className="flex items-center gap-2 shrink-0">
                <span className="font-mono text-emerald-400">{(cit.relevance_score * 100).toFixed(0)}%</span>
                {cit.source_url && cit.source_url.startsWith("http") && (
                  <a
                    href={cit.source_url}
                    target="_blank"
                    rel="noreferrer"
                    className="inline-flex items-center gap-0.5 text-sky-400 hover:text-sky-300"
                  >
                    Source <ExternalLink className="h-3 w-3" />
                  </a>
                )}
              </div>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
