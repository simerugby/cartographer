import { BookText, Briefcase, Network, Telescope } from "lucide-react";
import { useEffect, useState } from "react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";
import { type Atlas, api } from "../api";
import { Pane } from "../components/Pane";
import { ProvenanceBadge } from "../components/ProvenanceBadge";
import { cn } from "../lib/cn";

type Lens = "business" | "technical";

// A by-the-numbers tile (mirrors OverviewView's Tile). Always teal — every value is a deterministic
// rollup of the fixtures the map already trusts, so it is GROUNDED.
function Tile({ value, label }: { value: string; label: string }) {
  return (
    <div className="rounded-md border border-border bg-surface-2 p-4">
      <div className="font-display text-[28px] font-semibold leading-8 tracking-[-0.5px] tabular-nums text-verified">{value}</div>
      <div className="mt-1 text-label text-muted-foreground">{label}</div>
    </div>
  );
}

// The 3-segment bus-factor risk meter, reused from ModuleView. Here it shows a subsystem's count of
// high-risk modules as a 0–3 bar (0 / a few / many) so the key-person picture reads at a glance.
function Risk({ n }: { n: number }) {
  return (
    <span className="inline-flex gap-0.5" aria-label={`high-risk level ${n} of 3`}>
      {[1, 2, 3].map((i) => (
        <span key={i} className={cn("h-3 w-1 rounded-[1px]", i <= n ? "bg-refused" : "bg-text-faint")} />
      ))}
    </span>
  );
}

const LENSES: { key: Lens; label: string; Icon: typeof Briefcase }[] = [
  { key: "business", label: "Business", Icon: Briefcase },
  { key: "technical", label: "Technical", Icon: Network },
];

export default function AtlasView() {
  const navigate = useNavigate();
  const [params, setParams] = useSearchParams();
  const [atlas, setAtlas] = useState<Atlas | null>(null);

  // Fetch ONCE. The lens toggle only re-reads URL state — it never refetches.
  useEffect(() => {
    api.atlas().then(setAtlas).catch(() => {});
  }, []);

  const lens: Lens = params.get("lens") === "technical" ? "technical" : "business";
  const setLens = (next: Lens) => setParams({ lens: next }, { replace: true });

  const f = atlas?.facts;
  // Map a subsystem's high-risk module count to the 0–3 meter (0 / ≤2 / >2).
  const riskLevel = (n: number) => (n === 0 ? 0 : n <= 2 ? 1 : n <= 5 ? 2 : 3);

  return (
    <div className="min-h-0 flex-1 overflow-auto bg-dots p-4 md:p-6">
      <div className="mx-auto max-w-[1800px] space-y-4">
        <Pane label="ATLAS · WERKZEUG · THE BIG PICTURE ✓" status="ok" bodyClass="p-6">
          <div className="flex flex-wrap items-start justify-between gap-x-6 gap-y-3">
            <div className="min-w-0 max-w-2xl">
              <h1 className="font-display text-[26px] font-semibold leading-[32px] tracking-[-0.5px] text-foreground">
                The whole system, at a glance
              </h1>
              <p className="mt-2 text-[14px] leading-[22px] text-text-dim">
                What this codebase is, how it holds together, and where the key-person risk lives. Every
                number below is computed from the index, import graph, blame, and the cited PR threads. No
                AI. <span className="font-medium text-verified">All grounded.</span>
              </p>
            </div>

            {/* LENS toggle — switching is URL-only; it does NOT refetch. */}
            <div className="flex shrink-0 items-center gap-3">
              <Telescope className="hidden size-6 shrink-0 text-verified sm:block" aria-hidden />
              <div className="inline-flex flex-col items-end gap-2">
                <div className="inline-flex rounded-md border border-border bg-surface-2 p-0.5" role="tablist" aria-label="Atlas lens">
                  {LENSES.map(({ key, label, Icon }) => (
                    <button
                      key={key}
                      role="tab"
                      aria-selected={lens === key}
                      data-testid={`atlas-lens-${key}`}
                      onClick={() => setLens(key)}
                      className={cn(
                        "inline-flex items-center gap-1.5 rounded-[5px] px-3 py-1.5 text-[13px] font-medium transition-colors",
                        lens === key ? "bg-verified/14 text-verified" : "text-text-dim hover:text-foreground",
                      )}
                    >
                      <Icon className="size-3.5" aria-hidden /> {label}
                    </button>
                  ))}
                </div>
                <ProvenanceBadge kind="grounded" detail="deterministic · no LLM" />
              </div>
            </div>
          </div>
        </Pane>

        {/* ABOUT (static, left) beside THE FACTS (grounded rollup, right) — a width-using grid so the
            big picture reads without a long single-column scroll. items-start keeps panes content-height. */}
        <div className="grid grid-cols-1 items-start gap-4 lg:grid-cols-12">
          {/* ABOUT — a STATIC, hand-written description of the repo (what it is, why it exists, why it
              matters). Deliberately NOT AI: a fixed editorial summary, not generated, never amber. */}
          <Pane label="ABOUT WERKZEUG" status="ok" bodyClass="p-5" className="lg:col-span-4">
            <div data-testid="atlas-about" className="flex gap-3">
              <BookText className="mt-0.5 size-5 shrink-0 text-verified" aria-hidden />
              <div className="space-y-3 text-[13px] leading-[20px] text-text-dim">
                <p>
                  <span className="font-medium text-foreground">Werkzeug</span> is the WSGI utility library
                  that <span className="font-medium text-foreground">Flask is built on</span>, one of the core
                  projects of the Pallets team. WSGI is the standard contract between a Python web application
                  and the web server that runs it; Werkzeug implements the hard parts of that contract so the
                  frameworks and apps above it don&apos;t have to.
                </p>
                <p>
                  It was created to stop every web framework from re-writing the same low-level, error-prone
                  plumbing. Instead of each project hand-rolling request parsing, URL routing, and HTTP handling,
                  Werkzeug provides those primitives once, correctly: request/response objects, a URL routing
                  map, header and form-data parsing, a full interactive debugger, a development server, and a
                  large kit of HTTP utilities.
                </p>
                <p>
                  That is why it matters: it handles the fiddly, spec-compliant details of HTTP, correctly and
                  with very few dependencies, so the code on top stays simple. It is heavily battle-tested and
                  sits underneath a large share of the Python web ecosystem, which also makes it a sharp test
                  case for this tool: a real, widely-depended-on codebase whose decisions need a paper trail.
                </p>
              </div>
            </div>
          </Pane>

          {/* THE FACTS — identical grounded data, lens chooses the framing/emphasis. */}
          <Pane
            label={lens === "business" ? "BY THE NUMBERS" : "THE SUBSYSTEMS"}
            status="ok"
            bodyClass="p-5"
            className="lg:col-span-8"
          >
            <div data-testid="atlas-facts" className="space-y-6">
              {!f ? (
                <p className="text-label text-muted-foreground">Loading the atlas…</p>
              ) : lens === "business" ? (
                <BusinessLens f={f} riskLevel={riskLevel} />
              ) : (
                <TechnicalLens f={f} navigate={navigate} />
              )}
            </div>
          </Pane>
        </div>

        <div className="px-1">
          <Link
            to="/ask"
            className="inline-flex items-center gap-1 text-label text-info hover:underline"
            data-testid="atlas-to-map"
          >
            See it on the map →
          </Link>
        </div>
      </div>
    </div>
  );
}

