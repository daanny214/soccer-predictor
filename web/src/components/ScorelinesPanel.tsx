"use client";

import { useState } from "react";
import { ChevronDown, ChevronUp, Sigma } from "lucide-react";
import type { Fixture } from "@/lib/types";
import { pct1 } from "@/lib/format";
import { ScoreGrid } from "./ScoreGrid";

/** Top scorelines as readable bars (the default view), with the full
 * scoreline heatmap tucked behind an expander. */
export function ScorelinesPanel({ fixture: f }: { fixture: Fixture }) {
  const [open, setOpen] = useState(false);
  const maxScoreP = f.scorelines[0]?.p ?? 1;

  return (
    <section className="rounded-xl border border-line bg-panel p-5">
      <h2 className="mb-4 flex items-center gap-2 text-[13px] font-bold uppercase tracking-[0.12em] text-mut">
        <Sigma size={15} className="text-gold" /> Most likely scorelines
      </h2>
      <ol className="space-y-3">
        {f.scorelines.map((s) => (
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
          <ScoreGrid grid={f.score_grid} home={f.home} away={f.away} />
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
