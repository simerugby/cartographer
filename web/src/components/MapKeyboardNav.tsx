import { useMemo } from "react";
import type { GraphData } from "../api";

// A keyboard/AT path INTO the canvas map. Cytoscape paints to a <canvas>, which is invisible to
// the keyboard and to screen readers; this visually-hidden tree mirrors the same graph data as a
// real focusable list and fires the SAME onSelect(path) a node tap fires. Modules are grouped by
// package (the compound parents) so the structure matches the on-screen package community boxes.
// sr-only (not display:none) so it stays in the tab order and the accessibility tree.
export function MapKeyboardNav({
  data,
  onSelect,
}: {
  data: GraphData | null;
  onSelect: (path: string) => void;
}) {
  const groups = useMemo(() => {
    const by: Map<string, { id: string; label: string }[]> = new Map();
    for (const n of data?.nodes ?? []) {
      const d = n.data;
      if (d.isParent) continue; // package boxes are not citable
      const id = String(d.id ?? "");
      if (!id) continue;
      const pkg = (d.package as string | undefined) ?? "(root)";
      const label = String(d.label ?? id.split("/").pop() ?? id);
      (by.get(pkg) ?? by.set(pkg, []).get(pkg)!).push({ id, label });
    }
    return [...by.entries()]
      .map(([pkg, mods]) => [pkg, mods.sort((a, b) => a.label.localeCompare(b.label))] as const)
      .sort((a, b) => a[0].localeCompare(b[0]));
  }, [data]);

  return (
    <nav aria-label="Codebase map" className="sr-only">
      <ul>
        {groups.map(([pkg, mods]) => (
          <li key={pkg}>
            <span>{pkg}</span>
            <ul>
              {mods.map((m) => (
                <li key={m.id}>
                  <button type="button" onClick={() => onSelect(m.id)}>
                    {m.label}
                  </button>
                </li>
              ))}
            </ul>
          </li>
        ))}
      </ul>
    </nav>
  );
}
