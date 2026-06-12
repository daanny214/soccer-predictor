import { Fragment } from "react";
import { fifaCode } from "@/lib/format";

/** The signature visual: every scoreline 0-0 → 5-5 as a heat-shaded grid.
 * Rows = home goals, columns = away goals. */
export function ScoreGrid({
  grid,
  home,
  away,
}: {
  grid: number[][];
  home: string;
  away: string;
}) {
  const max = Math.max(...grid.flat()) || 1;
  return (
    <div>
      <div className="num mb-1.5 flex items-baseline justify-between text-[10px] text-dim">
        <span>
          rows <span className="text-mut">{fifaCode(home)}</span> · columns{" "}
          <span className="text-mut">{fifaCode(away)}</span>
        </span>
        <span>% chance of exact score</span>
      </div>
      <div className="grid grid-cols-7 gap-1">
        <span />
        {grid[0].map((_, a) => (
          <span
            key={`h${a}`}
            className="num pb-0.5 text-center text-[10px] text-dim"
          >
            {a}
          </span>
        ))}
        {grid.map((row, h) => (
          <Fragment key={h}>
            <span className="num flex items-center justify-center text-[10px] text-dim">
              {h}
            </span>
            {row.map((p, a) => {
              const isDiag = h === a;
              const isTop = p === max;
              return (
                <span
                  key={`${h}-${a}`}
                  title={`${h}-${a}: ${(p * 100).toFixed(1)}%`}
                  className={`num relative flex aspect-square items-center justify-center rounded-md text-[10.5px] ${
                    isTop
                      ? "font-bold text-[#04130c] ring-1 ring-pitch"
                      : p / max > 0.25
                        ? "text-ink"
                        : "text-dim"
                  } ${isDiag && !isTop ? "ring-1 ring-line2/60" : ""}`}
                  style={{
                    backgroundColor: `color-mix(in srgb, var(--color-pitch) ${
                      Math.round((p / max) * 88)
                    }%, var(--color-panel2))`,
                  }}
                >
                  {(p * 100).toFixed(p >= 0.095 ? 0 : 1)}
                </span>
              );
            })}
          </Fragment>
        ))}
      </div>
    </div>
  );
}
