import { BadgeCheck } from "lucide-react";
import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { type Atlas, api } from "../api";
import { Pane } from "../components/Pane";
import { ProvenanceBadge } from "../components/ProvenanceBadge";

// The counterpart to Gaps: what IS proven. Every entry is a module whose rationale we can cite to a
// real PR thread — the WINS — so the whole view wears the teal/verified brand. Data is api.atlas()'s
// facts.proven_decisions ({path, pr, title}); the count is its length (no invented numbers).
export default function ProvenView() {
  const [atlas, setAtlas] = useState<Atlas | null>(null);

  useEffect(() => {
    api.atlas().then(setAtlas).catch(() => {});
  }, []);

  const f = atlas?.facts;
  const proven = f?.proven_decisions ?? [];

  return (
    <div className="min-h-0 flex-1 overflow-hidden p-4 md:p-6">
      <div className="mx-auto flex h-full max-w-[1800px] flex-col">
        <Pane label="PROVEN · WERKZEUG · CITED DECISIONS ✓" status="ok" bodyClass="flex min-h-0 flex-col p-0">
          <div data-testid="proven-view" className="flex min-h-0 flex-1 flex-col">
            <div className="flex shrink-0 flex-wrap items-start justify-between gap-x-6 gap-y-3 px-6 pb-4 pt-5">
              <div className="min-w-0 max-w-[70ch]">
                <h1 className="font-display text-[26px] font-semibold leading-[32px] tracking-[-0.5px] text-foreground">
                  What we can prove
                </h1>
                <p className="mt-2 text-[14px] leading-[22px] text-text-dim">
                  These are the decisions we can prove. Each one is cited to a real PR thread, not an AI guess.
                  The counterpart to the gap report: where the <span className="font-medium text-verified">why</span> is
                  written down and survives the author leaving.
                </p>
              </div>
              <div className="flex shrink-0 items-center gap-3">
                <div className="rounded-md border border-verified/30 bg-verified/[0.06] px-4 py-2 text-center">
                  <div className="font-display text-[28px] font-semibold leading-8 tracking-[-0.5px] tabular-nums text-verified">
                    {proven.length || "—"}
                  </div>
                  <div className="mt-0.5 text-label text-muted-foreground">proven decisions</div>
                </div>
                <ProvenanceBadge kind="grounded" detail="cited to a PR" />
              </div>
            </div>

            {proven.length === 0 ? (
              <div className="flex flex-1 items-center justify-center p-6">
                <div className="max-w-md rounded-md border border-border bg-surface-2 px-6 py-8 text-center">
                  <BadgeCheck className="mx-auto size-7 text-verified" aria-hidden />
                  <p className="mt-3 text-[15px] font-medium text-foreground">Loading the proven decisions…</p>
                  <p className="mt-1.5 text-label text-muted-foreground">
                    Each entry is a module whose rationale we can cite to a real PR thread.
                  </p>
                </div>
              </div>
            ) : (
              <div className="min-h-0 flex-1 overflow-auto px-6 pb-6">
                {/* auto-fit + grid-auto-rows:1fr → cards fill any width and equalize height with no breakpoints. */}
                <div className="grid grid-cols-[repeat(auto-fit,minmax(min(280px,100%),1fr))] gap-3 [grid-auto-rows:1fr]">
                  {proven.map((d, i) => (
                    <Link
                      key={`${d.path}-${d.pr}`}
                      to={`/module/${d.path}`}
                      data-testid="proven-row"
                      title={d.path}
                      style={{ animationDelay: `${Math.min(i, 12) * 0.03}s` }}
                      className="rise group flex min-w-0 flex-col gap-2 rounded-md border border-verified/30 bg-verified/[0.05] p-3 transition-colors hover:border-verified/55 hover:bg-verified/[0.1] active:scale-[0.99]"
                    >
                      <div className="flex items-center gap-2">
                        <BadgeCheck className="size-4 shrink-0 text-verified" aria-hidden />
                        <span className="mono min-w-0 flex-1 truncate text-[13px] text-foreground">{d.path}</span>
                        <span className="mono shrink-0 rounded-xs border border-verified/40 bg-verified/14 px-1.5 py-0.5 text-[11px] font-semibold text-verified">
                          #{d.pr}
                        </span>
                      </div>
                      <p className="line-clamp-3 text-[13px] leading-5 text-text-dim group-hover:text-foreground">
                        {d.title}
                      </p>
                    </Link>
                  ))}
                </div>
              </div>
            )}
          </div>
        </Pane>
      </div>
    </div>
  );
}
