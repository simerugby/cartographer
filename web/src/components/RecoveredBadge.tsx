import { CircleCheck } from "lucide-react";
import type { GapRow } from "../api";

// A TEAL/verified badge for a gap whose rationale a human recovered and wrote down: the knowledge is
// now proven-by-a-human, so it earns the teal brand (vs the amber hypothesis). `chip` is the compact
// inline marker; `full` adds the captured rationale prose + a mono "recovered by …" footer.
export function RecoveredBadge({ g, variant = "chip" }: { g: GapRow; variant?: "chip" | "full" }) {
  const chip = (
    <span
      data-testid="recovered-badge"
      className="mono inline-flex items-center gap-1 rounded-xs border border-verified/60 bg-verified/14 px-2 py-0.5 text-[11px] font-semibold uppercase tracking-[0.3px] text-verified"
    >
      <CircleCheck className="size-3 shrink-0" aria-hidden /> Recovered ✓
    </span>
  );
  if (variant === "chip") return chip;
  return (
    <div className="mt-2 rounded-md border border-verified/30 bg-verified/[0.06] p-3">
      {chip}
      {g.captured_answer && (
        <p className="mt-2 text-[14px] leading-[22px] text-foreground">{g.captured_answer}</p>
      )}
      <p className="mono mt-2 text-[11px] text-text-dim">
        recovered by {g.captured_name ? `${g.captured_name} (self-reported)` : (g.captured_by ?? "anonymous")} ·{" "}
        {g.captured_at}
      </p>
    </div>
  );
}
