import { CircleCheck, Sparkles } from "lucide-react";
import type { ReactNode } from "react";
import { Link } from "react-router-dom";
import type { Explain, ExplainGapSynthesis, ExplainModuleSynthesis } from "../api";
import { ProvenanceBadge } from "./ProvenanceBadge";

// The FIXED honesty banner — the same string in module and gap mode, so the label can never drift.
const BANNER = "AI reasoning — a hypothesis from the code & connections, NOT proven";

function isGap(s: ExplainModuleSynthesis | ExplainGapSynthesis | null): s is ExplainGapSynthesis {
  return !!s && "way_forward" in s;
}

// The hypothesis lead — a small uppercase sublabel + the best-effort answer rendered prominently. The
// same shape in module and gap mode so a reader always sees "this is the AI's guess" before the prose.
function HypothesisLead({ text }: { text: string }) {
  return (
    <div>
      <div className="text-gauge font-semibold uppercase tracking-[0.4px] text-inferred/70">
        Best-effort answer · hypothesis
      </div>
      <p data-testid="explain-hypothesis" className="mt-1 text-[15px] font-medium leading-[23px] text-inferred">
        {text}
      </p>
    </div>
  );
}

// A teal grounded chip for a single basis fact (import-graph neighbor / symbol / deciding PR).
function BasisChip({ children, to }: { children: ReactNode; to?: string }) {
  const cls =
    "mono inline-flex max-w-full items-center gap-1 rounded-xs border border-verified/40 bg-verified/14 px-1.5 py-0.5 text-[12px] leading-4 text-verified";
  return to ? (
    <Link to={to} className={`${cls} hover:bg-verified/20`}>
      {children}
    </Link>
  ) : (
    <span className={cls}>{children}</span>
  );
}

function shortName(path: string) {
  return path.split("/").pop() ?? path;
}

