import { ChevronDown, CornerDownLeft, Map as MapIcon, Sparkles, Telescope, X } from "lucide-react";
import { domAnimation, LazyMotion } from "motion/react";
import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { type Answer, api, type Explain, type GapRow, type GraphData, parseCitation, type Question } from "../api";
import { AgentPanel } from "../components/AgentPanel";
import { AnswerCard } from "../components/AnswerCard";
import { CodeView } from "../components/CodeView";
import { ErrorCard } from "../components/ErrorCard";
import { ExplainCard } from "../components/ExplainCard";
import { GapReport } from "../components/GapReport";
import { GraphMap } from "../components/GraphMap";
import { MapKeyboardNav } from "../components/MapKeyboardNav";
import { Pane } from "../components/Pane";
import { type CompactPane, PaneSwitcher } from "../components/PaneSwitcher";
import { PartialCard } from "../components/PartialCard";
import { ProvenanceBadge } from "../components/ProvenanceBadge";
import { RefusalCard } from "../components/RefusalCard";
import { type Step, TraceStrip } from "../components/TraceStrip";
import { cn } from "../lib/cn";
import { useLayout } from "../lib/useLayout";

const sleep = (ms: number) => new Promise((r) => setTimeout(r, ms));

// The real model ids (agent/config.py) — NEVER the SPEC's gemini-3.1 strings.
const MODEL_CLASSIFY = "gemini-2.5-flash-lite";
const MODEL_DRAFT = "gemini-2.5-pro";
// "cached" on a step must never read as a deterministic lookup OR a live call — spell it out on hover.
const CACHED_TITLE =
  "a previously-generated Gemini answer served without a new call (not a deterministic lookup, and not a live call)";

