import { useEffect, useState } from "react";

// Three width bands drive the cockpit layout (Phase 7b). The boundaries match the existing
// Tailwind breakpoints so the desktop render is unchanged: compact < 1024 (md/lg threshold),
// rail 1024–1279 (lg), full >= 1280 (xl). `coarse` flags touch input (no hover) so we can keep
// tap targets generous. SSR-safe: matchMedia is read lazily and defaults assume the widest band.
export type LayoutMode = "compact" | "rail" | "full";
export type Layout = { mode: LayoutMode; coarse: boolean };

const RAIL = "(min-width: 1024px) and (max-width: 1279px)";
const FULL = "(min-width: 1280px)";
const COARSE = "(hover: none)";

function read(): Layout {
  if (typeof window === "undefined" || !window.matchMedia) return { mode: "full", coarse: false };
  const mode: LayoutMode = window.matchMedia(FULL).matches
    ? "full"
    : window.matchMedia(RAIL).matches
      ? "rail"
      : "compact";
  return { mode, coarse: window.matchMedia(COARSE).matches };
}

export function useLayout(): Layout {
  const [layout, setLayout] = useState<Layout>(read);

  useEffect(() => {
    if (typeof window === "undefined" || !window.matchMedia) return;
    const queries = [RAIL, FULL, COARSE].map((q) => window.matchMedia(q));
    const onChange = () => setLayout(read());
    onChange(); // resync once mounted (SSR default may have been wrong)
    for (const q of queries) q.addEventListener("change", onChange);
    return () => {
      for (const q of queries) q.removeEventListener("change", onChange);
    };
  }, []);

  return layout;
}
