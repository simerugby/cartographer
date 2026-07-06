import { useEffect, useState } from "react";
import { Route, Routes } from "react-router-dom";
import { api, type Overview } from "./api";
import { Rail } from "./components/Rail";
import { TopBar } from "./components/TopBar";
import AskView from "./views/AskView";
import AtlasView from "./views/AtlasView";
import GapsView from "./views/GapsView";
import ModuleView from "./views/ModuleView";
import OverviewView from "./views/OverviewView";
import ProvenView from "./views/ProvenView";
import TourView from "./views/TourView";

// The routed shell: a global TopBar + the left instrument Rail wrapping the active view.
export default function App() {
  const [overview, setOverview] = useState<Overview | null>(null);

  useEffect(() => {
    api.overview().then(setOverview).catch(() => {});
  }, []);

  return (
    <div className="flex h-screen w-screen flex-col overflow-hidden bg-background">
      <TopBar modules={overview?.modules_total ?? 0} />
      <div className="flex min-h-0 flex-1">
        <Rail />
        <main className="flex min-h-0 min-w-0 flex-1 flex-col">
          <Routes>
            <Route path="/" element={<OverviewView />} />
            <Route path="/atlas" element={<AtlasView />} />
            <Route path="/explain" element={<AtlasView />} />
            <Route path="/ask" element={<AskView />} />
            <Route path="/proven" element={<ProvenView />} />
            <Route path="/gaps" element={<GapsView />} />
            <Route path="/gaps/:id" element={<GapsView />} />
            <Route path="/module/*" element={<ModuleView />} />
            <Route path="/tour" element={<TourView />} />
            <Route path="*" element={<OverviewView />} />
          </Routes>
        </main>
      </div>
      <StatusFooter sha={overview?.pinned_sha} />
    </div>
  );
}

// A slim pinned status bar: anchors the flex shell bottom and doubles as an always-on trust legend
// (teal=proven / amber=inferred / red=refused) for the demo recording.
function StatusFooter({ sha }: { sha?: string }) {
  return (
    <footer className="flex h-7 shrink-0 items-center justify-between gap-3 border-t border-border bg-bezel px-4 text-gauge text-muted-foreground">
      <span className="mono truncate">
        build · werkzeug{sha ? ` · ${sha.slice(0, 12)}` : ""}
      </span>
      <span className="flex shrink-0 items-center gap-3">
        <LegendDot color="bg-verified" label="PROVEN" />
        <LegendDot color="bg-inferred" label="INFERRED" />
        <LegendDot color="bg-refused" label="REFUSED" />
      </span>
    </footer>
  );
}

function LegendDot({ color, label }: { color: string; label: string }) {
  return (
    <span className="inline-flex items-center gap-1.5">
      <span className={`size-1.5 rounded-full ${color}`} aria-hidden />
      <span className="hidden sm:inline">{label}</span>
    </span>
  );
}
