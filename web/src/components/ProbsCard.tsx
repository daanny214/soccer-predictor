"use client";

import type { Fixture, Probs } from "@/lib/types";
import { fairOdds, pct } from "@/lib/format";
import { liveKey } from "@/lib/live";
import { liveProbs, parseMinute } from "@/lib/liveModel";
import { ProbBar } from "./ProbBar";
import { useLiveMatches } from "./LiveProvider";

/** The 1X2 card. Pre-match it shows the model's numbers; while the match
 * is being played it re-prices win/draw/loss from the live score and the
 * clock, updating with every poll. */
export function ProbsCard({ fixture: f }: { fixture: Fixture }) {
  const matches = useLiveMatches();
  const m = f.result ? undefined : matches.get(liveKey(f.home, f.away));
  const isLive = m?.state === "in";

  let probs: Probs = f.probs;
  let minute = 0;
  if (isLive && m) {
    minute = parseMinute(m.clock);
    probs = liveProbs(f.lambdas, m.homeScore, m.awayScore, minute);
  }

  const dc = {
    home_draw: probs.home + probs.draw,
    home_away: probs.home + probs.away,
    draw_away: probs.draw + probs.away,
  };

  return (
    <section className="mb-8 rounded-xl border border-line bg-panel p-5">
      {isLive && m && (
        <div className="mb-5 flex flex-wrap items-center justify-between gap-2">
          <span className="num inline-flex items-center gap-2 rounded-full border border-pitch/40 bg-pitch/10 px-3 py-1 text-[12.5px] font-bold text-pitch">
            <span className="relative flex h-1.5 w-1.5">
              <span className="absolute inline-flex h-full w-full animate-ping rounded-full bg-pitch opacity-75" />
              <span className="relative inline-flex h-1.5 w-1.5 rounded-full bg-pitch" />
            </span>
            LIVE {m.homeScore}–{m.awayScore} · {m.clock}
          </span>
          <span className="text-[11px] text-dim">
            re-priced from the current score · ignores cards and momentum
          </span>
        </div>
      )}

      <div className="mb-4 grid grid-cols-3 text-center">
        {(
          [
            [f.home, probs.home, "text-pitch"],
            ["Draw", probs.draw, "text-mut"],
            [f.away, probs.away, "text-away"],
          ] as const
        ).map(([name, p, cls]) => (
          <div key={name}>
            <div className={`num text-2xl font-bold sm:text-3xl ${cls}`}>
              {pct(p)}
            </div>
            <div className="mt-1 truncate px-1 text-[12px] text-mut">
              {name}
            </div>
            <div className="num text-[10.5px] text-dim">
              fair odds {fairOdds(p)}
            </div>
          </div>
        ))}
      </div>
      <ProbBar probs={probs} />

      {isLive && (
        <p className="num mt-3 text-center text-[11px] text-dim">
          pre-match: {f.home} {pct(f.probs.home)} · draw {pct(f.probs.draw)} ·{" "}
          {f.away} {pct(f.probs.away)}
        </p>
      )}

      {/* double chance */}
      <div className="mt-5 grid grid-cols-3 gap-2.5">
        {(
          [
            [`${f.home} or draw`, "1X", dc.home_draw],
            ["Either team wins", "12", dc.home_away],
            [`Draw or ${f.away}`, "X2", dc.draw_away],
          ] as const
        ).map(([label, code, p]) => (
          <div
            key={code}
            className="rounded-lg border border-line bg-panel2 px-3 py-2.5 text-center"
          >
            <div className="num text-[15px] font-bold">{pct(p)}</div>
            <div className="mt-0.5 truncate text-[11px] text-mut">{label}</div>
            <div className="label text-[9px]! text-dim!">{code}</div>
          </div>
        ))}
      </div>
    </section>
  );
}
