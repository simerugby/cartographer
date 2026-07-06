import { FileQuestion, ShieldOff } from "lucide-react";
import { m } from "motion/react";
import type { GapRow } from "../api";
import { cn } from "../lib/cn";
import { spring } from "../lib/motion";

// The severity of a row, so the label matches reality (concern: not every undocumented module is a
// "bus-factor gap"). A `partial` (kind="undocumented") or a low-risk refusal reads as a milder amber
// "undocumented why"; only a real refusal on a single-owner/high-risk module gets the red BUS-FACTOR
// GAP stamp. The label is ALWAYS horizontal (no rotation).
export function severity(g: GapRow) {
  const high = g.kind !== "undocumented" && g.risk >= 3;
  return high
    ? { label: "Bus-factor gap", Icon: ShieldOff, high: true }
    : { label: g.kind === "undocumented" ? "Undocumented why" : "No recorded why", Icon: FileQuestion, high: false };
}

export function SeverityBadge({ g, fresh = false }: { g: GapRow; fresh?: boolean }) {
  const { label, Icon, high } = severity(g);
  const badge = (
    <span
      className={cn(
        "mono inline-flex items-center gap-1 rounded-xs border px-2 py-0.5 text-[11px] font-semibold uppercase tracking-[0.3px]",
        high ? "border-refused/60 bg-refused/12 text-refused" : "border-inferred/50 bg-inferred/12 text-inferred",
      )}
    >
      <Icon className="size-3 shrink-0" aria-hidden /> {label}
    </span>
  );
  // Fresh rows get a subtle scale-in to draw the eye — straight, never rotated.
  return fresh ? (
    <m.span
      initial={{ scale: 1.25, opacity: 0 }}
      animate={{ scale: 1, opacity: 1 }}
      transition={spring.thunk}
      style={{ willChange: "transform", transformOrigin: "left center", display: "inline-block" }}
    >
      {badge}
    </m.span>
  ) : (
    badge
  );
}
