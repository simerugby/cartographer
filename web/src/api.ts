// Same-origin client for the Cartographer API (served by FastAPI; dev proxies /api to uvicorn).
export type GapRow = {
  question: string;
  why_unrecoverable: string;
  module: string | null;
  sole_keeper: string;
  concentration: number;
  last_touched: string;
  risk: number;
  kind?: "refused" | "undocumented";
  // The knowledge-capture loop: a human recovered the rationale and wrote it down -> the gap is closed.
  captured_answer?: string | null;
  captured_by?: string | null;        // verified pseudonymized identity hash (not forgeable)
  captured_name?: string | null;      // optional self-reported display name (shown as "(self-reported)")
  captured_at?: string | null;
  recovered?: boolean;
  capture_questions?: string[];
};

export type Answer = {
  // "explain" = AI-explainable (the gate couldn't prove it, but it's reconstructable — NOT a gap);
  // "error" = a transient live/auth failure (reason carries a reauth hint) — also never a gap.
  route: "answer" | "partial" | "gap" | "explain" | "error";
  question: string;
  text: string;
  citation: string | null;
  thread_ref: number | null;
  thread_url: string | null;
  verdict: string;
  reason: string;
  module: string | null;
  category: string;
  evidence?: string[];
  owner?: string | null;
  rationale?: "documented" | "undocumented" | "none";
  checked?: [string, boolean, string][]; // gate receipts: [token, matched, why]
  attempted_symbol?: string | null;
  attempted_citation?: string | null;
  live?: boolean; // a real-time Gemini call answered this (vs a cached/pre-baked answer)
  gap?: GapRow;
  // The two-layer verifier's ADVISORY layer (D4 LLM-as-judge): a second opinion on a gate-accepted
  // answer. Advisory only — the deterministic gate (route/citation) remains authoritative.
  judge?: { agrees: boolean; note: string };
};

export type GraphData = { nodes: { data: Record<string, unknown> }[]; edges: { data: Record<string, unknown> }[] };

export type Question = {
  question: string;
  type: "grounded" | "refuse";
  path: string;
  symbol: string;
  evidence: string[];
  thread_ref: number;
  expected_route: "answer" | "gap";
  citation: string | null;
};

export type Overview = {
  repo: string;
  pinned_sha: string;
  modules_total: number;
  modules_proven: number;
  decisions_recovered: number;
  grounded_questions: number;
  gaps: number;
  high_risk_modules: number;
  fabrications: number;
};

// The Atlas big-picture facts. EVERY field is computed deterministically from the same fixtures the
// map trusts (index/skeleton/blame/MODULE_DECISIONS) — no LLM — so it all renders GROUNDED/teal.
// The Atlas is facts-only by design: there is no AI summary here (the AI reasoning lives in the
// per-module /api/explain, where it's generated against a real node).
export type AtlasFacts = {
  repo: string;
  pinned_sha: string;
  modules_total: number;
  modules_proven: number;
  decisions_recovered: number;
  gaps: number;
  high_risk_modules: number;
  packages: number;
  import_edges: number;
  per_package: { package: string; modules: number; kind_dominant: string | null; proven: number; high_risk: number }[];
  dependencies: { from_pkg: string; to_pkg: string; count: number }[];
  top_dependency_target: string | null;
  proven_decisions: { path: string; pr: number; title: string }[];
};

export type Atlas = { facts: AtlasFacts };

// The AI EXPLAINER envelope — synthesis BEYOND the source. The honesty firewall in type form:
// `basis` is the GROUNDED/teal half (import-graph neighbors, indexed symbols, the deciding-PR ref);
// `synthesis` is the AMBER half — LLM PROSE ONLY, with NO citation field (no file:line / PR# / path).
// `available:false` is the degraded cached-deploy path: the teal basis still renders, synthesis null.
export type ExplainBasis = {
  imports: string[];
  imported_by: string[];
  symbols: string[];
  thread_ref: number | null;
  indexed: boolean;
};
// The hypothesis lead (`likely_answer`/`reasoning`) is the rebaked shape; the legacy what_it_does/
// why_it_matters fields stay optional so the renderer tolerates any not-yet-rebaked cache.
export type ExplainModuleSynthesis = {
  likely_answer: string;
  reasoning: string;
  open_questions: string[];
  confidence?: "low" | "medium";
  what_it_does?: string;
  why_it_matters?: string;
};
export type ExplainGapSynthesis = {
  hypothesis: string;
  risk_plain: string;
  capture_questions: string[];
  way_forward: string[];
};
export type Explain = {
  kind: "inferred";
  advisory: boolean;
  path: string;
  basis: ExplainBasis;
  synthesis: ExplainModuleSynthesis | ExplainGapSynthesis | null;
  available: boolean;
  source: string;
  live?: boolean;
};

export type ModuleDetail = {
  path: string;
  package: string | null;
  kind: string | null;
  loc: number | null;
  symbols: string[];
  indexed: boolean;
  blame: { sole_keeper: string; concentration: number; risk: number; last_touched: string } | null;
  thread: { ref: number; url: string; title: string } | null;
  questions: Question[];
};

const j = (r: Response) => r.json();
export const api = {
  // `module` anchors a click-to-ask to the clicked node so a refusal/partial about a real module
  // always carries that module (and logs a bus-factor gap). Typed asks omit it -> identical to before.
  ask: (q: string, module?: string): Promise<Answer> =>
    fetch(`/api/ask?q=${encodeURIComponent(q)}${module ? `&module=${encodeURIComponent(module)}` : ""}`).then(j),
  gaps: (): Promise<GapRow[]> => fetch(`/api/gaps`).then(j).then((d) => d.gaps),
  graph: (): Promise<GraphData> => fetch(`/api/graph`).then(j),
  source: (path: string): Promise<string> =>
    fetch(`/api/source?path=${encodeURIComponent(path)}`).then(j).then((d) => d.source),
  questions: (): Promise<Question[]> => fetch(`/api/questions`).then(j).then((d) => d.questions),
  overview: (): Promise<Overview> => fetch(`/api/overview`).then(j),
  atlas: (): Promise<Atlas> => fetch(`/api/atlas`).then(j),
  module: (path: string): Promise<ModuleDetail> => fetch(`/api/module/${path}`).then(j),
  // The AI EXPLAINER — NEVER auto-fired (denial-of-wallet): only an explicit button calls this.
  // `for:"gap"` + a question requests the advisory way-forward for a logged bus-factor gap.
  explain: (path: string, opts?: { for?: "gap"; question?: string }): Promise<Explain> => {
    const qs = new URLSearchParams({ path });
    if (opts?.for) qs.set("for", opts.for);
    if (opts?.question) qs.set("question", opts.question);
    return fetch(`/api/explain?${qs.toString()}`).then(j);
  },
  // The knowledge-capture loop: record a human-recovered rationale against a known gap (closes it).
  capture: (question: string, answer: string, by?: string): Promise<{ gap: GapRow }> =>
    fetch("/api/capture", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ question, answer, by }),
    }).then(j),
};

// "src/.../file.py:35-103" -> { path, start, end }
export function parseCitation(cite: string): { path: string; start: number; end: number } | null {
  const m = cite.match(/^(.*):(\d+)-(\d+)$/);
  return m ? { path: m[1], start: Number(m[2]), end: Number(m[3]) } : null;
}
