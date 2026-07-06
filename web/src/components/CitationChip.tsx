import { CircleCheck, Copy } from "lucide-react";
import { useState } from "react";

// Atomic trust unit: [✓] dir/file.py:line │ PR #n [copy]. Ellipsize the directory only.
export function CitationChip({
  citation,
  thread,
  onJump,
}: {
  citation: string;
  thread?: number | null;
  onJump: () => void;
}) {
  const [copied, setCopied] = useState(false);
  const slash = citation.lastIndexOf("/");
  const dir = slash >= 0 ? citation.slice(0, slash + 1) : "";
  const file = slash >= 0 ? citation.slice(slash + 1) : citation;

  return (
    <span
      data-testid="cite"
      className="inline-flex max-w-full items-center gap-2 rounded-md border border-verified/40 bg-verified/14 px-2 py-0.5 text-code text-verified"
    >
      <button onClick={onJump} className="inline-flex min-w-0 items-center gap-1.5" title="Jump to the cited source">
        <CircleCheck className="size-3 shrink-0" aria-hidden />
        <span className="truncate text-verified/60">{dir}</span>
        <span className="shrink-0 font-medium">{file}</span>
      </button>
      {thread ? (
        <>
          <span className="h-3 w-px shrink-0 bg-verified/30" />
          <span className="shrink-0">PR #{thread}</span>
        </>
      ) : null}
      <button
        onClick={() => {
          navigator.clipboard?.writeText(citation);
          setCopied(true);
          setTimeout(() => setCopied(false), 1500);
        }}
        className="shrink-0 opacity-70 hover:opacity-100"
        title="Copy citation"
        aria-label="Copy citation"
      >
        <Copy className="size-3" aria-hidden />
      </button>
      {copied && <span className="text-label text-verified/80">copied</span>}
    </span>
  );
}
