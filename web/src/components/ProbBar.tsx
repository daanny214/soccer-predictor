import type { Probs } from "@/lib/types";
import { pct } from "@/lib/format";

/** The signature 1X2 visual: a single segmented bar, home / draw / away. */
export function ProbBar({
  probs,
  labels = false,
}: {
  probs: Probs;
  labels?: boolean;
}) {
  const segs = [
    { key: "home", p: probs.home, cls: "bg-pitch" },
    { key: "draw", p: probs.draw, cls: "bg-draw" },
    { key: "away", p: probs.away, cls: "bg-away" },
  ];
  return (
    <div className="w-full">
      <div className="flex h-2 w-full gap-[3px] overflow-hidden rounded-full">
        {segs.map((s) => (
          <div
            key={s.key}
            className={`${s.cls} h-full rounded-full`}
            style={{ width: `${Math.max(s.p * 100, 1.5)}%` }}
          />
        ))}
      </div>
      {labels && (
        <div className="num mt-1.5 flex justify-between text-[11px] text-mut">
          <span>
            <span className="mr-1 inline-block h-1.5 w-1.5 rounded-full bg-pitch align-middle" />
            {pct(probs.home)}
          </span>
          <span className="text-dim">draw {pct(probs.draw)}</span>
          <span>
            {pct(probs.away)}
            <span className="ml-1 inline-block h-1.5 w-1.5 rounded-full bg-away align-middle" />
          </span>
        </div>
      )}
    </div>
  );
}
