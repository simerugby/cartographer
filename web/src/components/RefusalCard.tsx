import { Check, CircleCheck, X } from "lucide-react";
import { m } from "motion/react";
import { Link } from "react-router-dom";
import type { Answer } from "../api";
import { dur, ease } from "../lib/motion";
import { ProvenanceBadge } from "./ProvenanceBadge";

// A confident verdict, not an error. Red confined to the badge, the left accent, and the CTA.
export function RefusalCard({ a }: { a: Answer }) {
  const checked = a.checked ?? [];
  const matched = checked.filter(([, ok]) => ok).length;
  const where = a.attempted_citation ?? (a.thread_ref ? `PR #${a.thread_ref}` : "PR #—");

  return (
    <m.div
      initial={{ y: 8, opacity: 0 }}
      animate={{ y: 0, opacity: 1 }}
      transition={{ duration: dur.slow, ease: ease.out }}
      data-testid="answer-card"
      data-route="gap"
      className="mt-4 rounded-md border border-l-2 border-border border-l-refused bg-surface-2 p-4"
    >
      <ProvenanceBadge kind="refused" detail="no rationale in source" />
      <p className="mt-3 max-w-[70ch] text-[14px] leading-[22px] text-foreground">
        I can’t prove this from the source. No commit or PR explains the decision; the reason lives only in
        someone’s head.
      </p>
      <p className="mt-2 text-code text-text-dim">
        <span className="text-muted-foreground">Why:</span> {a.reason}
      </p>

      {/* The deterministic gate's verdict, in the open. */}
      <p className="mono mt-3 text-[12px] leading-4 text-muted-foreground">
        Verifier: <span className="text-refused">{matched}</span>/{checked.length} rationale tokens matched in{" "}
        <span className="text-text-dim">{where}</span>
      </p>
      <details data-testid="checked-spans" className="mt-2 text-code">
        <summary className="cursor-pointer select-none text-label text-info hover:underline">
          show what the gate checked
        </summary>
        <div className="mt-2 space-y-1">
          {checked.length === 0 ? (
            <p className="text-code text-muted-foreground">no candidate rationale to check</p>
          ) : (
            checked.map(([token, ok, why], i) => (
              <div key={`${token}-${i}`} data-testid="checked-row" className="flex items-start gap-2">
                {ok ? (
                  <Check className="mt-0.5 size-3 shrink-0 text-verified" aria-hidden />
                ) : (
                  <X className="mt-0.5 size-3 shrink-0 text-refused" aria-hidden />
                )}
                {/* The drafted evidence token can be long (a model sometimes returns a docstring
                    fragment); clamp it to one line so it never overflows the narrow pane (full on hover). */}
                <div className="min-w-0 flex-1">
                  <span
                    title={token}
                    className="mono block max-w-full truncate rounded-xs bg-surface-3 px-1.5 py-0.5 text-[12px] leading-4 text-foreground"
                  >
                    {token}
                  </span>
                  <span className="mt-0.5 block break-words text-text-dim">{why}</span>
                </div>
              </div>
            ))
          )}
        </div>
      </details>

      {/* The gap is auto-saved by /api/ask — this is a confirmation, not a "log it" action. The link
          opens the full bus-factor report page (a real navigation, not a no-op tab toggle). */}
      <div className="mt-3 flex flex-wrap items-center gap-3">
        <span className="inline-flex items-center gap-1.5 text-[13px] font-medium text-verified">
          <CircleCheck className="size-3.5 shrink-0" aria-hidden />
          Logged to the bus-factor report ✓
        </span>
        <Link to="/gaps" data-testid="view-gap" className="text-label text-info hover:underline">
          View the gap report →
        </Link>
      </div>
      <p className="mt-2 max-w-[70ch] text-label text-muted-foreground">
        Try a narrower question about a specific symbol or file. If a PR documents <span className="italic">that</span>{" "}
        decision, I can cite it.
      </p>
    </m.div>
  );
}