// BUSINESS lens: what is this system, who depends on it, where's the key-person risk — plain structural
// terms. Tiles + per-subsystem risk bars (linking to /gaps). Same grounded facts as the technical lens.
function BusinessLens({
  f,
  riskLevel,
}: {
  f: NonNullable<Atlas["facts"]>;
  riskLevel: (n: number) => number;
}) {
  return (
    <>
      <p className="max-w-[70ch] text-[14px] leading-[22px] text-text-dim">
        <span className="font-medium text-foreground">{f.repo}</span> is the WSGI engine under Flask:{" "}
        {f.modules_total} modules across {f.packages} subsystems. We have recovered a documented,
        PR-cited rationale for <span className="text-verified">{f.modules_proven}</span> of them — the rest
        run on knowledge that lives only in people's heads.
      </p>

      <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
        <Tile value={`${f.modules_proven}/${f.modules_total}`} label="modules with a proven why" />
        <Tile value={String(f.decisions_recovered)} label="decisions recovered" />
        <Tile value={String(f.high_risk_modules)} label="high-risk modules (bus factor)" />
        <Tile value={String(f.gaps)} label="bus-factor gaps logged" />
      </div>

      {/* The two structural reads side by side on a wide pane — key-person risk + the dependency picture. */}
      <div className="grid gap-6 xl:grid-cols-2">
        <div>
          <h2 className="font-display text-[15px] font-semibold text-foreground">Where the key-person risk lives</h2>
          <p className="mt-1 text-label text-muted-foreground">
            High-risk = one author holds ≥75% of a module's history. The wider the bar, the more single-owner
            modules in that subsystem.
          </p>
          <div className="mt-3 space-y-2">
            {f.per_package.map((p) => (
              <div
                key={p.package}
                className="flex items-center gap-3 rounded-md border border-border bg-surface-2 px-3 py-2"
              >
                <span className="mono w-28 shrink-0 truncate text-[13px] text-foreground">{p.package}</span>
                <Risk n={riskLevel(p.high_risk)} />
                <span className="text-label text-muted-foreground">
                  {p.high_risk}/{p.modules} high-risk · {p.proven} proven
                </span>
              </div>
            ))}
          </div>
          <Link to="/gaps" className="mt-3 inline-flex items-center gap-1 text-label text-info hover:underline">
            See the ranked bus-factor gap report →
          </Link>
        </div>

        <div>
          <h2 className="font-display text-[15px] font-semibold text-foreground">Who depends on whom</h2>
          <p className="mt-1 text-label text-muted-foreground">
            The strongest cross-subsystem dependencies, from the import graph. The{" "}
            <span className="mono text-foreground">{f.top_dependency_target}</span> subsystem is the most
            depended-on — it is the load-bearing center.
          </p>
          <div className="mt-3 space-y-1.5">
            {f.dependencies.slice(0, 6).map((d) => (
              <div
                key={`${d.from_pkg}->${d.to_pkg}`}
                className="flex items-center gap-2 rounded-md border border-border bg-surface-2 px-3 py-2 text-[13px] text-text-dim"
              >
                <span className="mono text-foreground">{d.from_pkg}</span>
                <span className="text-text-faint">→</span>
                <span className="mono text-foreground">{d.to_pkg}</span>
                <span className="ml-auto mono text-muted-foreground">{d.count} imports</span>
              </div>
            ))}
          </div>
        </div>
      </div>
    </>
  );
}

