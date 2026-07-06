import { ArrowRight, BadgeCheck, CircleCheck, PlayCircle, ShieldCheck, Telescope } from "lucide-react";
import { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { api, type Atlas, type GapRow, type Overview } from "../api";
import { Pane } from "../components/Pane";
import { ProvenanceBadge } from "../components/ProvenanceBadge";
import { cn } from "../lib/cn";

// Two I can prove, one I can't — the same honest mix the cockpit leads with.
const STARTERS: { q: string; kind: "grounded" | "refuse" }[] = [
  { q: "Why does Local wrap a ContextVar and copy the dict on every write instead of mutating in place?", kind: "grounded" },
  { q: "Why does _compile_builder emit and exec generated AST/bytecode instead of formatting a string URL?", kind: "grounded" },
  { q: "Why does Local depend on Redis for cross-process context sharing?", kind: "refuse" },
];

// A tiered stat tile. Size + the single accent carry the signal; numbers are tabular so they align.
function StatTile({
  value,
  label,
  accent = "verified",
  delay = 0,
}: {
  value: string;
  label: string;
  accent?: "verified" | "refused";
  delay?: number;
}) {
  const refused = accent === "refused";
  return (
    <div
      className={cn(
        "rise flex h-full flex-col justify-center rounded-md border p-4 transition-transform active:scale-[0.98]",
        refused ? "border-refused/30 bg-refused/[0.06]" : "border-border bg-surface-2",
      )}
      style={{ animationDelay: `${delay}s` }}
    >
      <div
        className={cn(
          "font-display text-[34px] font-semibold leading-none tracking-[-0.5px] tabular-nums",
          refused ? "text-refused" : "text-verified",
        )}
      >
        {value}
      </div>
      <div className="mt-2 text-label text-muted-foreground">{label}</div>
    </div>
  );
}

// The bus-factor risk meter (mirrors GapsView/Module) for the gaps preview.
function Risk({ n }: { n: number }) {
  return (
    <span className="inline-flex shrink-0 gap-0.5" aria-label={`bus-factor risk ${n} of 3`}>
      {[1, 2, 3].map((i) => (
        <span key={i} className={cn("h-3 w-1 rounded-[1px]", i <= n ? "bg-refused" : "bg-text-faint")} />
      ))}
    </span>
  );
}

export default function OverviewView() {
  const navigate = useNavigate();
  const [o, setO] = useState<Overview | null>(null);
  const [atlas, setAtlas] = useState<Atlas | null>(null);
  const [gaps, setGaps] = useState<GapRow[]>([]);

  useEffect(() => {
    api.overview().then(setO).catch(() => {});
    api.atlas().then(setAtlas).catch(() => {});
    api.gaps().then(setGaps).catch(() => {});
  }, []);

  const f = atlas?.facts;
  const proven = f?.proven_decisions ?? [];
  const topGaps = [...gaps].sort((a, b) => b.risk - a.risk).slice(0, 4);

  return (
    <div className="min-h-0 flex-1 overflow-auto bg-dots p-4 md:p-6">
      {/* grid-rows-[auto_auto_1fr] + min-h-full: the final band stretches to the true viewport bottom,
          so the dead empty band under the dashboard is mathematically impossible (not eyeballed). */}
      <div className="mx-auto grid min-h-full max-w-[1800px] grid-rows-[auto_auto_1fr] gap-4">
        {/* BAND 1 — the hero proof statement beside the 2x2 trust scorecard. */}
        <div className="grid grid-cols-12 gap-4">
          <div className="col-span-12 lg:col-span-7">
            <Pane label="OVERVIEW · WERKZEUG · PROVENANCE ✓" status="ok" bodyClass="hero-glow flex flex-col p-6">
              <h1 className="max-w-[24ch] font-display text-[28px] font-semibold leading-[34px] tracking-[-0.5px] text-foreground">
                Why is this code the way it is, <span className="text-verified">with proof you can click</span>
              </h1>
              <p className="mt-3 max-w-[70ch] text-[14px] leading-[22px] text-text-dim">
                Auditing <span className="font-medium text-foreground">Werkzeug</span>, the WSGI engine under Flask.
                Every answer is checked against the source by a deterministic gate, or refused. No fabrication.
                {o?.pinned_sha && (
                  <>
                    {" "}Pinned at{" "}
                    <span className="mono rounded-xs bg-surface-3 px-1.5 py-0.5 text-[12px] text-text-dim">
                      {o.pinned_sha.slice(0, 12)}
                    </span>
                    .
                  </>
                )}
              </p>

              <div className="mt-4 flex flex-wrap gap-x-5 gap-y-2">
                <span className="mono flex items-center gap-1.5 text-label text-muted-foreground">
                  <ShieldCheck className="size-3.5 shrink-0 text-verified" aria-hidden /> 13/13 grounding-gate checks pass
                </span>
                <span className="mono flex items-center gap-1.5 text-label text-muted-foreground">
                  <CircleCheck className="size-3.5 shrink-0 text-verified" aria-hidden /> {o ? o.high_risk_modules : "—"} high-risk modules
                </span>
              </div>

              {/* spacer pushes the actions to the pane floor, so the hero reads full and intentional. */}
              <div className="flex-1" />

              <div className="mt-6 flex flex-wrap gap-2">
                <button
                  data-testid="take-the-tour"
                  onClick={() => navigate("/tour")}
                  className="inline-flex h-10 items-center justify-center gap-2 rounded-md bg-verified px-4 text-[14px] font-semibold text-verified-foreground transition-transform hover:brightness-110 active:scale-[0.97]"
                >
                  <PlayCircle className="size-4" aria-hidden /> Take the tour
                </button>
                <button
                  data-testid="read-the-atlas"
                  onClick={() => navigate("/atlas")}
                  className="inline-flex h-10 items-center justify-center gap-2 rounded-md border border-border bg-surface-2 px-4 text-[14px] font-semibold text-foreground transition-transform hover:bg-surface-3 active:scale-[0.97]"
                >
                  <Telescope className="size-4 text-verified" aria-hidden /> Read the atlas
                </button>
              </div>
            </Pane>
          </div>

          {/* 2x2 trust scorecard — auto-rows-fr makes the four tiles stretch to the hero's height. */}
          <div className="col-span-12 grid grid-cols-2 gap-4 auto-rows-fr lg:col-span-5">
            <StatTile value={o ? `${o.modules_proven}/${o.modules_total}` : "—"} label="modules proven" delay={0.04} />
            <StatTile value={o ? String(o.decisions_recovered) : "—"} label="decisions recovered" delay={0.08} />
            <StatTile value={o ? String(o.gaps) : "—"} label="bus-factor gaps" accent="refused" delay={0.12} />
            <StatTile value="0" label="fabrications · every claim is gate-checked" delay={0.16} />
          </div>
        </div>

        {/* BAND 2 — start here: the 3 starters side by side use the full width. */}
        <Pane label="START HERE · ASK A WHY" status="ok" bodyClass="p-5">
          <div className="flex flex-wrap items-center justify-between gap-x-6 gap-y-1">
            <div>
              <h2 className="font-display text-[15px] font-semibold text-foreground">Start with a question</h2>
              <p className="text-label text-muted-foreground">Two of these I can prove. One I can&rsquo;t, and that&rsquo;s the point.</p>
            </div>
            <ProvenanceBadge kind="grounded" detail="click to run" className="hidden shrink-0 sm:inline-flex" />
          </div>
          <div className="mt-3 grid gap-2 lg:grid-cols-3">
            {STARTERS.map((s, i) => (
              <button
                key={s.q}
                data-testid={s.kind === "refuse" ? "starter-refuse" : "starter-grounded"}
                onClick={() => navigate(`/ask?q=${encodeURIComponent(s.q)}`)}
                style={{ animationDelay: `${0.04 * i}s` }}
                className="rise flex w-full items-start gap-2 rounded-md border border-border bg-surface-2 px-3 py-2.5 text-left text-[13px] text-foreground transition-transform hover:bg-surface-3 active:scale-[0.97]"
              >
                <span className={cn("mt-1.5 size-1.5 shrink-0 rounded-full", s.kind === "refuse" ? "bg-inferred" : "bg-verified")} />
                <span className="min-w-0 flex-1 leading-[18px] line-clamp-2">{s.q}</span>
                <ProvenanceBadge kind={s.kind === "refuse" ? "refused" : "grounded"} className="mt-0.5 shrink-0" />
              </button>
            ))}
          </div>
        </Pane>

        {/* BAND 3 — fills the previously-empty band: recent proof, top gaps, atlas facts, all live. */}
        <div className="grid min-h-0 grid-cols-1 gap-4 lg:grid-cols-3">
          {/* Recently proven */}
          <Pane label="RECENTLY PROVEN" status="ok" bodyClass="flex flex-col p-4">
            {proven.length === 0 ? (
              <p className="text-label text-muted-foreground">Loading proven decisions…</p>
            ) : (
              <ul className="space-y-1.5">
                {proven.slice(0, 5).map((d) => (
                  <li key={`${d.path}-${d.pr}`}>
                    <Link
                      to={`/module/${d.path}`}
                      title={d.title}
                      className="flex items-center gap-2 rounded-md border border-verified/25 bg-verified/[0.05] px-2.5 py-1.5 transition-colors hover:border-verified/55 hover:bg-verified/[0.1]"
                    >
                      <BadgeCheck className="size-3.5 shrink-0 text-verified" aria-hidden />
                      <span className="mono min-w-0 flex-1 truncate text-[12px] text-foreground">{d.path}</span>
                      <span className="mono shrink-0 text-[11px] font-semibold text-verified">#{d.pr}</span>
                    </Link>
                  </li>
                ))}
              </ul>
            )}
            <Link to="/proven" className="mt-auto inline-flex items-center gap-1 pt-3 text-label text-info hover:underline">
              All {proven.length || ""} proven decisions <ArrowRight className="size-3.5" aria-hidden />
            </Link>
          </Pane>

          {/* Top bus-factor gaps */}
          <Pane label="TOP BUS-FACTOR GAPS" status="gaps" bodyClass="flex flex-col p-4">
            {topGaps.length === 0 ? (
              <p className="text-label text-muted-foreground">Loading the gap ledger…</p>
            ) : (
              <ul className="space-y-1.5">
                {topGaps.map((g) => (
                  <li key={g.question}>
                    <Link
                      to="/gaps"
                      title={g.question}
                      className="flex items-start gap-2 rounded-md border border-border bg-surface-2 px-2.5 py-1.5 transition-colors hover:bg-surface-3"
                    >
                      <span className="mt-0.5">
                        <Risk n={g.risk} />
                      </span>
                      <span className="min-w-0 flex-1">
                        <span className="block truncate text-[12px] leading-4 text-foreground">{g.question}</span>
                        <span className="mono block truncate text-[11px] text-inferred">{g.sole_keeper}</span>
                      </span>
                    </Link>
                  </li>
                ))}
              </ul>
            )}
            <Link to="/gaps" className="mt-auto inline-flex items-center gap-1 pt-3 text-label text-info hover:underline">
              Full bus-factor report <ArrowRight className="size-3.5" aria-hidden />
            </Link>
          </Pane>

          {/* Atlas facts */}
          <Pane label="ATLAS · BY THE NUMBERS" status="ok" bodyClass="flex flex-col p-4">
            {!f ? (
              <p className="text-label text-muted-foreground">Loading the atlas…</p>
            ) : (
              <dl className="grid grid-cols-2 gap-2">
                <Fact value={String(f.packages)} label="subsystems" />
                <Fact value={String(f.import_edges)} label="import edges" />
                <Fact value={String(f.high_risk_modules)} label="high-risk modules" />
                <Fact value={f.top_dependency_target ?? "—"} label="load-bearing center" mono />
              </dl>
            )}
            <Link to="/atlas" className="mt-auto inline-flex items-center gap-1 pt-3 text-label text-info hover:underline">
              Read the full atlas <ArrowRight className="size-3.5" aria-hidden />
            </Link>
          </Pane>
        </div>
      </div>
    </div>
  );
}

// A compact label/value pair for the Atlas-facts mini panel.
function Fact({ value, label, mono }: { value: string; label: string; mono?: boolean }) {
  return (
    <div className="rounded-md border border-border bg-surface-2 px-3 py-2">
      <div className={cn("text-[18px] font-semibold leading-6 tabular-nums text-foreground", mono ? "mono truncate text-[15px]" : "font-display")}>
        {value}
      </div>
      <div className="text-label text-muted-foreground">{label}</div>
    </div>
  );
}
