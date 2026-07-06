import { cn } from "../lib/cn";

// The SIX real techniques, each tied to a real file + the course day it came from. Presentational only
// (no fetch, no app logic) — this region just makes the agent legible. The chip color reuses the same
// tokens as the trace role chips (TraceStrip): llm/tool = info, gate = verified, memory = inferred,
// route = dim. NO new colors, NO overclaim — every sentence is true to the code.
type Kind = "llm" | "tool" | "gate" | "route" | "memory";
const CHIP: Record<Kind, string> = {
  llm: "text-info",
  tool: "text-info",
  gate: "text-verified",
  route: "text-text-dim",
  memory: "text-inferred",
};

type Technique = { kind: Kind; name: string; file: string; day: string; what: string };

const TECHNIQUES: Technique[] = [
  {
    kind: "llm",
    name: "Two LlmAgents reason",
    file: "agent/graph.py · agent/pipeline.py",
    day: "D1",
    what: "A classify agent (gemini-2.5-flash-lite) sorts the question, then a draft agent (gemini-2.5-pro) writes the answer.",
  },
  {
    kind: "route",
    name: "An ADK Workflow graph",
    file: "agent/graph.py",
    day: "D1",
    what: "classify → route → retrieve → draft → verify → answer | partial | gap — the agent's control flow, not a single prompt.",
  },
  {
    kind: "tool",
    name: "A custom MCP toolset",
    file: "mcp_server/",
    day: "D2",
    what: "list_symbols · git_blame_why · get_source_span · verify_claim — the tools the agent calls to fetch real code and history.",
  },
  {
    kind: "gate",
    name: "The grounding gate (the guardrail)",
    file: "grounding/gate.py",
    day: "D4",
    what: "A deterministic AST token check (13/13, no LLM) that refuses to ship a claim it can't prove from the cited source.",
  },
  {
    kind: "tool",
    name: "Spotlighting untrusted input",
    file: "agent/pipeline.py · _fence",
    day: "D4",
    what: "The question is fenced before it reaches a model, so ingested text is data — never instructions.",
  },
  {
    kind: "memory",
    name: "Compounding memory",
    file: "agent/memory.py",
    day: "D3",
    what: "Every refusal is persisted as a bus-factor gap, so a later session sees the knowledge-risk already flagged.",
  },
];

const DAY_TONE: Record<string, string> = {
  D1: "border-info/40 text-info",
  D2: "border-info/40 text-info",
  D3: "border-inferred/40 text-inferred",
  D4: "border-verified/40 text-verified",
};

export function AgentPanel({ live }: { live?: boolean }) {
  return (
    <section
      role="region"
      aria-label="Agent architecture"
      data-testid="agent-panel"
      className="mt-3 rounded-md border border-border bg-surface-2 p-3"
    >
      <h3 className="font-display text-[13px] font-semibold text-foreground">
        How this works · the agent
      </h3>
      <p className="mt-1 text-label leading-[18px] text-text-dim">
        Cartographer is an ADK + Gemini agent. Six course techniques are load-bearing — and the gate is
        its guardrail, not the whole thing.
      </p>

      <ul className="mt-3 space-y-2">
        {TECHNIQUES.map((t) => (
          <li key={t.name} className="flex gap-2">
            <span
              className={cn("mono mt-0.5 shrink-0 text-[10px] uppercase tracking-[0.4px]", CHIP[t.kind])}
            >
              {t.kind}
            </span>
            <div className="min-w-0 flex-1">
              <div className="flex flex-wrap items-baseline gap-x-2 gap-y-0.5">
                <span className="text-[13px] font-medium text-foreground">{t.name}</span>
                <span
                  className={cn(
                    "mono shrink-0 rounded-xs border px-1 text-[10px]",
                    DAY_TONE[t.day] ?? "border-border text-text-dim",
                  )}
                >
                  {t.day}
                </span>
                <span className="mono truncate text-[11px] text-text-dim">{t.file}</span>
              </div>
              <p className="mt-0.5 text-label leading-[17px] text-muted-foreground">{t.what}</p>
            </div>
          </li>
        ))}
      </ul>

      <div className="mt-3 border-t border-border pt-2">
        <p className="text-label text-text-dim">
          Answers are{" "}
          <span className={cn("mono", live ? "text-info" : "text-text-dim")}>
            {live ? "live" : "cached"}
          </span>{" "}
          {live
            ? "— answered by a real-time Gemini call through your own gcloud ADC."
            : "— previously-generated Gemini answers served without a new call (the deployed denial-of-wallet path)."}
        </p>
        <p className="mt-1.5 text-label font-medium text-foreground">
          The model proposes, the deterministic gate disposes.
        </p>
      </div>
    </section>
  );
}
