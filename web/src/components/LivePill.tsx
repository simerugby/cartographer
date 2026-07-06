// Proof of a real-time call: this answer came from a live Gemini call, not a cached/pre-baked one.
export function LivePill() {
  return (
    <span
      data-testid="live-pill"
      className="mono inline-flex items-center gap-1 rounded-xs border border-verified/40 bg-verified/14 px-1.5 py-0.5 text-[11px] leading-4 font-medium text-verified"
    >
      <span className="size-1.5 shrink-0 animate-pulse rounded-full bg-verified" aria-hidden />
      LIVE · Gemini 2.5
    </span>
  );
}
