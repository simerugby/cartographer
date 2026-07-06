import { Info, RotateCcw } from "lucide-react";
import { m } from "motion/react";
import { dur, ease } from "../lib/motion";

// A transport/infra failure — NOT a refusal. Calm, amber/info, retryable, and records nothing. An
// optional `reason` (e.g. a route="error" reauth hint) replaces the generic infra line when present.
export function ErrorCard({ onRetry, reason }: { onRetry: () => void; reason?: string }) {
  return (
    <m.div
      initial={{ y: 8, opacity: 0 }}
      animate={{ y: 0, opacity: 1 }}
      transition={{ duration: dur.slow, ease: ease.out }}
      data-testid="error-card"
      className="mt-4 rounded-md border border-l-2 border-border border-l-inferred bg-surface-2 p-4"
    >
      <div className="flex items-start gap-2">
        <Info className="mt-0.5 size-4 shrink-0 text-inferred" aria-hidden />
        <div className="min-w-0">
          <p className="text-[14px] leading-[22px] text-foreground">Request failed.</p>
          <p className="mt-1 text-code text-text-dim">
            {reason ??
              "Couldn’t reach the service. This is an infrastructure hiccup, not a verdict — nothing was logged."}
          </p>
        </div>
      </div>
      <button
        onClick={onRetry}
        data-testid="retry"
        className="mt-3 inline-flex h-9 items-center gap-1.5 rounded-md border border-border-strong bg-surface-3 px-3 text-[13px] font-medium text-foreground hover:bg-overlay"
      >
        <RotateCcw className="size-3.5" aria-hidden /> Retry
      </button>
    </m.div>
  );
}
