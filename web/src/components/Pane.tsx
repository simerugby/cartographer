import type { ReactNode } from "react";
import { cn } from "../lib/cn";

type Status = "ok" | "inferred" | "gaps" | "none";

// An instrument pane: a 28px bezel gauge header + a body with faint teal corner ticks.
export function Pane({
  label,
  status = "ok",
  right,
  children,
  bodyClass,
  className,
}: {
  label: string;
  status?: Status;
  right?: ReactNode;
  children: ReactNode;
  bodyClass?: string;
  className?: string;
}) {
  const dot =
    status === "ok" ? "bg-verified" : status === "inferred" ? "bg-inferred" : status === "gaps" ? "bg-refused" : "bg-text-faint";
  return (
    <section className={cn("flex h-full min-h-0 flex-col bg-surface-2", className)}>
      <div className="flex h-7 shrink-0 items-center justify-between border-b border-border-bezel bg-bezel px-3">
        <span className="text-gauge text-text-dim">{label}</span>
        {right ?? <span className={cn("size-1.5 rounded-full", dot)} aria-hidden />}
      </div>
      <div className={cn("relative min-h-0 flex-1 overflow-hidden", bodyClass)}>
        <span className="pointer-events-none absolute left-0 top-0 h-[6px] w-px bg-verified/30" aria-hidden />
        <span className="pointer-events-none absolute left-0 top-0 h-px w-[6px] bg-verified/30" aria-hidden />
        <span className="pointer-events-none absolute bottom-0 right-0 h-[6px] w-px bg-verified/30" aria-hidden />
        <span className="pointer-events-none absolute bottom-0 right-0 h-px w-[6px] bg-verified/30" aria-hidden />
        {children}
      </div>
    </section>
  );
}