// The instrument cockpit — MAP | ASK | EVIDENCE. Responsive (Phase 7b): at >=1280px ("full") the
// three-pane render is unchanged; at 1024–1279 ("rail") the map collapses to an icon rail that
// overlay-expands and ASK+EVIDENCE split 50/50; below 1024 ("compact") a PaneSwitcher routes a
// single visible region so no pane is ever unreachable.
export default function AskView() {
  const [searchParams, setSearchParams] = useSearchParams();
  const [graph, setGraph] = useState<GraphData | null>(null);
  const [gaps, setGaps] = useState<GapRow[]>([]);
  const [questions, setQuestions] = useState<Question[]>([]);
  const [answer, setAnswer] = useState<Answer | null>(null);
  // The AI-explainable (route="explain") affordance: an explicit button reasons beyond the source —
  // never auto-fired (denial-of-wallet). Reset whenever a new ask starts.
  const [askExplain, setAskExplain] = useState<Explain | null>(null);
  const [askExplaining, setAskExplaining] = useState(false);
  const [askExplainError, setAskExplainError] = useState(false);
  const [steps, setSteps] = useState<Step[]>([]);
  const [source, setSource] = useState("");
  const [srcPath, setSrcPath] = useState<string | null>(null);
  const [highlight, setHighlight] = useState<{ start: number; end: number } | null>(null);
  const [tab, setTab] = useState<"code" | "gaps">("code");
  const [stampKey, setStampKey] = useState<string | null>(null);
  const [input, setInput] = useState("");
  const [showAgent, setShowAgent] = useState(false);
  const [asking, setAsking] = useState(false);
  const [askState, setAskState] = useState<"idle" | "running" | "answered" | "refused" | "partial" | "errored">("idle");
  const [selected, setSelected] = useState<string | null>(null);
  const [showMore, setShowMore] = useState(false);
  // A node click composes "why is <basename> built this way?" and anchors that ask to the clicked
  // module so retrieve() resolves it directly — otherwise the dropped ".py" basename resolves to NO
  // module and the refusal logs no bus-factor gap. Cleared the instant the user edits the input.
  const [anchorModule, setAnchorModule] = useState<string | null>(null);
  const lastQ = useRef<string | null>(null);
  const lastModule = useRef<string | undefined>(undefined);
  const askInput = useRef<HTMLInputElement>(null);

  const { mode } = useLayout();
  // Compact: which single region is shown. Ask is the default. Rail: is the map overlay open.
  const [compactPane, setCompactPane] = useState<CompactPane>("ask");
  const [railMapOpen, setRailMapOpen] = useState(false);

  useEffect(() => {
    api.graph().then(setGraph).catch(() => {});
    api.gaps().then(setGaps).catch(() => {});
    api.questions().then(setQuestions).catch(() => {});
  }, []);

  // Reset transient layout state when the breakpoint mode changes, so a stale rail overlay or compact
  // pane selection doesn't carry over after a resize.
  useEffect(() => {
    setRailMapOpen(false);
    setCompactPane("ask");
  }, [mode]);

  const chips = useMemo(() => {
    const g = questions.filter((q) => q.type === "grounded");
    const r = questions.filter((q) => q.type === "refuse");
    return [
      g.find((q) => q.symbol === "Local") ?? g[0],
      g.find((q) => q.symbol === "_compile_builder") ?? g[1],
      r.find((q) => /redis/i.test(q.question)) ?? r[0],
    ].filter(Boolean) as Question[];
  }, [questions]);

  const loadSource = useCallback(async (path: string, hl: { start: number; end: number } | null) => {
    setSource(await api.source(path));
    setSrcPath(path);
    setHighlight(hl);
    setTab("code");
  }, []);

  const ask = useCallback(async (q: string, module?: string) => {
    setAnchorModule(module ?? null);  // a chip / ?q= / programmatic ask (no module) must clear a stale node anchor
    setInput(q);
    lastQ.current = q;
    lastModule.current = module;
    setAsking(true);
    setAskState("running");
    setAnswer(null);
    setAskExplain(null);
    setAskExplaining(false);
    setAskExplainError(false);
    setStampKey(null);
    // The 6-step AGENT trace (each step = a real capability; see AgentPanel). The model id meta uses
    // the REAL config.py ids; the cadence (300/340/220ms) is unchanged from the prior 4-step trace.
    setSteps([
      { label: "Classify the question", kind: "llm", meta: `${MODEL_CLASSIFY} · …`, state: "running" },
    ]);
    const pending = api.ask(q, module);
    await sleep(300);
    setSteps([
      { label: "Classify the question", kind: "llm", artifact: "why-decision", meta: `${MODEL_CLASSIFY} · …`, state: "ok" },
      { label: "Retrieve source + call graph", kind: "tool", meta: "MCP · list_symbols · git_blame_why", state: "running" },
    ]);
    await sleep(340);

    // A transport/infra failure is NOT a refusal: surface an ErrorCard and record NOTHING.
    let a: Answer;
    try {
      a = await pending;
    } catch {
      setSteps([
        { label: "Classify the question", kind: "llm", artifact: "why-decision", meta: `${MODEL_CLASSIFY} · …`, state: "ok" },
        { label: "Retrieve source + call graph", kind: "tool", artifact: "request failed", meta: "MCP · list_symbols · git_blame_why", state: "fail" },
      ]);
      setAnswer(null);
      setAskState("errored");
      setAsking(false);
      return;
    }

    const moduleArtifact = a.citation ?? (a.module ? a.module.split("/").pop()! : "—");
    const grounded = a.route === "answer";
    const partial = a.route === "partial";
    const gap = a.route === "gap";
    // "explain" = the gate couldn't prove it but it's reconstructable; "error" = a transient live/auth
    // failure. NEITHER is a bus-factor gap — never logged, never switches to the gaps tab.
    const explainRoute = a.route === "explain";
    const errorRoute = a.route === "error";
    const lane = a.live ? " · live" : " · cached";
    const laneTitle = a.live ? undefined : CACHED_TITLE;
    // The gate's checked-token count, when the receipts are present (ACCEPT or REJECT both carry them).
    const checkedCount = a.checked?.length ?? 0;
    const gateMeta = `deterministic AST gate · no LLM${checkedCount ? ` · ${checkedCount} tokens` : ""}`;
    setSteps([
      { label: "Classify the question", kind: "llm", artifact: a.category || "why-decision", meta: `${MODEL_CLASSIFY}${lane}`, metaTitle: laneTitle, state: "ok" },
      { label: "Retrieve source + call graph", kind: "tool", artifact: moduleArtifact, meta: "MCP · list_symbols · git_blame_why", state: "ok" },
      { label: "Draft the answer", kind: "llm", meta: `${MODEL_DRAFT}${lane}`, metaTitle: laneTitle, state: "ok" },
      {
        label: "Verify against the source",
        kind: "gate",
        artifact: grounded
          ? "grounded ✓"
          : partial
            ? "code cited · why undocumented"
            : explainRoute
              ? "no proof · reconstructable"
              : errorRoute
                ? "live error"
                : "no rationale found",
        meta: gateMeta,
        // The gate ACCEPTs on answer/partial (ok). Only a genuine REFUSAL (gap) is a red failure. An
        // "explain" route (descriptive, reconstructable) or a transient "error" is NEUTRAL (amber note),
        // never red — the gate finding "no documented proof" there is not an error.
        state: grounded || partial ? "ok" : gap ? "fail" : "note",
      },
      {
        // The thread-join: the gate verdict routes to one of the real branches. This succeeds for every
        // branch except a transport/live error (which is not a verdict at all).
        label: "Route the verdict",
        kind: "route",
        artifact: grounded ? "answer" : partial ? "partial" : explainRoute ? "explain" : errorRoute ? "error" : "gap",
        meta: a.thread_ref ? `deciding PR #${a.thread_ref}` : "answer | partial | gap",
        state: errorRoute ? "fail" : "ok",
      },
      {
        // Compounding memory: a grounded answer adds nothing; a partial logs an "undocumented" knowledge-
        // risk row; a refusal logs a true bus-factor gap. explain/error are NEVER logged. (D3) Never a failure.
        label: grounded
          ? "Persist to memory"
          : partial
            ? "Log the knowledge-risk"
            : gap
              ? "Remember the gap"
              : "No gap logged",
        kind: "memory",
        artifact: grounded
          ? "no new gap"
          : partial
            ? "undocumented row logged"
            : gap
              ? "logged"
              : "not a gap — nothing logged",
        meta: "compounding gap memory (D3)",
        state: "ok",
      },
    ]);
    await sleep(220);
    setAnswer(a);
    setSelected(a.module ?? null);
    // A source-load failure must never block the answer state (the answer is still valid — just no
    // highlight), so each loadSource is guarded; askState + asking always resolve.
    if (grounded && a.citation) {
      const c = parseCitation(a.citation);
      if (c) await loadSource(c.path, { start: c.start, end: c.end }).catch(() => {});
      setAskState("answered");
    } else if (partial) {
      // The code is real: load it into the EVIDENCE Source tab, and refresh the ledger so the new
      // undocumented knowledge-risk row appears.
      if (a.citation) {
        const c = parseCitation(a.citation);
        if (c) await loadSource(c.path, { start: c.start, end: c.end }).catch(() => {});
      }
      setGaps(await api.gaps().catch(() => gaps));
      setAskState("partial");
    } else if (gap) {
      setGaps(await api.gaps().catch(() => gaps));
      setStampKey(q);
      setTab("gaps");
      setAskState("refused");
    } else {
      // explain | error: never a bus-factor gap — don't log it and don't switch to the gaps tab; the
      // answer card renders an AI-explanation affordance (explain) or an ErrorCard (error) in ASK.
      setAskState(errorRoute ? "errored" : "answered");
    }
    setAsking(false);
  }, [gaps, loadSource]);

  // Interactive entry points (form, chips) also push the question to the URL (?q=…). An optional
  // `module` anchors a click-composed ask to its node (chips pass none -> unchanged cached behavior).
  const askAndPush = useCallback(
    (q: string, module?: string) => {
      setSearchParams({ q }, { replace: false });
      ask(q, module);
    },
    [ask, setSearchParams],
  );

  // Auto-run the ?q= deep-link ONCE on mount (ref guard survives StrictMode's double-mount).
  const autoRan = useRef(false);
  useEffect(() => {
    if (autoRan.current) return;
    const q = searchParams.get("q");
    if (q && q.trim()) {
      autoRan.current = true;
      ask(q.trim());
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const onNode = useCallback(
    (path: string) => {
      setSelected(path);
      loadSource(path, null);
      const file = path.split("/").pop()?.replace(".py", "");
      if (file) setInput(`why is ${file} built this way?`);
      // Anchor the composed ask to the clicked module so retrieve() resolves it directly (the dropped
      // ".py" basename otherwise resolves to NO module and the refusal would log no gap).
      setAnchorModule(path);
      setRailMapOpen(false); // dismiss the rail overlay once a node is picked
    },
    [loadSource],
  );

  // Stable (useCallback) so it doesn't re-trigger GraphMap's init effect every render — an inline arrow
  // here would rebuild the whole Cytoscape instance on each keystroke. setSelected is stable.
  const onMapBackground = useCallback(() => setSelected(null), []);

  // The in-cockpit citation jump: load the cited source AND, in compact mode, surface the EVIDENCE
  // (Proof) pane so the highlighted line is actually visible.
  const jumpTo = useCallback(
    (cite: string | null) => {
      const c = cite && parseCitation(cite);
      if (c) loadSource(c.path, { start: c.start, end: c.end });
      setCompactPane("proof");
    },
    [loadSource],
  );

  // The route="explain" affordance: reason beyond the source for an AI-explainable question. The button
  // is the ONLY trigger (denial-of-wallet); errors surface (no silent swallow) with a Retry.
  const runAskExplain = useCallback(() => {
    const mod = answer?.module;
    const q = answer?.question;
    if (!mod || !q || askExplaining) return;
    setAskExplaining(true);
    setAskExplainError(false);
    api
      .explain(mod, { question: q })
      .then(setAskExplain)
      .catch(() => setAskExplainError(true))
      .finally(() => setAskExplaining(false));
  }, [answer, askExplaining]);

  // Modules only. The graph also carries 7 package-community PARENT nodes (id "pkg:*"); counting them
  // would render "59 MODULES" and contradict the canonical 52 (the TopBar pill, Atlas, and the writeup).
  const moduleCount = graph ? graph.nodes.filter((n) => !String((n.data as { id?: string }).id ?? "").startsWith("pkg:")).length : 0;

  // sr-only live announcement: the selected module + (if loaded) the cited line range.
  const mapAnnounce = useMemo(() => {
    if (!selected) return "";
    const file = selected.split("/").pop() ?? selected;
    const cite = answer?.module === selected ? answer?.citation : null;
    return cite ? `Selected ${file}. Citation ${cite}.` : `Selected module ${file}.`;
  }, [selected, answer]);

  // ---- Shared pane bodies (rendered into different shells per layout mode) ------------------

  const mapBody = (
    <>
      <GraphMap
        data={graph}
        selected={selected}
        onSelect={onNode}
        onBackground={onMapBackground}
        announce={mapAnnounce}
      />
      <MapKeyboardNav data={graph} onSelect={onNode} />
      <div className="mono pointer-events-none absolute bottom-2 left-2 rounded-sm bg-bezel/80 px-2 py-1 text-[10px] text-muted-foreground">
        — extracted ╌ inferred · red ring = single-owner
      </div>
    </>
  );

  const askBody = (
    <>
      <div className="min-h-0 flex-1 overflow-auto p-4" aria-live="polite">
        {!answer && !asking && askState !== "errored" && (
          <div className="mt-2">
            <h2 className="font-display text-[20px] font-semibold leading-[26px] tracking-[-0.3px] text-foreground">
              Ask why this code is the way it is.
            </h2>
            <p className="mt-2 text-[14px] leading-[22px] text-text-dim">
              I answer with the exact source line and the PR that decided it, and I refuse when the
              reason was never written down.
            </p>
          </div>
        )}

        {(asking || steps.length > 0) && <TraceStrip steps={steps} />}

        {/* "How this works" disclosure: makes the agent legible (the 6 techniques) without leaving ASK. */}
        <div className="mt-3">
          <button
            data-testid="agent-disclosure"
            aria-expanded={showAgent}
            aria-controls="agent-panel-region"
            onClick={() => setShowAgent((s) => !s)}
            className="inline-flex items-center gap-1 text-label text-info hover:underline"
          >
            <ChevronDown className={cn("size-3.5 transition-transform", showAgent && "rotate-180")} aria-hidden />
            How this works · the agent
          </button>
          {showAgent && (
            <div id="agent-panel-region">
              <AgentPanel live={answer?.live} />
            </div>
          )}
        </div>

        {answer?.route === "answer" && (
          <AnswerCard a={answer} onJump={() => jumpTo(answer.citation)} />
        )}
        {answer?.route === "partial" && (
          <PartialCard a={answer} onJump={() => jumpTo(answer.citation)} />
        )}
        {answer?.route === "gap" && <RefusalCard a={answer} />}
        {answer?.route === "explain" && (
          <div
            data-route="explain"
            className="mt-4 rounded-md border border-l-2 border-border border-l-inferred bg-surface-2 p-4"
          >
            <ProvenanceBadge kind="inferred" detail="reconstructable" />
            {answer.module ? (
              <>
                <p className="mt-3 text-[14px] leading-[22px] text-foreground">
                  The source doesn’t record a documented decision here, but this is reconstructable — ask the AI
                  to reason about it.
                </p>
                {!askExplain && !askExplainError && (
                  <button
                    onClick={runAskExplain}
                    disabled={askExplaining}
                    className="mt-3 inline-flex items-center gap-1.5 rounded-md border border-inferred/50 bg-inferred/12 px-3 py-2 text-[14px] font-medium text-inferred hover:bg-inferred/20 disabled:opacity-60"
                  >
                    <Sparkles className="size-4" aria-hidden />
                    {askExplaining ? "Reasoning…" : "Explain beyond the source"}
                  </button>
                )}
                {askExplainError && (
                  <div
                    data-testid="explain-error"
                    className="mt-3 rounded-md border border-l-2 border-border border-l-inferred bg-surface-3 p-3"
                  >
                    <p className="text-code text-text-dim">Live AI couldn’t be reached — reauthenticate or retry.</p>
                    <button
                      onClick={runAskExplain}
                      className="mt-2 inline-flex items-center gap-1.5 rounded-md border border-border-strong bg-surface-3 px-3 py-1.5 text-[13px] font-medium text-foreground hover:bg-overlay"
                    >
                      Retry
                    </button>
                  </div>
                )}
                {askExplain && <ExplainCard e={askExplain} />}
              </>
            ) : (
              // A big-picture/whole-codebase question resolves to NO single module. Cartographer proves
              // per-decision "why"s; for the system-wide view, send the user to the Atlas (honest scope).
              <>
                <p className="mt-3 text-[14px] leading-[22px] text-foreground">
                  That’s a big-picture question about the whole codebase. Cartographer proves{" "}
                  <span className="font-medium text-foreground">per-decision</span> “why” answers at a specific
                  line — for the system-wide view (what it is, how it holds together, and where the key-person
                  risk lives), open the Atlas.
                </p>
                <Link
                  to="/atlas"
                  data-testid="explain-to-atlas"
                  className="mt-3 inline-flex items-center gap-1.5 rounded-md border border-inferred/50 bg-inferred/12 px-3 py-2 text-[14px] font-medium text-inferred hover:bg-inferred/20"
                >
                  <Telescope className="size-4" aria-hidden /> See the Atlas →
                </Link>
              </>
            )}
          </div>
        )}
        {answer?.route === "error" && (
          <ErrorCard
            reason={answer.reason}
            onRetry={() => lastQ.current && ask(lastQ.current, lastModule.current)}
          />
        )}
        {askState === "errored" && !answer && (
          <ErrorCard onRetry={() => lastQ.current && ask(lastQ.current, lastModule.current)} />
        )}
      </div>

      {/* Composer pinned at the bottom */}
      <div className="shrink-0 border-t border-border p-4">
        <div className="space-y-1.5">
          {chips.map((c) => (
            <button
              key={c.question}
              data-testid={c.type === "refuse" ? "chip-refuse" : "chip-grounded"}
              onClick={() => askAndPush(c.question)}
              className="flex w-full items-center gap-2 rounded-md border border-border bg-surface-2 px-3 py-2 text-left text-[14px] text-foreground transition-transform hover:bg-surface-3 active:scale-[0.97]"
            >
              <span className={cn("size-1.5 shrink-0 rounded-full", c.type === "refuse" ? "bg-inferred" : "bg-verified")} />
              <span className="truncate">{c.question}</span>
            </button>
          ))}
        </div>
        <div className="mt-2 flex items-center justify-between">
          <p className="text-label text-muted-foreground">Two of these I can prove. One I can’t, and that’s the point.</p>
          {questions.length > chips.length && (
            <button onClick={() => setShowMore((s) => !s)} className="text-label text-info hover:underline">
              {showMore ? "fewer" : `+${questions.length - chips.length} more`}
            </button>
          )}
        </div>
        {showMore && (
          <div className="mt-2 max-h-40 space-y-1 overflow-auto">
            {questions.filter((q) => !chips.includes(q)).map((q) => (
              <button
                key={q.question}
                onClick={() => askAndPush(q.question)}
                className="flex w-full items-center gap-2 rounded-sm px-2 py-1 text-left text-[13px] text-text-dim hover:bg-surface-3"
              >
                <span className={cn("size-1 shrink-0 rounded-full", q.type === "refuse" ? "bg-inferred" : "bg-verified")} />
                <span className="truncate">{q.question}</span>
              </button>
            ))}
          </div>
        )}
        <form
          className="mt-3 flex items-center gap-2"
          onSubmit={(e) => {
            e.preventDefault();
            // Carry the click anchor only while the input is still the unedited composed question.
            if (input.trim() && !asking) askAndPush(input.trim(), anchorModule ?? undefined);
          }}
        >
          <div className="relative flex-1">
            <input
              ref={askInput}
              data-testid="ask"
              value={input}
              onChange={(e) => {
                setInput(e.target.value);
                setAnchorModule(null); // a hand-edited question is no longer anchored to a clicked node
              }}
              placeholder="why does this use X, not Y?"
              className="w-full rounded-md border border-border-strong bg-surface-3 px-3 py-2.5 pr-9 text-code text-foreground placeholder:text-muted-foreground focus:border-verified focus:outline-none focus:ring-2 focus:ring-verified/40"
            />
            <CornerDownLeft className="pointer-events-none absolute right-3 top-1/2 size-4 -translate-y-1/2 text-text-dim" aria-hidden />
          </div>
          <button
            data-testid="send"
            type="submit"
            disabled={asking}
            className="h-[42px] rounded-md bg-verified px-4 text-[14px] font-semibold text-verified-foreground transition-transform hover:brightness-110 active:scale-[0.97] disabled:opacity-60"
          >
            {asking ? "Asking…" : "Ask"}
          </button>
        </form>
      </div>
    </>
  );

  const evidenceRight = (
    <div className="flex items-center gap-1 text-label">
      <button
        data-testid="tab-code"
        onClick={() => setTab("code")}
        className={cn("rounded-sm px-2 py-0.5", tab === "code" ? "text-verified" : "text-text-dim hover:text-foreground")}
      >
        Source
      </button>
      <button
        data-testid="tab-gaps"
        onClick={() => setTab("gaps")}
        className={cn("inline-flex items-center gap-1 rounded-sm px-2 py-0.5", tab === "gaps" ? "text-refused" : "text-text-dim hover:text-foreground")}
      >
        Gap report
        {gaps.length > 0 && (
          <span className="rounded-full bg-refused/15 px-1.5 text-[10px] text-refused">{gaps.length}</span>
        )}
      </button>
    </div>
  );

  // The PR link belongs only to the answer's OWN verified module — show it only when the loaded
  // source IS that module and a deciding thread was found.
  const evidenceThread =
    answer?.module === srcPath && answer?.thread_ref && answer?.thread_url
      ? { ref: answer.thread_ref, url: answer.thread_url }
      : null;

  const evidenceBody =
    tab === "code" ? (
      source ? (
        <CodeView source={source} highlight={highlight} path={srcPath} thread={evidenceThread} />
      ) : (
        <div className="p-4 text-code text-muted-foreground">
          <p>No source loaded yet.</p>
          <p className="mt-1 text-text-dim">Pick a citation or a map node and the proven source lands here.</p>
        </div>
      )
    ) : (
      <GapReport
        gaps={gaps}
        stampKey={stampKey}
        onCaptured={() => api.gaps().then(setGaps).catch(() => {})}
      />
    );

  // The skip-link is always the first focusable element; focus order = reading order.
  const skipLink = (
    <a
      href="#"
      data-testid="skip-to-ask"
      onClick={(e) => {
        e.preventDefault();
        askInput.current?.focus();
      }}
      className="sr-only focus:not-sr-only focus:absolute focus:left-2 focus:top-2 focus:z-50 focus:rounded-md focus:bg-surface-3 focus:px-3 focus:py-2 focus:text-[14px] focus:text-foreground"
    >
      Skip to ask
    </a>
  );

  // ---- FULL (>=1280px): the existing three-pane render, UNCHANGED -------------------------
  if (mode === "full") {
    return (
      <LazyMotion features={domAnimation} strict>
        {skipLink}
        {/* JS already gates this branch to >=1280px, so the panes are unconditionally visible here
            (no hidden/md:block — that was redundant with the mode gate and caused a hydration flash). */}
        <div className="flex min-h-0 flex-1">
          {/* MAP */}
          <aside aria-label="Map" className="min-w-0 basis-[34%]">
            <Pane label={`MAP · ${moduleCount} MODULES · PROVENANCE ✓`} status="ok" bodyClass="p-0">
              {mapBody}
            </Pane>
          </aside>
          <div className="w-px shrink-0 bg-border" />

          {/* ASK */}
          <main className="flex min-w-0 flex-1 basis-[33%]">
            <Pane label="ASK" status="ok" className="w-full" bodyClass="flex flex-col">
              {askBody}
            </Pane>
          </main>
          <div className="w-px shrink-0 bg-border" />

          {/* EVIDENCE */}
          <div className="flex min-w-0 basis-[33%]">
            <Pane label="EVIDENCE" className="w-full" bodyClass="p-0" right={evidenceRight}>
              {evidenceBody}
            </Pane>
          </div>
        </div>
      </LazyMotion>
    );
  }

  // ---- RAIL (1024–1279px): map collapses to a ~56px icon rail; ASK + EVIDENCE split 50/50 -
  if (mode === "rail") {
    return (
      <LazyMotion features={domAnimation} strict>
        {skipLink}
        <div className="relative flex min-h-0 flex-1">
          {/* MAP collapsed to a vertical icon rail (button overlay-expands the full map) */}
          <aside aria-label="Map" className="flex w-14 shrink-0 flex-col items-stretch border-r border-border bg-bezel">
            <button
              data-testid="rail-map-toggle"
              aria-expanded={railMapOpen}
              aria-label="Open the codebase map"
              onClick={() => setRailMapOpen(true)}
              className="flex flex-col items-center gap-1 px-1 py-3 text-text-dim hover:text-foreground"
            >
              <MapIcon className="size-5" aria-hidden />
              <span className="text-gauge">Map</span>
            </button>
          </aside>

          {/* ASK */}
          <main className="flex min-w-0 flex-1 basis-1/2">
            <Pane label="ASK" status="ok" className="w-full" bodyClass="flex flex-col">
              {askBody}
            </Pane>
          </main>
          <div className="w-px shrink-0 bg-border" />

          {/* EVIDENCE */}
          <div className="flex min-w-0 flex-1 basis-1/2">
            <Pane label="EVIDENCE" className="w-full" bodyClass="p-0" right={evidenceRight}>
              {evidenceBody}
            </Pane>
          </div>

          {/* The overlay-expanded map (covers ASK+EVIDENCE; a node tap or the close button dismisses it) */}
          {railMapOpen && (
            <div className="absolute inset-0 z-40 flex bg-background/95">
              <Pane
                label={`MAP · ${moduleCount} MODULES · PROVENANCE ✓`}
                status="ok"
                className="w-full"
                bodyClass="p-0"
                right={
                  <button
                    data-testid="rail-map-close"
                    aria-label="Close the map"
                    onClick={() => setRailMapOpen(false)}
                    className="flex items-center gap-1 rounded-sm px-2 py-0.5 text-label text-text-dim hover:text-foreground"
                  >
                    <X className="size-4" aria-hidden /> Close
                  </button>
                }
              >
                {mapBody}
              </Pane>
            </div>
          )}
        </div>
      </LazyMotion>
    );
  }

  // ---- COMPACT (<1024px): a single column, one region at a time, routed by PaneSwitcher -----
  return (
    <LazyMotion features={domAnimation} strict>
      {skipLink}
      <div className="flex min-h-0 flex-1 flex-col">
        <PaneSwitcher active={compactPane} onChange={setCompactPane} gapCount={gaps.length} />

        {/* MAP region */}
        <aside
          aria-label="Map"
          id="pane-region-map"
          role="tabpanel"
          aria-labelledby="pane-tab-map"
          hidden={compactPane !== "map"}
          className={cn("min-h-0 flex-1", compactPane === "map" ? "flex" : "hidden")}
        >
          <Pane label={`MAP · ${moduleCount} MODULES · PROVENANCE ✓`} status="ok" className="w-full" bodyClass="p-0">
            {mapBody}
          </Pane>
        </aside>

        {/* ASK region */}
        <main
          id="pane-region-ask"
          role="tabpanel"
          aria-labelledby="pane-tab-ask"
          hidden={compactPane !== "ask"}
          className={cn("min-h-0 flex-1", compactPane === "ask" ? "flex" : "hidden")}
        >
          <Pane label="ASK" status="ok" className="w-full" bodyClass="flex flex-col">
            {askBody}
          </Pane>
        </main>

        {/* EVIDENCE / Proof region */}
        <div
          id="pane-region-proof"
          role="tabpanel"
          aria-labelledby="pane-tab-proof"
          hidden={compactPane !== "proof"}
          className={cn("min-h-0 flex-1", compactPane === "proof" ? "flex" : "hidden")}
        >
          <Pane label="EVIDENCE" className="w-full" bodyClass="p-0" right={evidenceRight}>
            {evidenceBody}
          </Pane>
        </div>
      </div>
    </LazyMotion>
  );
}
