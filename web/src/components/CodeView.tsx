import { python } from "@codemirror/lang-python";
import { EditorState, RangeSet, StateEffect, StateField } from "@codemirror/state";
import {
  Decoration,
  type DecorationSet,
  EditorView,
  GutterMarker,
  gutterLineClass,
  lineNumbers,
} from "@codemirror/view";
import { useEffect, useRef } from "react";

// Citation-jump (GATE A): highlight the cited line range (teal wash + left bar) + scrollIntoView center.
const setHL = StateEffect.define<{ from: number; to: number } | null>();

// Walk the cited [from,to] byte range and yield one decoration per covered line.
function citedLines<T>(doc: EditorState["doc"], from: number, to: number, make: (lineFrom: number) => T): T[] {
  const out: T[] = [];
  let pos = from;
  while (pos <= to) {
    const line = doc.lineAt(pos);
    out.push(make(line.from));
    if (line.to + 1 > to) break;
    pos = line.to + 1;
  }
  return out;
}

const hlField = StateField.define<DecorationSet>({
  create: () => Decoration.none,
  update(deco, tr) {
    deco = deco.map(tr.changes);
    for (const e of tr.effects) {
      if (e.is(setHL)) {
        if (!e.value) return Decoration.none;
        const lines = citedLines(tr.state.doc, e.value.from, e.value.to, (f) =>
          Decoration.line({ class: "cm-cited" }).range(f),
        );
        return Decoration.set(lines);
      }
    }
    return deco;
  },
  provide: (f) => EditorView.decorations.from(f),
});

// A teal gutter highlight that mirrors hlField: the cited line numbers get the cm-cited-gutter class.
const citedGutterMarker = new (class extends GutterMarker {
  override elementClass = "cm-cited-gutter";
})();
const gutterHL = StateField.define<RangeSet<GutterMarker>>({
  create: () => RangeSet.empty,
  update(set, tr) {
    set = set.map(tr.changes);
    for (const e of tr.effects) {
      if (e.is(setHL)) {
        if (!e.value) return RangeSet.empty;
        const marks = citedLines(tr.state.doc, e.value.from, e.value.to, (f) => citedGutterMarker.range(f));
        return RangeSet.of(marks);
      }
    }
    return set;
  },
  provide: (f) => gutterLineClass.from(f),
});

const theme = EditorView.theme(
  {
    "&": { backgroundColor: "var(--surface-2)", color: "var(--foreground)", height: "100%", fontSize: "13px" },
    ".cm-scroller": { fontFamily: "var(--font-mono)", fontFeatureSettings: '"liga" off, "calt" off', lineHeight: "20px" },
    ".cm-gutters": {
      backgroundColor: "var(--surface-2)",
      color: "var(--text-faint)",
      borderRight: "1px solid var(--border)",
      border: "none",
    },
    ".cm-lineNumbers .cm-gutterElement": { fontFeatureSettings: '"zero" on', padding: "0 8px 0 12px" },
    ".cm-cited": { backgroundColor: "var(--verified-dim)", borderLeft: "2px solid var(--verified)" },
    ".cm-cited-gutter": { color: "var(--verified)", borderLeft: "2px solid var(--verified)" },
    ".cm-activeLine": { backgroundColor: "transparent" },
    ".cm-activeLineGutter": { backgroundColor: "transparent" },
    "&.cm-focused": { outline: "none" },
  },
  { dark: true },
);

export function CodeView({
  source,
  highlight,
  path,
  thread,
}: {
  source: string;
  highlight: { start: number; end: number } | null;
  path?: string | null;
  thread?: { ref: number; url: string } | null;
}) {
  const host = useRef<HTMLDivElement>(null);
  const view = useRef<EditorView | null>(null);

  useEffect(() => {
    if (!host.current) return;
    const v = new EditorView({
      state: EditorState.create({
        doc: source,
        extensions: [
          lineNumbers(),
          python(),
          hlField,
          gutterHL,
          theme,
          EditorView.editable.of(false),
          EditorView.lineWrapping,
        ],
      }),
      parent: host.current,
    });
    view.current = v;
    return () => v.destroy();
  }, [source]);

  useEffect(() => {
    const v = view.current;
    if (!v || !highlight) return;
    const doc = v.state.doc;
    const s = Math.max(1, Math.min(highlight.start, doc.lines));
    const e = Math.max(s, Math.min(highlight.end, doc.lines));
    const from = doc.line(s).from;
    const to = doc.line(e).to;
    v.dispatch({ effects: [setHL.of({ from, to }), EditorView.scrollIntoView(from, { y: "center" })] });
  }, [highlight, source]);

  // file:line header — ellipsize the DIRECTORY only, keep the basename + :start-end intact.
  const slash = path ? path.lastIndexOf("/") : -1;
  const dir = path && slash >= 0 ? path.slice(0, slash + 1) : "";
  const base = path ? path.slice(slash + 1) : "";
  const range = highlight ? `:${highlight.start}-${highlight.end}` : "";

  return (
    <div className="flex h-full min-h-0 flex-col" data-testid="codeview">
      {path && (
        <div className="flex h-7 shrink-0 items-center gap-2 border-b border-border bg-surface-3 px-3 text-[12px]">
          <span className="mono flex min-w-0 items-baseline text-text-dim">
            <span className="truncate text-muted-foreground">{dir}</span>
            <span className="shrink-0 text-foreground">{base}</span>
            <span className="shrink-0 text-verified">{range}</span>
          </span>
          {thread && (
            <a
              href={thread.url}
              target="_blank"
              rel="noreferrer"
              className="mono ml-auto shrink-0 text-info hover:underline"
            >
              PR #{thread.ref}
            </a>
          )}
        </div>
      )}
      <div className="min-h-0 flex-1" ref={host} />
    </div>
  );
}