// The AI EXPLAINER card. DELIBERATELY DISTINCT from AnswerCard: a dashed amber frame + a Sparkles
// glyph so a judge can never mistake it for a proven answer. Two physically separate halves:
//   - GROUNDED/teal `basis` (import-graph neighbors as links, indexed symbols, the deciding PR as a
//     teal chip) under a Grounded badge — these are deterministic facts.
//   - AMBER `synthesis` (prose only, NO CitationChip) under the fixed banner + an Inferred badge.
// Degraded (available:false): render the teal basis + an amber "run locally to synthesize" note.
export function ExplainCard({ e }: { e: Explain }) {
  const gapMode = e.synthesis ? isGap(e.synthesis) : false;
  return (
    <div
      data-testid="explain-card"
      data-available={e.available}
      className="mt-4 rounded-md border border-dashed border-inferred/50 bg-inferred/[0.04] p-4"
    >
      {/* Header: a distinct Sparkles glyph marks this as AI synthesis, not a proven answer. */}
      <div className="flex flex-wrap items-center gap-2">
        <span className="inline-flex items-center gap-1.5 text-[13px] font-medium text-inferred">
          <Sparkles className="size-3.5 shrink-0" aria-hidden />
          Explain beyond the source {gapMode ? "· way forward" : ""}
        </span>
        <span className="ml-auto text-gauge text-muted-foreground">advisory</span>
      </div>

      {/* TEAL basis — the GROUNDED facts (import graph + symbols + deciding PR). */}
      <div className="mt-3 rounded-md border border-verified/30 bg-verified/[0.06] p-3">
        <div className="flex flex-wrap items-center gap-2">
          <ProvenanceBadge kind="grounded" detail="from the import graph & index" />
        </div>

        {(e.basis.imports.length > 0 || e.basis.imported_by.length > 0) && (
          <div className="mt-3 space-y-2">
            {e.basis.imports.length > 0 && (
              <div className="flex flex-wrap items-center gap-1.5">
                <span className="text-label text-muted-foreground">imports</span>
                {e.basis.imports.map((p) => (
                  <BasisChip key={p} to={`/module/${p}`}>
                    {shortName(p)}
                  </BasisChip>
                ))}
              </div>
            )}
            {e.basis.imported_by.length > 0 && (
              <div className="flex flex-wrap items-center gap-1.5">
                <span className="text-label text-muted-foreground">imported by</span>
                {e.basis.imported_by.map((p) => (
                  <BasisChip key={p} to={`/module/${p}`}>
                    {shortName(p)}
                  </BasisChip>
                ))}
              </div>
            )}
          </div>
        )}

        {e.basis.symbols.length > 0 && (
          <div className="mt-2 flex flex-wrap items-center gap-1.5">
            <span className="text-label text-muted-foreground">indexed symbols</span>
            {e.basis.symbols.slice(0, 12).map((s) => (
              <BasisChip key={s}>{s}</BasisChip>
            ))}
            {e.basis.symbols.length > 12 && (
              <span className="text-label text-muted-foreground">+{e.basis.symbols.length - 12} more</span>
            )}
          </div>
        )}

        {/* The deciding PR is a REAL provenance fact -> a teal chip in basis. NEVER in the amber block. */}
        {e.basis.thread_ref != null && (
          <div className="mt-2 flex flex-wrap items-center gap-1.5">
            <span className="text-label text-muted-foreground">deciding thread</span>
            <span className="mono inline-flex items-center gap-1 rounded-xs border border-verified/40 bg-verified/14 px-1.5 py-0.5 text-[12px] leading-4 text-verified">
              <CircleCheck className="size-3 shrink-0" aria-hidden /> PR #{e.basis.thread_ref}
            </span>
          </div>
        )}
      </div>

      {/* AMBER synthesis — physically separate. Prose only, NO CitationChip. The FIXED banner is
          ALWAYS present (so the honesty label can never drift); the body is either the synthesis prose
          or, when degraded (available:false), the live-only note. The teal basis above always renders. */}
      <div className="mt-3 rounded-md border border-inferred/40 bg-inferred/12 p-3" data-testid="explain-synthesis">
        <div className="flex flex-wrap items-center gap-2">
          <ProvenanceBadge kind="inferred" className="shrink-0" />
          <span className="text-[13px] font-medium text-inferred">{BANNER}</span>
        </div>
        {e.synthesis ? (
          <div className="mt-3 space-y-3 text-[14px] leading-[22px] text-inferred/95">
            {isGap(e.synthesis) ? (
              <>
                <HypothesisLead text={e.synthesis.hypothesis} />
                <p>{e.synthesis.risk_plain}</p>
                <div>
                  <h4 className="text-label font-semibold uppercase tracking-[0.4px] text-inferred/80">
                    Questions to ask the knowledge-holder
                  </h4>
                  <ul className="mt-2 list-disc space-y-1.5 pl-5">
                    {(e.synthesis.capture_questions ?? []).map((q, i) => (
                      <li key={i}>{q}</li>
                    ))}
                  </ul>
                </div>
                <div>
                  <h4 className="text-label font-semibold uppercase tracking-[0.4px] text-inferred/80">Way forward</h4>
                  <ol className="mt-2 list-decimal space-y-1.5 pl-5">
                    {(e.synthesis.way_forward ?? []).map((step, i) => (
                      <li key={i}>{step}</li>
                    ))}
                  </ol>
                </div>
              </>
            ) : e.synthesis.likely_answer ? (
              <>
                <HypothesisLead text={e.synthesis.likely_answer} />
                {e.synthesis.reasoning && <p>{e.synthesis.reasoning}</p>}
                <div>
                  <h4 className="text-label font-semibold uppercase tracking-[0.4px] text-inferred/80">
                    Questions the source &amp; PRs don&apos;t answer
                  </h4>
                  <ul className="mt-2 list-disc space-y-1.5 pl-5">
                    {(e.synthesis.open_questions ?? []).map((q, i) => (
                      <li key={i}>{q}</li>
                    ))}
                  </ul>
                </div>
              </>
            ) : (
              // Transition tolerance: a not-yet-rebaked legacy cache (what_it_does/why_it_matters).
              <>
                {e.synthesis.what_it_does && <p>{e.synthesis.what_it_does}</p>}
                {e.synthesis.why_it_matters && <p>{e.synthesis.why_it_matters}</p>}
                <div>
                  <h4 className="text-label font-semibold uppercase tracking-[0.4px] text-inferred/80">
                    Questions the source &amp; PRs don&apos;t answer
                  </h4>
                  <ul className="mt-2 list-disc space-y-1.5 pl-5">
                    {(e.synthesis.open_questions ?? []).map((q, i) => (
                      <li key={i}>{q}</li>
                    ))}
                  </ul>
                </div>
              </>
            )}
          </div>
        ) : e.source === "live-unavailable" ? (
          <p data-testid="explain-degraded" className="mt-3 text-[13px] leading-5 text-inferred/95">
            Live AI is unavailable right now — reauthenticate (the Vertex/ADC session likely expired: run{" "}
            <span className="mono">gcloud auth application-default login</span>) and retry. The grounded import-graph
            basis above is always shown.
          </p>
        ) : (
          <p data-testid="explain-degraded" className="mt-3 text-[13px] leading-5 text-inferred/95">
            AI synthesis is live-only on this instance — run locally (<span className="mono">run-local.bat</span>) to
            synthesize. The grounded import-graph basis above is always shown.
          </p>
        )}
      </div>
    </div>
  );
}
