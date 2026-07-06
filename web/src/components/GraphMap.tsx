import cytoscape from "cytoscape";
import { Maximize2, Minus, Plus } from "lucide-react";
import { useEffect, useRef } from "react";
import type { GraphData } from "../api";

function cssVar(name: string, fallback: string): string {
  const v = getComputedStyle(document.documentElement).getPropertyValue(name).trim();
  return v || fallback;
}

// The provenance map (display only — never a citation source). Teal = grounded, amber = inferred,
// red border = high bus-factor risk. Click a node to cite + compose its "why".
export function GraphMap({
  data,
  selected,
  onSelect,
  onBackground,
  announce,
}: {
  data: GraphData | null;
  selected?: string | null;
  onSelect: (path: string) => void;
  // Tapping empty canvas (not a node) clears the selection so the whole graph is visible again.
  onBackground?: () => void;
  // sr-only live announcement for the selected module + its citation (AT cannot read the canvas).
  announce?: string | null;
}) {
  const host = useRef<HTMLDivElement>(null);
  const cyRef = useRef<cytoscape.Core | null>(null);

  useEffect(() => {
    if (!host.current || !data) return;
    const teal = cssVar("--verified", "#2dd4bf");
    const amber = cssVar("--inferred", "#f4c152");
    const red = cssVar("--refused", "#ff5c5c");
    const cy = cytoscape({
      container: host.current,
      elements: [...data.nodes, ...data.edges],
      style: [
        {
          selector: "node",
          style: {
            shape: "round-rectangle",
            "background-color": "#1b2230",
            "border-width": 2,
            "border-color": (n: cytoscape.NodeSingular) => (n.data("provenance") === "grounded" ? teal : amber),
            label: "data(label)",
            color: "#e6edf3",
            "font-size": 12,
            "min-zoomed-font-size": 7,
            "font-family": "JetBrains Mono Variable, monospace",
            "text-valign": "bottom",
            "text-margin-y": 6,
            width: (n: cytoscape.NodeSingular) => 64 + Number(n.data("symbols") || 0) * 2.2,
            height: 34,
          },
        },
        // a second, color-independent channel: symbol-kind -> node shape (grayscale-safe).
        { selector: 'node[kind = "function"]', style: { shape: "ellipse" } },
        { selector: 'node[kind = "module"]', style: { shape: "diamond" } },
        { selector: "node[risk = 3]", style: { "border-color": red } },
        // package community boxes (compound parents)
        {
          selector: "node:parent",
          style: {
            shape: "round-rectangle",
            "background-color": "#0e1420",
            "background-opacity": 0.45,
            "border-width": 1,
            "border-color": "#2a3342",
            "border-style": "dashed",
            label: "data(label)",
            color: "#8b97a8",
            "font-size": 13,
            "font-family": "Space Grotesk Variable, sans-serif",
            "text-valign": "top",
            "text-halign": "center",
            "text-margin-y": -6,
            "text-transform": "uppercase",
            padding: "18px",
          },
        },
        // edges carry provenance: structural imports (extracted) recede; shared-thread (inferred) pops.
        { selector: "edge", style: { width: 1, "curve-style": "bezier", "target-arrow-shape": "none" } },
        {
          selector: 'edge[prov = "extracted"]',
          style: {
            "line-color": teal, "line-opacity": 0.38, width: 1.4,
            "target-arrow-shape": "triangle", "target-arrow-color": teal, "arrow-scale": 0.7,
          },
        },
        {
          selector: 'edge[prov = "inferred"]',
          style: {
            "line-color": amber, "line-style": "dashed", "line-dash-pattern": [6, 3],
            "line-opacity": 0.9, width: 1.5,
          },
        },
        {
          selector: "node:selected",
          style: { "border-color": teal, "border-width": 3, "overlay-color": teal, "overlay-opacity": 0.14 },
        },
        // Neighborhood highlight on click: dim everything OUTSIDE the clicked module's connections,
        // and light up its edges + the modules it connects to (keeping each edge's provenance color).
        { selector: ".faded", style: { opacity: 0.1, "text-opacity": 0.06 } },
        { selector: "node.nbr", style: { "border-width": 3 } },
        { selector: "edge.nbr", style: { "line-opacity": 1, width: 2.4 } },
      ],
      layout: { name: "preset", fit: true, padding: 60 },
      minZoom: 0.3,
      maxZoom: 3,                 // allow zooming in far enough to read dense clusters (was 1.6)
      wheelSensitivity: 0.45,     // more responsive wheel zoom (0.2 felt sluggish)
      autoungrabify: true,
    });
    cyRef.current = cy;
    cy.on("tap", "node", (e) => {
      const id = e.target.id();
      if (!id.startsWith("pkg:")) onSelect(id);  // package boxes are not citable
    });
    // A tap on empty canvas (target IS the core, not a node/edge) clears the selection so the user
    // sees the whole graph again — exactly as before anything was clicked.
    cy.on("tap", (e) => {
      if (e.target === cy) onBackground?.();
    });
    // Double-click zooms IN toward the clicked point (a familiar map gesture; cytoscape has none by default).
    cy.on("dbltap", (e) => {
      const z = Math.min(cy.maxZoom(), cy.zoom() * 1.6);
      cy.animate({ zoom: { level: z, renderedPosition: e.renderedPosition } }, { duration: 160, easing: "ease-out" });
    });
    return () => cy.destroy();
  }, [data, onSelect, onBackground]);

  const prevSelected = useRef<string | null>(null);
  useEffect(() => {
    const cy = cyRef.current;
    if (!cy) return;
    const n = selected ? cy.getElementById(selected) : null;
    cy.batch(() => {
      cy.elements().removeClass("faded nbr");
      if (n && n.length) {
        // closedNeighborhood = the node + its incident edges + the modules at the other ends.
        const hood = n.closedNeighborhood();
        cy.elements().not(hood).not("node:parent").addClass("faded"); // keep the package boxes as context
        hood.addClass("nbr"); // light up the connections + connected modules
      }
    });
    cy.$("node:selected").unselect(); // always clear a prior selection — incl. the deselect (null) path
    if (n && n.length) {
      n.select();
      cy.animate({ fit: { eles: n.closedNeighborhood(), padding: 90 } }, { duration: 260, easing: "ease-out" });
    } else if (prevSelected.current) {
      // Just deselected (was a module, now null) — restore the FULL graph view so everything is visible
      // again, exactly as before anything was clicked. (Skips the initial mount, where prev is null.)
      cy.animate({ fit: { eles: cy.elements(), padding: 60 } }, { duration: 260, easing: "ease-out" });
    }
    prevSelected.current = selected ?? null;
  }, [selected]);

  // Cytoscape sizes to the container at init; in responsive layouts the map can start hidden (0x0,
  // e.g. a compact-mode tab that isn't active yet). Re-fit whenever the container gains real size so
  // the map is never a blank canvas after a pane switch.
  useEffect(() => {
    const el = host.current;
    if (!el || typeof ResizeObserver === "undefined") return;
    const ro = new ResizeObserver(() => {
      const cy = cyRef.current;
      if (cy && el.offsetWidth > 0 && el.offsetHeight > 0) {
        cy.resize();
        cy.fit(undefined, 60);
      }
    });
    ro.observe(el);
    return () => ro.disconnect();
  }, []);

  // Zoom around the viewport center, clamped to the configured min/max, with a short animation.
  const zoomByFactor = (factor: number) => {
    const cy = cyRef.current;
    if (!cy) return;
    const level = Math.min(cy.maxZoom(), Math.max(cy.minZoom(), cy.zoom() * factor));
    cy.animate(
      { zoom: { level, renderedPosition: { x: cy.width() / 2, y: cy.height() / 2 } } },
      { duration: 150, easing: "ease-out" },
    );
  };
  const fitAll = () => {
    const cy = cyRef.current;
    if (!cy) return;
    cy.animate({ fit: { eles: cy.elements(), padding: 60 } }, { duration: 220, easing: "ease-out" });
  };

  const zoomBtn =
    "flex size-7 items-center justify-center rounded-md border border-border bg-bezel/90 text-text-dim " +
    "backdrop-blur hover:bg-surface-3 hover:text-foreground focus:outline-none focus:ring-2 focus:ring-verified/40";

  return (
    <div className="relative h-full w-full">
      <div
        id="cy"
        className="h-full w-full"
        data-testid="graph"
        ref={host}
        role="application"
        aria-label="Provenance map"
      />
      {/* Zoom controls — scroll-wheel + double-click also zoom; these give precise, discoverable control. */}
      <div className="absolute right-2 top-2 flex flex-col gap-1" data-testid="map-zoom">
        <button type="button" onClick={() => zoomByFactor(1.35)} aria-label="Zoom in" className={zoomBtn}>
          <Plus className="size-4" aria-hidden />
        </button>
        <button type="button" onClick={() => zoomByFactor(1 / 1.35)} aria-label="Zoom out" className={zoomBtn}>
          <Minus className="size-4" aria-hidden />
        </button>
        <button type="button" onClick={fitAll} aria-label="Fit the whole map" title="Fit the whole map" className={zoomBtn}>
          <Maximize2 className="size-3.5" aria-hidden />
        </button>
      </div>
      <div className="sr-only" aria-live="polite" data-testid="map-live">
        {announce ?? ""}
      </div>
    </div>
  );
}
