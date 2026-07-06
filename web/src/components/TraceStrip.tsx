import { Check, Minus, X } from "lucide-react";
import { cn } from "../lib/cn";

// "note" = a neutral, non-failing outcome (e.g. an "explain" route: the gate found no documented proof,
// but that's reconstructable — NOT a red error). Renders amber, never red.
export type TraceState = "pending" | "running" | "ok" | "fail" | "note";
// `kind` labels which AGENT capability ran this step (llm/tool/gate/route/memory) so the trace reads
// as the agent's own steps, not a black box; `meta` is the dim mono receipt (model id, tool names…).
export type StepKind = "llm" | "tool" | "gate" | "route" | "memory";
export type Step = {
  label: string;
  artifact?: string;
  state: TraceState;
  kind?: StepKind;
  meta?: string;
  metaTitle?: string;
};

// The role chip color reuses existing tokens only: llm/tool = info, gate = verified, memory = inferred,
// route = dim. No new colors.
const KIND_CHIP: Record<StepKind, { text: string; color: string }> = {
  llm: { text: "llm", color: "text-info" },
  tool: { text: "tool", color: "text-info" },
  gate: { text: "gate", color: "text-verified" },
  route: { text: "route", color: "text-text-dim" },
  memory: { text: "memory", color: "text-inferred" },
};

// The verifier in the open: classify -> retrieve -> draft -> verify -> route -> memory, each tagged with
// the agent capability that ran it (a role chip) and resolving to a real artifact + a dim mono receipt.
export function TraceStrip({ steps }: { steps: Step[] }) {
  if (!steps.length) return null;
  return (
    <div aria-live="polite" className="mt-3 space-y-1.5">
      {steps.map((s, i) => {
        const chip = s.kind ? KIND_CHIP[s.kind] : null;
        const labelColor =
          s.state === "fail" ? "text-refused" : s.state === "note" ? "text-inferred"
            : s.state === "ok" ? "text-text-dim" : "text-muted-foreground";
        return (
          <div key={i} data-testid="trace-step" data-kind={s.kind} className="text-code">
            {/* First line wraps gracefully so a long label/artifact never pushes content off-screen. */}
            <div className="flex flex-wrap items-center gap-x-2 gap-y-0.5">
              {s.state === "ok" ? (
                <Check className="size-3 shrink-0 text-verified" aria-hidden />
              ) : s.state === "fail" ? (
                <X className="size-3 shrink-0 text-refused" aria-hidden />
              ) : s.state === "note" ? (
                <Minus className="size-3 shrink-0 text-inferred" aria-hidden />
              ) : (
                <span
                  className={cn(
                    "size-3 shrink-0 rounded-full",
                    s.state === "running" ? "animate-pulse bg-verified" : "bg-text-faint",
                  )}
                />
              )}
              {chip && (
                <span className={cn("mono shrink-0 text-[10px] uppercase tracking-[0.4px]", chip.color)}>
                  {chip.text}
                </span>
              )}
              <span className={labelColor}>{s.label}</span>
              {s.artifact && (
                <span className={cn(s.state === "fail" ? "text-refused" : s.state === "note" ? "text-inferred" : "text-text-dim")}>
                  → {s.artifact}
                </span>
              )}
            </div>
            {/* The dim mono receipt on its own indented line — never clipped in a narrow pane. */}
            {s.meta && (
              <div className="mono pl-5 text-[11px] leading-4 text-text-dim" title={s.metaTitle}>
                {s.meta}
              </div>
            )}
          </div>
        );
      })}
    </div>
  );
}
