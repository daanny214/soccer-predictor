"use client";

import { useState } from "react";
import { ChevronDown, ChevronUp, Sigma } from "lucide-react";
import type { Fixture } from "@/lib/types";
import { pct1 } from "@/lib/format";
import { liveKey } from "@/lib/live";
import { liveMarkets, parseMinute } from "@/lib/liveModel";
import { ScoreGrid } from "./ScoreGrid";
import { useLiveMatches } from "./LiveProvider";

/** Top scorelines as readable bars (the default view), with the full
 * scoreline heatmap tucked behind an expander. Live matches re-price from
 * the current score — impossible scorelines drop out. */
export function ScorelinesPanel({ fixture: f }: { fixture: Fixture }) {
  const [open, setOpen] = useState(false);

  const matches = useLiveMatches();
  const m = f.result ? undefined : matches.get(liveKey(f.home, f.away));
  const live =
    m?.state === "in"
      ? liveMarkets(f.lambdas, m.homeScore, m.awayScore, parseMinute(m.clock))
      : undefined;
  const scorelines = live?.scorelines ?? f.scorelines;
  const grid = live?.score_grid ?? f.score_grid;
  const maxScoreP = scorelines[0]?.p ?? 1;

  return (
    <section className="rounded-xl border border-line bg-panel p-5">
      <h2 className="mb-4 flex items-center gap-2 text-[13px] font-bold uppercase tracking-[0.12em] text-mut">
        <Sigma size={15} className="text-gold" /> Most likely scorelines
        {live && (
          <span className="num rounded-full border border-pitch/40 bg-pitch/10 px-2 py-0.5 text-[10px] font-bold normal-case tracking-normal text-pitch">
            LIVE
          </span>
        )}
      </h2>
      <ol className="space-y-3">
        {scorelines.map((s) => (
          <li key={s.score} className="flex items-center gap-3">
            <span className="num w-12 shrink-0 text-[14px] font-bold">
              {s.score}
            </span>
            <span className="h-2 flex-1 overflow-hidden rounded-full bg-panel2">
              <span
                className="block h-full rounded-full bg-gold/80"
                style={{ width: `${(s.p / maxScoreP) * 100}%` }}
              />
            </span>
            <span className="num w-12 text-right text-[12.5px] text-mut">
              {pct1(s.p)}
            </span>
          </li>
        ))}
      </ol>

      {open && (
        <div className="mt-5 border-t border-line pt-4">
          <ScoreGrid grid={grid} home={f.home} away={f.away} />
        </div>
      )}

      <button
        type="button"
        onClick={() => setOpen(!open)}
        className="mt-4 flex w-full items-center justify-center gap-1.5 rounded-lg border border-line2 py-2 text-[12.5px] font-semibold text-mut transition-colors hover:bg-panel2 hover:text-ink"
      >
        {open ? (
          <>
            <ChevronUp size={14} /> Hide scoreline map
          </>
        ) : (
          <>
            <ChevronDown size={14} /> View full scoreline map
          </>
        )}
      </button>
    </section>
  );
}
