import {
  Bot,
  ChevronRight,
  LayoutGrid,
  MessageCircleQuestion,
  OctagonX,
  Network,
  Radio,
  ShieldCheck,
} from "lucide-react";
import type { LucideIcon } from "lucide-react";
import { useNavigate } from "react-router-dom";
import { Pane } from "../components/Pane";
import { cn } from "../lib/cn";

// Q_GROUNDED + Q_REFUSE are real CACHED golden questions (verified against the gate) — keep them EXACT
// so the deep-links resolve on the cached/deployed path.
const Q_GROUNDED =
  "Why does Local wrap a ContextVar and copy the dict on every write instead of mutating in place?";
const Q_REFUSE = "Why does Local depend on Redis for cross-process context sharing?";
// Q_LIVE targets a NON-core module (datastructures/headers.py): it is NOT cached — answered live (or an
// honest amber partial) only in HYBRID mode (run-local.bat). That's the point of the live beat.
const Q_LIVE = "Why is EnvironHeaders built this way?";

type Tone = "verified" | "inferred" | "refused";

type Beat = {
  icon: LucideIcon;
  kicker: string;
  title: string;
  detail: string;
  tone: Tone;
  // A route to jump to (the demo action), or null for a static, spoken-only beat.
  to: string | null;
  cta?: string;
  note?: string;
};

// The ≤5-min video script. Each beat is one screen; the button drives the app to that exact state.
const BEATS: Beat[] = [
  {
    icon: LayoutGrid,
    kicker: "00:00 · what am I looking at",
    title: "The provenance map",
    detail:
      "All 52 Werkzeug modules, clustered into 7 package communities. Teal = proven (cited to a deciding PR); amber = inferred. Nine are proven today; the rest are honestly marked.",
    tone: "verified",
    to: "/",
    cta: "Open the overview",
  },
  {
    icon: Bot,
    kicker: "00:30 · what's under the hood",
    title: "An ADK + Gemini agent, not just a gate",
    detail:
      "Two LlmAgents reason (classify with gemini-2.5-flash-lite, draft with gemini-2.5-pro), a custom MCP toolset retrieves the real source + history, an ADK Workflow routes the verdict, and memory remembers. The deterministic gate is the guardrail: the model proposes, the gate disposes.",
    tone: "verified",
    to: "/ask",
    cta: "See the agent trace",
  },
  {
    icon: MessageCircleQuestion,
    kicker: "00:45 · prove a decision",
    title: "Grounded: “why X, not Y”",
    detail:
      "Ask why Local copies the dict on every write. A one-line answer, the exact file:line, and the deciding PR. One click jumps the code view to the cited span.",
    tone: "verified",
    to: `/ask?q=${encodeURIComponent(Q_GROUNDED)}`,
    cta: "Ask the grounded question",
  },
  {
    icon: OctagonX,
    kicker: "01:45 · the differentiator",
    title: "Honest refusal → a bus-factor gap",
    detail:
      "Ask a false premise (“depends on Redis”). A generic assistant would invent a reason. The deterministic gate names the ungrounded token, REFUSES, and logs the refusal as a gap.",
    tone: "refused",
    to: `/ask?q=${encodeURIComponent(Q_REFUSE)}`,
    cta: "Watch it refuse",
  },
  {
    icon: Network,
    kicker: "02:45 · at scale",
    title: "The bus-factor report",
    detail:
      "Every refusal lands here: the modules whose “why” lives only in one head, ranked by single-author concentration and pseudonymized. The knowledge-risk made legible.",
    tone: "refused",
    to: "/gaps",
    cta: "Open the gap report",
  },
  {
    icon: Radio,
    kicker: "03:30 · real-time (local)",
    title: "Live: ask about any module",
    detail:
      "EnvironHeaders is a non-core module, so there is no cached answer. Run locally and Gemini answers in real time: either grounded at file:line, or an honest amber partial (“the code checks out, but the why was never written down”).",
    tone: "inferred",
    to: `/ask?q=${encodeURIComponent(Q_LIVE)}`,
    cta: "Ask a live question",
    note: "Needs run-local.bat (HYBRID mode + your own gcloud ADC). The deployed service stays cached.",
  },
  {
    icon: ShieldCheck,
    kicker: "04:30 · the honesty proof",
    title: "Zero fabrications, re-runnable",
    detail:
      "The verdict is a deterministic AST gate (13/13, no LLM). It cannot be talked into a wrong answer. Zero fabrications accepted; refusal passes on every run. Re-run it yourself: python grounding/test_gate.py prints 13/13.",
    tone: "verified",
    to: null,
  },
];

