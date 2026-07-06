import { ChevronDown } from "lucide-react";
import { AnimatePresence, m } from "motion/react";
import { useEffect, useState } from "react";
import type { GapRow } from "../api";
import { cn } from "../lib/cn";
import { RecoveredBadge } from "./RecoveredBadge";
import { severity, SeverityBadge } from "./severity";
import { WayForward } from "./WayForward";

function Risk({ n }: { n: number }) {
  return (
    <span className="inline-flex gap-0.5" aria-label={`bus-factor risk ${n} of 3`}>
      {[1, 2, 3].map((i) => (
        <span key={i} className={cn("h-3 w-1 rounded-[1px]", i <= n ? "bg-refused" : "bg-text-faint")} />
      ))}
    </span>
  );
}

// The ledger. A freshly-refused gap (stampKey) lands at top with the "thunk" spring stamp. onCaptured
// lets the parent refetch when a row's rationale is recovered (so it flips to the teal Recovered state).
export function GapReport({
  gaps,
  stampKey,
  onCaptured = () => {},
}: {
  gaps: GapRow[];
  stampKey: string | null;
  onCaptured?: () => void;
}) {
  // Rows are COLLAPSED by default — click to reveal the AI way-forward + the capture form (otherwise
  // every row's form is open at once and the report is unreadable). A freshly-refused gap auto-opens
  // (via the effect), and stays toggleable: `open` is the single source of truth so a click can re-close it.
  const [open, setOpen] = useState<string | null>(null);
  useEffect(() => {
    if (stampKey) setOpen(stampKey);
  }, [stampKey]);
  return (
    <div data-testid="gap-report" className="h-full overflow-auto p-4" aria-live="polite">
      <h3 className="font-display text-[16px] font-semibold leading-6 text-foreground">
        Bus-factor gap report: what walks out the door when they leave.
      </h3>
      <p className="mt-1 text-label text-muted-foreground">
        Decisions no one wrote down. When their authors leave, this knowledge leaves with them.
      </p>
      {gaps.length === 0 ? (
        <p className="mt-6 text-code text-muted-foreground">
          No gaps yet. Ask something whose <span className="italic">why</span> was never written down.
        </p>
      ) : (
        <div className="mt-4 space-y-2">
          <AnimatePresence initial={false}>
            {gaps.map((g) => {
              const fresh = g.question === stampKey;
              const high = severity(g).high; // fresh-row accent matches the badge tone (red vs amber)
              const isOpen = open === g.question;
              return (
                <m.div
                  key={g.question}
                  data-testid="gap-row"
                  layout
                  initial={fresh ? { opacity: 0, y: 6 } : false}
                  animate={{ opacity: 1, y: 0 }}
                  transition={{ duration: 0.2, delay: fresh ? 0.16 : 0 }}
                  className={cn(
                    "rounded-md border bg-surface-2 p-3",
                    fresh ? (high ? "border-refused/50" : "border-inferred/50") : "border-border",
                  )}
                >
                  {/* The clickable summary: badge (+ Recovered) · keeper · chevron, then question + reason. */}
                  <button
                    type="button"
                    onClick={() => setOpen(isOpen ? null : g.question)}
                    aria-expanded={isOpen}
                    className="block w-full text-left"
                  >
                    <div className="flex items-center justify-between gap-2">
                      <div className="flex flex-wrap items-center gap-1.5">
                        <SeverityBadge g={g} fresh={fresh} />
                        {g.captured_answer && <RecoveredBadge g={g} variant="chip" />}
                      </div>
                      <div className="flex shrink-0 items-center gap-2">
                        <span className="mono text-label text-inferred">{g.sole_keeper}</span>
                        <ChevronDown
                          className={cn("size-3.5 text-text-dim transition-transform", isOpen && "rotate-180")}
                          aria-hidden
                        />
                      </div>
                    </div>
                    <p className="mt-2 text-[13.5px] font-medium leading-5 text-foreground">{g.question}</p>
                    <p className={cn("mt-1 text-label leading-5 text-muted-foreground", !isOpen && "line-clamp-2")}>
                      {g.why_unrecoverable}
                    </p>
                    <div className="mt-2 flex flex-wrap items-center gap-x-3 gap-y-1 text-label text-muted-foreground">
                      {g.module && <span className="mono text-text-dim">{g.module}</span>}
                      <span>last touched {g.last_touched}</span>
                      <span className="inline-flex items-center gap-1.5">
                        risk <Risk n={g.risk} />
                      </span>
                    </div>
                  </button>

                  {/* Expanded only: the AI way-forward + the knowledge-capture form. */}
                  {isOpen && <WayForward g={g} onCaptured={onCaptured} />}
                </m.div>
              );
            })}
          </AnimatePresence>
        </div>
      )}
    </div>
  );
}
