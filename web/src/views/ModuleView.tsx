import { RotateCcw, ShieldOff, Sparkles } from "lucide-react";
import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { api, type Explain, type ModuleDetail } from "../api";
import { CodeView } from "../components/CodeView";
import { ExplainCard } from "../components/ExplainCard";
import { Pane } from "../components/Pane";
import { cn } from "../lib/cn";

function Risk({ n }: { n: number }) {
  return (
    <span className="inline-flex gap-0.5" aria-label={`bus-factor risk ${n} of 3`}>
      {[1, 2, 3].map((i) => (
        <span key={i} className={cn("h-3 w-1 rounded-[1px]", i <= n ? "bg-refused" : "bg-text-faint")} />
      ))}
    </span>
  );
}

function Meta({ label, value }: { label: string; value: string }) {
  return (
    <div>
      <div className="text-gauge text-muted-foreground">{label}</div>
      <div className="mono mt-0.5 text-[13px] text-foreground">{value}</div>
    </div>
  );
}

export default function ModuleView() {
  // The splat: everything after /module/ — e.g. src/werkzeug/routing/rules.py
  const path = useParams()["*"] ?? "";
  const [detail, setDetail] = useState<ModuleDetail | null>(null);
  const [source, setSource] = useState("");
  const [err, setErr] = useState(false);
  // The AI EXPLAINER state. NEVER fired on load/hover (denial-of-wallet) — only the explicit button.
  const [explain, setExplain] = useState<Explain | null>(null);
  const [explaining, setExplaining] = useState(false);
  const [explainError, setExplainError] = useState(false);

  useEffect(() => {
    if (!path) return;
    setDetail(null);
    setSource("");
    setErr(false);
    setExplain(null); // a new module clears any prior synthesis; the user must re-request it
    setExplaining(false);
    setExplainError(false);
    api.module(path).then(setDetail).catch(() => setErr(true));
    api.source(path).then(setSource).catch(() => {});
  }, [path]);

  const runExplain = () => {
    if (explaining || !path) return;
    setExplaining(true);
    setExplainError(false);
    api
      .explain(path)
      .then(setExplain)
      .catch(() => setExplainError(true)) // surface live/auth failures — never silently swallow
      .finally(() => setExplaining(false));
  };

  return (
    <div className="min-h-0 flex-1 overflow-auto p-6">
      <div className="mx-auto max-w-5xl space-y-4">
        <Pane label="MODULE" status={detail?.indexed === false ? "gaps" : "ok"} bodyClass="p-6">
          <div className="flex flex-wrap items-baseline gap-x-3 gap-y-1">
            <h1 className="mono text-[15px] font-semibold text-foreground">{path || "—"}</h1>
            {err && <span data-testid="module-error" className="text-label text-refused">module not found</span>}
          </div>

          {detail && (
            <div className="mt-4 grid grid-cols-2 gap-4 sm:grid-cols-4">
              <Meta label="package" value={detail.package ?? "—"} />
              <Meta label="kind" value={detail.kind ?? "—"} />
              <Meta label="loc" value={detail.loc != null ? String(detail.loc) : "—"} />
              <Meta label="symbols" value={String(detail.symbols.length)} />
            </div>
          )}

          {/* Ownership panel (only when blame is present). */}
          {detail?.blame && (
            <div className="mt-5 rounded-md border border-border bg-surface-2 p-4">
              <div className="text-gauge text-muted-foreground">Ownership</div>
              <div className="mt-2 flex flex-wrap items-center gap-x-6 gap-y-2">
                <div className="flex items-center gap-2">
                  <span className="text-label text-muted-foreground">sole keeper</span>
                  <span className="mono text-[13px] text-inferred">{detail.blame.sole_keeper}</span>
                </div>
                <div className="flex items-center gap-2">
                  <span className="text-label text-muted-foreground">concentration</span>
                  <span className="mono text-[13px] text-foreground">{Math.round(detail.blame.concentration * 100)}%</span>
                </div>
                <div className="flex items-center gap-2">
                  <span className="text-label text-muted-foreground">last touched</span>
                  <span className="mono text-[13px] text-foreground">{detail.blame.last_touched}</span>
                </div>
                <div className="flex items-center gap-2">
                  <span className="text-label text-muted-foreground">risk</span>
                  <Risk n={detail.blame.risk} />
                </div>
              </div>
            </div>
          )}

          {/* Deciding thread, or the honest "no recorded why" state. */}
          {detail && (
            <div className="mt-4">
              {detail.thread ? (
                <a
                  href={detail.thread.url}
                  target="_blank"
                  rel="noreferrer"
                  className="inline-flex items-center gap-1 text-label text-info hover:underline"
                >
                  deciding thread · PR #{detail.thread.ref} — {detail.thread.title} ↗
                </a>
              ) : detail.indexed === false ? (
                <div className="inline-flex items-center gap-2 rounded-md border border-refused/40 bg-refused/12 px-3 py-1.5 text-[13px] text-refused">
                  <ShieldOff className="size-3.5 shrink-0" aria-hidden />
                  not indexed — no recorded why (bus-factor gap)
                </div>
              ) : (
                <p className="text-label text-muted-foreground">No deciding thread recorded for this module.</p>
              )}
            </div>
          )}

          {/* Questions that target this module. */}
          {detail && detail.questions.length > 0 && (
            <div className="mt-5">
              <div className="text-gauge text-muted-foreground">Ask about this module</div>
              <div className="mt-2 space-y-2">
                {detail.questions.map((q) => (
                  <Link
                    key={q.question}
                    to={`/ask?q=${encodeURIComponent(q.question)}`}
                    className="flex w-full items-center gap-2 rounded-md border border-border bg-surface-2 px-3 py-2 text-left text-[14px] text-foreground hover:bg-surface-3"
                  >
                    <span className={cn("size-1.5 shrink-0 rounded-full", q.type === "refuse" ? "bg-inferred" : "bg-verified")} />
                    <span className="truncate">{q.question}</span>
                  </Link>
                ))}
              </div>
            </div>
          )}
        </Pane>

        {/* AI EXPLAINER — synthesis BEYOND the source. The button is the ONLY trigger (never auto-fires
            on load/hover — denial-of-wallet). The card keeps the teal basis and amber synthesis apart. */}
        <Pane label="EXPLAIN BEYOND THE SOURCE" status="inferred" bodyClass="p-6">
          <p className="text-[13px] leading-5 text-text-dim">
            Ask the agent to reason about this module beyond its own code — which modules connect to it
            (from the import graph), why it matters, and the questions the source and PRs don&apos;t answer.
            <span className="text-inferred"> This is AI inference, kept separate from anything proven.</span>
          </p>
          {!explain && !explainError && (
            <button
              data-testid="explain-button"
              onClick={runExplain}
              disabled={explaining}
              className="mt-3 inline-flex items-center gap-1.5 rounded-md border border-inferred/50 bg-inferred/12 px-3 py-2 text-[14px] font-medium text-inferred hover:bg-inferred/20 disabled:opacity-60"
            >
              <Sparkles className="size-4" aria-hidden />
              {explaining ? "Reasoning…" : "Explain beyond the source"}
            </button>
          )}
          {explainError && (
            <div
              data-testid="explain-error"
              className="mt-3 rounded-md border border-l-2 border-border border-l-inferred bg-surface-2 p-3"
            >
              <p className="text-code text-text-dim">Live AI couldn’t be reached — reauthenticate or retry.</p>
              <button
                onClick={runExplain}
                className="mt-2 inline-flex items-center gap-1.5 rounded-md border border-border-strong bg-surface-3 px-3 py-1.5 text-[13px] font-medium text-foreground hover:bg-overlay"
              >
                <RotateCcw className="size-3.5" aria-hidden /> Retry
              </button>
            </div>
          )}
          {explain && <ExplainCard e={explain} />}
        </Pane>

        {/* Source. */}
        <Pane label="SOURCE" status="ok" bodyClass="p-0">
          <div className="h-[60vh]">
            {source ? (
              <CodeView source={source} highlight={null} path={path} thread={detail?.thread ?? null} />
            ) : (
              <p className="p-4 text-code text-muted-foreground">
                {err ? "Source unavailable." : "Loading source…"}
              </p>
            )}
          </div>
        </Pane>
      </div>
    </div>
  );
}
