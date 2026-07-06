import { m } from "motion/react";
import type { Answer } from "../api";
import { dur, ease } from "../lib/motion";
import { CitationChip } from "./CitationChip";
import { LivePill } from "./LivePill";
import { ProvenanceBadge } from "./ProvenanceBadge";

// The code is real and cited — but the WHY was never written down. Inferred, not proven; a gap is logged.
export function PartialCard({ a, onJump }: { a: Answer; onJump: () => void }) {
  return (
    <m.div
      initial={{ y: 8, opacity: 0 }}
      animate={{ y: 0, opacity: 1 }}
      transition={{ duration: dur.slow, ease: ease.out }}
      data-testid="answer-card"
      data-route="partial"
      className="mt-4 rounded-md border border-l-2 border-border border-l-inferred bg-surface-2 p-4"
    >
      <div className="flex flex-wrap items-center gap-2">
        <ProvenanceBadge kind="inferred" detail={a.citation ?? undefined} />
        {a.live && <LivePill />}
      </div>
      <p className="mt-3 text-[14px] leading-[22px] text-foreground">
        The code checks out — the <span className="italic">why</span> was never written down.
      </p>
      {a.text && <p className="mt-2 text-code text-text-dim">{a.text}</p>}
      {a.evidence && a.evidence.length > 0 && (
        <div className="mt-3 flex flex-wrap items-center gap-1.5">
          <span className="text-label text-muted-foreground">inferred from</span>
          {a.evidence.map((t) => (
            <span key={t} className="mono rounded-xs bg-inferred/12 px-1.5 py-0.5 text-[12px] leading-4 text-inferred">
              {t}
            </span>
          ))}
        </div>
      )}
      <div className="mt-3">
        {a.citation && <CitationChip citation={a.citation} thread={null} onJump={onJump} />}
      </div>
      <p className="mt-3 text-label text-muted-foreground">
        Logged as a knowledge-risk — the code is documented, the decision isn’t.
      </p>
    </m.div>
  );
}
