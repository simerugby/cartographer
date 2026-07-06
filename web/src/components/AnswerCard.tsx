import { m } from "motion/react";
import type { Answer } from "../api";
import { cn } from "../lib/cn";
import { dur, ease } from "../lib/motion";
import { CitationChip } from "./CitationChip";
import { LivePill } from "./LivePill";
import { ProvenanceBadge } from "./ProvenanceBadge";

// Grounded answer: badge + the CLICKABLE sentence (the hero) + the real AST-gate token matches + citation.
export function AnswerCard({ a, onJump }: { a: Answer; onJump: () => void }) {
  return (
    <m.div
      initial={{ y: 8, opacity: 0 }}
      animate={{ y: 0, opacity: 1 }}
      transition={{ duration: dur.slow, ease: ease.out }}
      data-testid="answer-card"
      data-route="answer"
      className="mt-4 rounded-md border border-l-2 border-border border-l-verified bg-surface-2 p-4"
    >
      <div className="flex flex-wrap items-center gap-2">
        <ProvenanceBadge kind="grounded" detail={a.citation ?? undefined} />
        {a.live && <LivePill />}
      </div>
      <button
        onClick={onJump}
        data-testid="answer-sentence"
        className="mt-3 block max-w-[70ch] text-left text-[14px] leading-[22px] text-foreground underline-offset-2 decoration-verified hover:underline"
      >
        {a.text}
      </button>
      {a.evidence && a.evidence.length > 0 && (
        <div className="mt-3 flex flex-wrap items-center gap-1.5">
          <span className="text-label text-muted-foreground">grounded in</span>
          {a.evidence.map((t) => (
            <span key={t} className="mono rounded-xs bg-verified/10 px-1.5 py-0.5 text-[12px] leading-4 text-verified underline decoration-verified/50">
              {t}
            </span>
          ))}
        </div>
      )}
      <div className="mt-3">
        {a.citation && <CitationChip citation={a.citation} thread={a.thread_ref} onJump={onJump} />}
      </div>
      {a.thread_url && (
        <div className="mt-2">
          <a href={a.thread_url} target="_blank" rel="noreferrer" className="inline-flex items-center gap-1 text-label text-info hover:underline">
            open the deciding thread ↗
          </a>
        </div>
      )}
      {/* The two-layer verifier's ADVISORY layer (D4 LLM-as-judge): a second opinion. The deterministic
          gate above is the verdict; this only annotates (and can only caution, never override). */}
      {a.judge && (
        <div
          data-testid="answer-judge"
          className={cn(
            "mt-3 rounded-md border px-3 py-2 text-[12.5px] leading-5",
            a.judge.agrees ? "border-verified/25 bg-verified/[0.06] text-text-dim" : "border-inferred/40 bg-inferred/12 text-inferred",
          )}
        >
          <span className="mono text-[10px] uppercase tracking-[0.4px] text-muted-foreground">AI judge · advisory</span>{" "}
          {a.judge.agrees
            ? (a.judge.note || "concurs that the cited source supports the answer.")
            : `caution — ${a.judge.note}`}
          <span className="mt-0.5 block text-gauge text-muted-foreground">
            A second opinion; the deterministic gate is the authoritative verdict.
          </span>
        </div>
      )}
    </m.div>
  );
}
