import { Sparkles } from "lucide-react";
import { useState } from "react";
import { api, type Explain, type GapRow } from "../api";
import { CaptureForm } from "./CaptureForm";
import { ExplainCard } from "./ExplainCard";
import { RecoveredBadge } from "./RecoveredBadge";

// A per-row "Way forward (AI · advisory)" affordance + the knowledge-capture loop. The button is the
// ONLY trigger (never auto-fires — denial-of-wallet). It calls api.explain(module, {for:"gap", question})
// and renders the amber hypothesis + the AI-proposed capture questions via ExplainCard's gap mode; errors
// surface (no silent swallow) with a Retry. Every row here is already a REAL gap (descriptive questions
// were reclassified to "explain" upstream and never logged), so the capture loop is always offered: if a
// teammate already recovered the rationale it shows the teal RecoveredBadge, else the inline CaptureForm.
// Rows without a module can't be explained.
export function WayForward({ g, onCaptured }: { g: GapRow; onCaptured: () => void }) {
  const [explain, setExplain] = useState<Explain | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(false);
  if (!g.module) return null;
  const run = () => {
    if (loading) return;
    setLoading(true);
    setError(false);
    api
      .explain(g.module!, { for: "gap", question: g.question })
      .then(setExplain)
      .catch(() => setError(true))
      .finally(() => setLoading(false));
  };
  // An already-recovered gap shows its teal answer and needs no further action.
  if (g.captured_answer) {
    return (
      <div className="mt-2">
        <RecoveredBadge g={g} variant="full" />
      </div>
    );
  }
  return (
    <div className="mt-2 space-y-2">
      {!explain && !error && (
        <button
          data-testid="way-forward-button"
          onClick={run}
          disabled={loading}
          className="inline-flex items-center gap-1 rounded-sm border border-inferred/50 bg-inferred/12 px-2 py-1 text-[11px] font-medium text-inferred hover:bg-inferred/20 disabled:opacity-60"
        >
          <Sparkles className="size-3" aria-hidden />
          {loading ? "Reasoning…" : "Way forward (AI · advisory)"}
        </button>
      )}
      {error && (
        <div
          data-testid="explain-error"
          className="rounded-md border border-l-2 border-border border-l-inferred bg-surface-2 p-3"
        >
          <p className="text-code text-text-dim">Live AI couldn’t be reached — reauthenticate or retry.</p>
          <button
            onClick={run}
            className="mt-2 inline-flex items-center gap-1.5 rounded-md border border-border-strong bg-surface-3 px-3 py-1.5 text-[13px] font-medium text-foreground hover:bg-overlay"
          >
            Retry
          </button>
        </div>
      )}
      {explain && <ExplainCard e={explain} />}
      {/* The capture loop is always available for a real gap — record the recovered rationale. */}
      <CaptureForm g={g} onCaptured={onCaptured} />
    </div>
  );
}