// TECHNICAL lens: the subsystems, how they connect (the import-graph dependency matrix), the
// architecture seams, and the proven PR-cited decisions (each links to its module page).
function TechnicalLens({
  f,
  navigate,
}: {
  f: NonNullable<Atlas["facts"]>;
  navigate: (to: string) => void;
}) {
  return (
    <>
      <p className="max-w-[70ch] text-[14px] leading-[22px] text-text-dim">
        {f.packages} subsystems, {f.modules_total} modules, {f.import_edges} import edges. Pinned at{" "}
        <span className="mono rounded-xs bg-surface-3 px-1.5 py-0.5 text-[12px] text-text-dim">{f.pinned_sha}</span>.
      </p>

      {/* The subsystems list + the dependency matrix sit side by side on a wide pane. */}
      <div className="grid gap-6 xl:grid-cols-2">
        <div>
          <h2 className="font-display text-[15px] font-semibold text-foreground">The {f.packages} subsystems</h2>
          <div className="mt-3 space-y-2">
            {f.per_package.map((p) => (
              <div
                key={p.package}
                className="flex flex-wrap items-center gap-x-3 gap-y-1 rounded-md border border-border bg-surface-2 px-3 py-2"
              >
                <span className="mono w-28 shrink-0 truncate text-[13px] text-foreground">{p.package}</span>
                <span className="text-label text-muted-foreground">{p.modules} modules</span>
                <span className="text-label text-muted-foreground">mostly {p.kind_dominant}</span>
                <span className="ml-auto text-label text-muted-foreground">{p.proven} proven</span>
              </div>
            ))}
          </div>
        </div>

        <div>
          <h2 className="font-display text-[15px] font-semibold text-foreground">How they connect</h2>
          <p className="mt-1 text-label text-muted-foreground">
            The cross-subsystem dependency matrix — <span className="text-foreground">extracted from the import graph</span>.
            Everything routes through <span className="mono text-foreground">{f.top_dependency_target}</span> (the
            architecture seam).
          </p>
          <div className="mt-3 overflow-x-auto rounded-md border border-border">
            <table className="w-full text-left text-[13px]">
              <thead>
                <tr className="border-b border-border bg-surface-2 text-gauge text-muted-foreground">
                  <th className="px-3 py-2 font-medium">from</th>
                  <th className="px-3 py-2 font-medium">→ to</th>
                  <th className="px-3 py-2 text-right font-medium">imports</th>
                </tr>
              </thead>
              <tbody>
                {f.dependencies.map((d) => (
                  <tr key={`${d.from_pkg}->${d.to_pkg}`} className="border-b border-border last:border-0">
                    <td className="mono px-3 py-1.5 text-foreground">{d.from_pkg}</td>
                    <td className="mono px-3 py-1.5 text-text-dim">{d.to_pkg}</td>
                    <td className="mono px-3 py-1.5 text-right text-foreground">{d.count}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </div>

      <div>
        <h2 className="font-display text-[15px] font-semibold text-foreground">The proven decisions</h2>
        <p className="mt-1 text-label text-muted-foreground">
          {f.modules_proven} modules whose rationale we can cite to a real PR thread.
        </p>
        <div className="mt-3 grid gap-2 sm:grid-cols-2">
          {f.proven_decisions.map((d) => (
            <button
              key={`${d.path}-${d.pr}`}
              onClick={() => navigate(`/module/${d.path}`)}
              className="flex w-full items-center gap-2 rounded-md border border-border bg-surface-2 px-3 py-2 text-left text-[14px] text-foreground hover:bg-surface-3"
            >
              <span className="size-1.5 shrink-0 rounded-full bg-verified" />
              <span className="mono min-w-0 flex-1 truncate text-[13px]">{d.path}</span>
              <span className="mono shrink-0 text-label text-muted-foreground">PR #{d.pr}</span>
            </button>
          ))}
        </div>
      </div>
    </>
  );
}
