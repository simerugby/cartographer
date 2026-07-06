import { CircleCheck, OctagonX, Spline } from "lucide-react";
import { cn } from "../lib/cn";

export type Provenance = "grounded" | "inferred" | "refused";

const PROV = {
  grounded: { label: "Grounded", Icon: CircleCheck, fg: "text-verified", bg: "bg-verified/14", bd: "border-verified/40" },
  inferred: { label: "Inferred", Icon: Spline, fg: "text-inferred", bg: "bg-inferred/12", bd: "border-inferred/40" },
  refused: { label: "Refused", Icon: OctagonX, fg: "text-refused", bg: "bg-refused/12", bd: "border-refused/40" },
} as const;

// THE single primitive for grounded/inferred/refused. Always icon (distinct shape) + text label.
export function ProvenanceBadge({ kind, detail, className }: { kind: Provenance; detail?: string; className?: string }) {
  const p = PROV[kind];
  return (
    <span
      role="status"
      aria-label={`${p.label}${detail ? ": " + detail : ""}`}
      className={cn("inline-flex items-center gap-1.5 rounded-sm border px-2 py-0.5 text-label font-medium", p.fg, p.bg, p.bd, className)}
    >
      <p.Icon className="size-3 shrink-0" aria-hidden />
      <span>
        {p.label}
        {detail ? <span className="mono text-text-dim"> · {detail}</span> : null}
      </span>
    </span>
  );
}
