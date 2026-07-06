import { ChevronRight, ShieldCheck } from "lucide-react";
import { Fragment, useEffect, useMemo, useRef, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { api, type GapRow } from "../api";
import { Pane } from "../components/Pane";
import { RecoveredBadge } from "../components/RecoveredBadge";
import { SeverityBadge } from "../components/severity";
import { WayForward } from "../components/WayForward";
import { cn } from "../lib/cn";

// A url-safe slug of a question, so /gaps/:id deep-links survive reorderings of the list.
function slug(s: string): string {
  return s.toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-+|-+$/g, "").slice(0, 60);
}

function Risk({ n }: { n: number }) {
  return (
    <span className="inline-flex gap-0.5" aria-label={`bus-factor risk ${n} of 3`}>
      {[1, 2, 3].map((i) => (
        <span key={i} className={cn("h-3 w-1 rounded-[1px]", i <= n ? "bg-refused" : "bg-text-faint")} />
      ))}
    </span>
  );
}

export default function GapsView() {
  const { id } = useParams();
  const navigate = useNavigate();
  const [gaps, setGaps] = useState<GapRow[]>([]);
  const activeRef = useRef<HTMLTableRowElement>(null);

  // Re-pull the ledger after a rationale is captured so the row flips to the teal Recovered state.
  const refetch = () => api.gaps().then(setGaps).catch(() => {});

  useEffect(() => {
    refetch();
  }, []);

  // The selected row: numeric index, or a question slug. -1 when none.
  const activeIndex = useMemo(() => {
    if (!id) return -1;
    const n = Number(id);
    if (Number.isInteger(n) && n >= 0 && n < gaps.length) return n;
    return gaps.findIndex((g) => slug(g.question) === id);
  }, [id, gaps]);

  useEffect(() => {
    if (activeIndex >= 0) activeRef.current?.scrollIntoView({ block: "center" });
  }, [activeIndex, gaps]);

  return (
    <div className="min-h-0 flex-1 overflow-hidden p-4 md:p-6">
      <div className="mx-auto flex h-full max-w-[1800px] flex-col">
        <Pane label={`GAP REPORT · ${gaps.length} BUS-FACTOR GAPS`} status="gaps" bodyClass="flex min-h-0 flex-col p-0">
          <div className="shrink-0 px-6 pb-3 pt-5">
            <h1 className="font-display text-[20px] font-semibold leading-7 text-foreground">
              Bus-factor gap report: what walks out the door when they leave.
            </h1>
            <p className="mt-1 max-w-[70ch] text-label text-muted-foreground">
              Decisions no one wrote down. When their authors leave, this knowledge leaves with them. Click a
              row to see the AI way-forward and record the recovered rationale.
            </p>
          </div>

          {gaps.length === 0 ? (
            <div className="flex flex-1 items-center justify-center p-6">
              <div className="max-w-md rounded-md border border-verified/30 bg-verified/[0.06] px-6 py-8 text-center">
                <ShieldCheck className="mx-auto size-7 text-verified" aria-hidden />
                <p className="mt-3 text-[15px] font-medium text-foreground">
                  No single-owner files in this scope. Coverage looks healthy.
                </p>
                <p className="mt-1.5 text-label text-muted-foreground">
                  A gap is logged only when a <span className="italic">why</span> can&rsquo;t be proven from the source.
                </p>
                <Link
                  to="/atlas"
                  className="mt-4 inline-flex items-center gap-1 text-label text-info hover:underline"
                >
                  See how this is computed →
                </Link>
              </div>
            </div>
          ) : (
            <div className="min-h-0 flex-1 overflow-auto px-6 pb-6">
              <table data-testid="gap-table" className="w-full border-collapse text-left">
                <thead className="sticky top-0 z-10 bg-surface-2">
                  <tr className="border-b border-border-strong text-gauge text-muted-foreground">
                    <th className="w-6 py-2 font-medium" aria-hidden />
                    <th className="py-2 pr-3 font-medium">Question</th>
                    <th className="py-2 pr-3 font-medium">Why unrecoverable</th>
                    <th className="py-2 pr-3 font-medium">Sole keeper</th>
                    <th className="hidden py-2 pr-3 font-medium lg:table-cell">Last touched</th>
                    <th className="py-2 pr-3 text-right font-medium">Risk</th>
                    <th className="py-2 font-medium">Severity</th>
                  </tr>
                </thead>
                <tbody>
                  {gaps.map((g, i) => {
                    const active = i === activeIndex;
                    return (
                      <Fragment key={g.question}>
                        <tr
                          ref={active ? activeRef : undefined}
                          data-testid="gap-row"
                          onClick={() => navigate(active ? "/gaps" : `/gaps/${slug(g.question)}`)}
                          style={{ animationDelay: `${Math.min(i, 12) * 0.025}s` }}
                          className={cn(
                            "rise cursor-pointer border-b border-border align-top text-[13px] hover:bg-surface-3",
                            active && "bg-refused/10",
                          )}
                        >
                          <td className="py-2.5 pl-0.5 align-middle text-muted-foreground">
                            <ChevronRight
                              className={cn("size-4 transition-transform", active && "rotate-90 text-foreground")}
                              aria-hidden
                            />
                          </td>
                          <td className="py-2.5 pr-3 text-foreground">
                            <span className="block max-w-md leading-5">{g.question}</span>
                            <div className="mt-1 flex flex-wrap items-center gap-x-2 gap-y-1">
                              {g.module && <span className="mono text-label text-muted-foreground">{g.module}</span>}
                              {g.captured_answer && <RecoveredBadge g={g} variant="chip" />}
                            </div>
                          </td>
                          <td className="py-2.5 pr-3 text-text-dim">
                            <span className={cn("block max-w-sm leading-5", !active && "line-clamp-2")}>
                              {g.why_unrecoverable}
                            </span>
                          </td>
                          <td className="mono py-2.5 pr-3 text-inferred">{g.sole_keeper}</td>
                          <td className="mono hidden py-2.5 pr-3 text-muted-foreground lg:table-cell">
                            {g.last_touched}
                          </td>
                          <td className="py-2.5 pr-3 text-right">
                            <Risk n={g.risk} />
                          </td>
                          <td className="py-2.5">
                            <SeverityBadge g={g} />
                          </td>
                        </tr>
                        {active && (
                          <tr data-testid="gap-detail" className="border-b border-border bg-surface-2/40">
                            <td colSpan={7} className="px-3 pb-4 pt-1">
                              <WayForward g={g} onCaptured={refetch} />
                            </td>
                          </tr>
                        )}
                      </Fragment>
                    );
                  })}
                </tbody>
              </table>
            </div>
          )}
        </Pane>
      </div>
    </div>
  );
}
