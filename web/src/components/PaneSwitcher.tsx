import { FileSearch, MapIcon, MessageCircleQuestion } from "lucide-react";
import { cn } from "../lib/cn";

// Compact-mode pane ROUTER (not a content tab): a segmented control that chooses which of the
// three cockpit regions — Map · Ask · Proof — is the single visible column below 1024px. Each
// segment is a real tab (role="tab", aria-selected) inside a role="tablist"; the panes themselves
// are the tabpanels (wired in AskView). Tap targets are >=24px (h-9 = 36px).
export type CompactPane = "map" | "ask" | "proof";

const SEGS: { id: CompactPane; label: string; Icon: typeof MapIcon }[] = [
  { id: "map", label: "Map", Icon: MapIcon },
  { id: "ask", label: "Ask", Icon: MessageCircleQuestion },
  { id: "proof", label: "Proof", Icon: FileSearch },
];

export function PaneSwitcher({
  active,
  onChange,
  gapCount = 0,
}: {
  active: CompactPane;
  onChange: (pane: CompactPane) => void;
  gapCount?: number;
}) {
  return (
    <div
      role="tablist"
      aria-label="Cockpit panes"
      className="flex shrink-0 items-stretch gap-1 border-b border-border bg-bezel p-1"
    >
      {SEGS.map(({ id, label, Icon }) => {
        const selected = active === id;
        return (
          <button
            key={id}
            role="tab"
            id={`pane-tab-${id}`}
            aria-selected={selected}
            aria-controls={`pane-region-${id}`}
            data-testid={`pane-switch-${id}`}
            tabIndex={selected ? 0 : -1}
            onClick={() => onChange(id)}
            className={cn(
              "flex h-9 flex-1 items-center justify-center gap-1.5 rounded-md text-label font-medium transition-colors",
              selected ? "bg-verified/15 text-verified" : "text-text-dim hover:bg-surface-3 hover:text-foreground",
            )}
          >
            <Icon className="size-4 shrink-0" aria-hidden />
            <span>{label}</span>
            {id === "proof" && gapCount > 0 && (
              <span className="rounded-full bg-refused/15 px-1.5 text-[10px] text-refused">{gapCount}</span>
            )}
          </button>
        );
      })}
    </div>
  );
}
