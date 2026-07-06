#!/usr/bin/env python3
"""Build the display-only map skeleton from the committed sources (HERMETIC — no network).

Reads agent/fixtures/werkzeug_sources.json (all 52 modules) and writes
agent/fixtures/werkzeug_skeleton.json: per-module {package, symbols, loc, kind}, the intra-werkzeug
import graph, and BAKED deterministic node positions so the map renders as a clustered "cartographer's
chart" that is pixel-identical every run (needed for the Playwright visual baseline). The map is
DISPLAY ONLY — never a citation source (citations always come from the deterministic gate).

Usage:  cartographer/.venv/Scripts/python.exe cartographer/scripts/build_werkzeug_skeleton.py
"""
from __future__ import annotations

import ast
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "grounding"))
import gate  # noqa: E402  — the 13/13 symbol indexer (consistent symbol counts with the agent)

FIX = Path(__file__).resolve().parents[1] / "agent" / "fixtures"
PREFIX = "src/werkzeug/"


def _package(path: str) -> str:
    """src/werkzeug/routing/map.py -> 'routing'; src/werkzeug/local.py -> 'core'."""
    rest = path[len(PREFIX):]
    return rest.split("/")[0] if "/" in rest else "core"


def _kind(src: str) -> str:
    """Dominant top-level AST kind — a second, color-independent channel for the node glyph."""
    try:
        body = ast.parse(src).body
    except SyntaxError:
        return "module"
    classes = sum(isinstance(n, ast.ClassDef) for n in body)
    funcs = sum(isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) for n in body)
    if classes == 0 and funcs == 0:
        return "module"
    if classes > funcs:
        return "class"
    if funcs > classes:
        return "function"
    return "mixed"


def _module_to_path(dotted: str, modules: set[str]) -> str | None:
    """'werkzeug.routing.map' -> 'src/werkzeug/routing/map.py' (or .../__init__.py) if it's one of ours."""
    if not dotted.startswith("werkzeug"):
        return None
    rel = dotted.replace(".", "/")
    for cand in (f"src/{rel}.py", f"src/{rel}/__init__.py"):
        if cand in modules:
            return cand
    return None


def _abs_dotted(importer: str, level: int, module: str | None) -> str:
    """Resolve a relative import (from .x / from ..y) to an absolute dotted name."""
    parts = importer[len("src/"):-len(".py")].split("/")  # werkzeug/routing/map
    pkg_parts = parts[:-1]                                  # the containing package: werkzeug/routing
    base = pkg_parts[: len(pkg_parts) - (level - 1)] if level >= 1 else pkg_parts
    return ".".join([*base, *(module.split(".") if module else [])])


def _imports(importer: str, src: str, modules: set[str]) -> set[str]:
    out: set[str] = set()
    try:
        tree = ast.parse(src)
    except SyntaxError:
        return out
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom):
            dotted = _abs_dotted(importer, node.level, node.module) if node.level else (node.module or "")
            for cand in (dotted, *(f"{dotted}.{a.name}" for a in node.names)):
                p = _module_to_path(cand, modules)
                if p and p != importer:
                    out.add(p)
        elif isinstance(node, ast.Import):
            for a in node.names:
                p = _module_to_path(a.name, modules)
                if p and p != importer:
                    out.add(p)
    return out


def _positions(modules: list[str]) -> dict[str, dict]:
    """Deterministic shelf-packed layout: each package is an internally-gridded box, boxes are
    shelf-packed row-major over sorted(packages) so the bounding box stays compact (~16:9) and fills
    the pane on fit. No randomness — pixel-identical every run (the visual baseline depends on it)."""
    by_pkg: dict[str, list[str]] = {}
    for m in modules:
        by_pkg.setdefault(_package(m), []).append(m)

    CELL = 150.0   # per-module grid pitch inside a box
    GAP = 90.0     # gutter between package boxes
    # Wrap aggressively so the bounding box is PORTRAIT (taller than wide) — the MAP pane is tall/narrow
    # (basis-34% of the cockpit), so a portrait graph fills it on fit instead of floating small up top.
    MAXW = 1150.0  # wrap a shelf once it exceeds this width

    pos: dict[str, dict] = {}
    cursor_x = 0.0  # left edge of the next box on the current shelf
    shelf_y = 0.0   # top edge of the current shelf
    shelf_h = 0.0   # tallest box height seen on the current shelf
    for pkg in sorted(by_pkg):
        mods = sorted(by_pkg[pkg])
        cols = max(1, math.ceil(math.sqrt(len(mods))))
        rows = math.ceil(len(mods) / cols)
        box_w = cols * CELL
        box_h = rows * CELL
        # Wrap to a new shelf when this box would overflow MAXW (but never wrap the first box).
        if cursor_x > 0.0 and cursor_x + box_w > MAXW:
            shelf_y += shelf_h + GAP
            cursor_x = 0.0
            shelf_h = 0.0
        for j, m in enumerate(mods):
            r, c = divmod(j, cols)
            # Centered cells: a module sits at the center of its CELL within the box.
            x = cursor_x + (c + 0.5) * CELL
            y = shelf_y + (r + 0.5) * CELL
            pos[m] = {"x": round(x, 1), "y": round(y, 1)}
        cursor_x += box_w + GAP
        shelf_h = max(shelf_h, box_h)
    return pos


def main() -> int:
    data = json.loads((FIX / "werkzeug_sources.json").read_text(encoding="utf-8"))
    files: dict[str, str] = data["files"]
    paths = sorted(files)
    mod_set = set(paths)

    modules = {
        p: {"package": _package(p), "symbols": len(gate.index_symbols(files[p])),
            "loc": files[p].count("\n") + 1, "kind": _kind(files[p])}
        for p in paths
    }
    edges = sorted({(p, t) for p in paths for t in _imports(p, files[p], mod_set)})
    positions = _positions(paths)
    packages = sorted({m["package"] for m in modules.values()})

    out = {
        "repo": data.get("repo"), "pinned_sha": data.get("pinned_sha"),
        "packages": packages,
        "modules": modules,
        "import_edges": [list(e) for e in edges],
        "positions": positions,
    }
    (FIX / "werkzeug_skeleton.json").write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")
    print(f"skeleton: {len(modules)} modules, {len(packages)} packages, {len(edges)} import edges")
    print(f"  packages: {', '.join(packages)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
