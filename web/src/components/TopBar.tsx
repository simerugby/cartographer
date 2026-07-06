import { Network } from "lucide-react";

export function TopBar({ modules }: { modules: number }) {
  return (
    <header className="flex h-12 shrink-0 items-center justify-between border-b border-border bg-background px-4">
      <div className="flex items-center gap-2">
        <Network className="size-4 text-verified" aria-hidden />
        <span className="font-display text-[15px] font-semibold tracking-[-0.3px] text-foreground">Cartographer</span>
        <span className="ml-2 hidden text-label text-muted-foreground lg:inline">
          Why is this code the way it is? Prove it, or refuse to guess.
        </span>
      </div>
      <span className="mono hidden items-center gap-1.5 rounded-full border border-border bg-surface-2 px-3 py-1 text-[12px] text-text-dim md:inline-flex">
        werkzeug · {modules} modules
      </span>
    </header>
  );
}