const toneText: Record<Tone, string> = {
  verified: "text-verified",
  inferred: "text-inferred",
  refused: "text-refused",
};
const toneBadge: Record<Tone, string> = {
  verified: "border-verified/40 bg-verified/14 text-verified",
  inferred: "border-inferred/40 bg-inferred/12 text-inferred",
  refused: "border-refused/40 bg-refused/12 text-refused",
};

export default function TourView() {
  const navigate = useNavigate();
  return (
    <div className="min-h-0 flex-1 overflow-auto p-6">
      <div className="mx-auto max-w-2xl">
        <Pane label="TOUR · THE ≤5-MIN SCRIPT" status="ok" bodyClass="p-6">
          <h1 className="font-display text-[22px] font-semibold leading-7 tracking-[-0.4px] text-foreground">
            The guided walkthrough
          </h1>
          <p className="mt-2 text-[14px] leading-[22px] text-text-dim">
            Seven beats, in order. Each button drives the app to the exact state for that beat — this page
            is the video script. Meet the agent, prove a decision, watch it refuse, then see the gap report and a live answer.
          </p>

          <ol className="mt-6 space-y-3">
            {BEATS.map((b, i) => {
              const Icon = b.icon;
              const clickable = b.to !== null;
              return (
                <li
                  key={b.title}
                  data-testid="tour-beat"
                  className="rounded-md border border-border bg-surface-2 p-4"
                >
                  <div className="flex gap-3">
                    <span
                      className={cn(
                        "mono flex size-6 shrink-0 items-center justify-center rounded-full border text-[12px]",
                        toneBadge[b.tone],
                      )}
                    >
                      {i + 1}
                    </span>
                    <div className="min-w-0 flex-1">
                      <div className="mono text-[11px] uppercase tracking-[0.4px] text-text-faint">
                        {b.kicker}
                      </div>
                      <div className="mt-1 flex items-center gap-2">
                        <Icon className={cn("size-4 shrink-0", toneText[b.tone])} aria-hidden />
                        <span className="text-[14px] font-medium text-foreground">{b.title}</span>
                      </div>
                      <p className="mt-1.5 text-label leading-[18px] text-muted-foreground">{b.detail}</p>

                      {b.note && (
                        <p className="mono mt-2 rounded-xs border border-inferred/30 bg-inferred/12 px-2 py-1 text-[11px] leading-4 text-inferred">
                          {b.note}
                        </p>
                      )}

                      {clickable && (
                        <button
                          data-testid="tour-beat-go"
                          onClick={() => navigate(b.to!)}
                          className="mt-3 inline-flex h-8 items-center gap-1.5 rounded-md border border-border-strong bg-surface-3 px-3 text-[13px] font-medium text-foreground hover:bg-overlay"
                        >
                          {b.cta}
                          <ChevronRight className="size-3.5" aria-hidden />
                        </button>
                      )}
                    </div>
                  </div>
                </li>
              );
            })}
          </ol>

          <p className="mono mt-6 border-t border-border pt-4 text-[11px] leading-4 text-text-faint">
            The deployed demo is cached + deterministic (denial-of-wallet); the live lane runs locally via
            run-local.bat. The video is the canonical demo.
          </p>
        </Pane>
      </div>
    </div>
  );
}
