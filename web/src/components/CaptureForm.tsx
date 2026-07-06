import { useState } from "react";
import { api, type GapRow } from "../api";

// The knowledge-capture loop, inline. Neutral/surface styling (NOT amber/red) — recording a recovered
// rationale is a calm authoring action, not a verdict. On save it POSTs to /api/capture; on success it
// hands control back via onCaptured() (the parent refetches so the row flips to the teal Recovered state).
export function CaptureForm({ g, onCaptured }: { g: GapRow; onCaptured: () => void }) {
  const [answer, setAnswer] = useState("");
  const [by, setBy] = useState("");
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const save = () => {
    const a = answer.trim();
    if (!a || saving) return;
    setSaving(true);
    setError(null);
    api
      .capture(g.question, a, by.trim() || undefined)
      .then((res) => {
        if (res && res.gap) onCaptured();
        else setError("Couldn’t save — the server rejected the rationale.");
      })
      .catch(() => setError("Couldn’t save — try again."))
      .finally(() => setSaving(false));
  };

  return (
    <div data-testid="capture-form" className="mt-3 rounded-md border border-border bg-surface-2 p-3">
      <h4 className="text-label font-semibold text-foreground">Record the recovered rationale</h4>
      <textarea
        data-testid="capture-input"
        value={answer}
        onChange={(e) => setAnswer(e.target.value)}
        rows={3}
        placeholder="What was the real reason? Write it down so it stops being a bus-factor gap."
        className="mt-2 w-full resize-y rounded-md border border-border-strong bg-surface-3 px-3 py-2 text-code text-foreground placeholder:text-muted-foreground focus:border-verified focus:outline-none focus:ring-2 focus:ring-verified/40"
      />
      <div className="mt-2 flex items-center gap-2">
        <input
          data-testid="capture-name"
          value={by}
          onChange={(e) => setBy(e.target.value)}
          placeholder="your name (optional)"
          className="min-w-0 flex-1 rounded-md border border-border-strong bg-surface-3 px-3 py-2 text-code text-foreground placeholder:text-muted-foreground focus:border-verified focus:outline-none focus:ring-2 focus:ring-verified/40"
        />
        <button
          data-testid="capture-save"
          onClick={save}
          disabled={!answer.trim() || saving}
          className="h-9 shrink-0 rounded-md bg-verified px-4 text-[13px] font-semibold text-verified-foreground hover:brightness-110 disabled:opacity-60"
        >
          {saving ? "Saving…" : "Save"}
        </button>
      </div>
      {error && <p className="mt-2 text-label text-refused">{error}</p>}
    </div>
  );
}
