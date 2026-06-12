"use client";

import { useState } from "react";
import { ChevronDown, ChevronUp, Goal } from "lucide-react";
import type { Fixture } from "@/lib/types";
import { fairOdds, fifaCode, pct } from "@/lib/format";
import { liveKey } from "@/lib/live";
import { liveMarkets, parseMinute } from "@/lib/liveModel";
import { useLiveMatches } from "./LiveProvider";

function Row({ label, p }: { label: string; p: number }) {
  return (
    <div className="flex flex-col gap-1.5 sm:flex-row sm:items-center sm:gap-3">
      {/* on phones the label gets its own line with the numbers, and the
          bar takes the full width below — nothing fights for space */}
      <dt className="flex items-baseline justify-between text-[13.5px] text-mut sm:block sm:w-44 sm:shrink-0">
        <span className="truncate">{label}</span>
        <span className="num ml-3 shrink-0 text-[12px] sm:hidden">
          <span className="font-semibold text-ink">{pct(p)}</span>
          <span className="ml-1.5 text-dim">{fairOdds(p)}</span>
        </span>
      </dt>
      <dd className="flex flex-1 items-center gap-3">
        <span className="h-2 flex-1 overflow-hidden rounded-full bg-panel2">
          <span
            className="block h-full rounded-full bg-away"
            style={{ width: `${p * 100}%` }}
          />
        </span>
        <span className="num hidden w-11 shrink-0 text-right text-[13px] font-semibold sm:block">
          {pct(p)}
        </span>
        <span className="num hidden w-11 shrink-0 text-right text-[11px] text-dim sm:block">
          {fairOdds(p)}
        </span>
      </dd>
    </div>
  );
}

function GroupLabel({ children }: { children: React.ReactNode }) {
  return <div className="label pt-2 pb-0.5">{children}</div>;
}

/** Headline goals markets with an expander revealing the full book.
 * While the match is live, every number re-prices from score + clock. */
export function MarketsPanel({ fixture: f }: { fixture: Fixture }) {
  const [open, setOpen] = useState(false);
  const h = fifaCode(f.home);
  const a = fifaCode(f.away);

  const matches = useLiveMatches();
  const m = f.result ? undefined : matches.get(liveKey(f.home, f.away));
  const live =
    m?.state === "in"
      ? liveMarkets(f.lambdas, m.homeScore, m.awayScore, parseMinute(m.clock))
      : undefined;
  const book = live ?? f;

  return (
    <section className="rounded-xl border border-line bg-panel p-5">
      <div className="mb-4 flex items-baseline justify-between gap-2">
        <h2 className="flex items-center gap-2 text-[13px] font-bold uppercase tracking-[0.12em] text-mut">
          <Goal size={15} className="text-pitch" /> Goals &amp; markets
          {live && (
            <span className="num rounded-full border border-pitch/40 bg-pitch/10 px-2 py-0.5 text-[10px] font-bold normal-case tracking-normal text-pitch">
              LIVE
            </span>
          )}
        </h2>
        <span className="num text-[10px] text-dim">% · fair odds</span>
      </div>

      <dl className="space-y-3.5">
        <Row label="Over 1.5 goals" p={book.goals.over15} />
        <Row label="Over 2.5 goals" p={book.goals.over25} />
        <Row label="Under 2.5 goals" p={book.goals.under25} />
        <Row label="Both teams to score" p={book.goals.btts} />

        {open && (
          <>
            <GroupLabel>Goal lines</GroupLabel>
            <Row label="Over 0.5 goals" p={book.goals.over05} />
            <Row label="Over 3.5 goals" p={book.goals.over35} />

            <GroupLabel>Team goals</GroupLabel>
            <Row label={`${h} over 0.5`} p={book.team_goals.home_over05} />
            <Row label={`${h} over 1.5`} p={book.team_goals.home_over15} />
            <Row label={`${a} over 0.5`} p={book.team_goals.away_over05} />
            <Row label={`${a} over 1.5`} p={book.team_goals.away_over15} />

            <GroupLabel>Result specials</GroupLabel>
            <Row label={`Draw no bet · ${h}`} p={book.draw_no_bet.home} />
            <Row label={`Draw no bet · ${a}`} p={book.draw_no_bet.away} />
            <Row label={`${h} wins by 2+`} p={book.handicap.home_minus15} />
            <Row label={`${a} wins by 2+`} p={book.handicap.away_minus15} />
            <Row label={`${h} win to nil`} p={book.win_to_nil.home} />
            <Row label={`${a} win to nil`} p={book.win_to_nil.away} />
            <Row label={`${h} clean sheet`} p={book.clean_sheet.home} />
            <Row label={`${a} clean sheet`} p={book.clean_sheet.away} />

            <GroupLabel>Exact total goals</GroupLabel>
            <div className="grid grid-cols-6 gap-1.5">
              {book.total_goals_dist.map((p, k) => (
                <div
                  key={k}
                  className="rounded-lg border border-line bg-panel2 py-2 text-center"
                >
                  <div className="num text-[12.5px] font-semibold">
                    {pct(p)}
                  </div>
                  <div className="num text-[10px] text-dim">
                    {k === 5 ? "5+" : k}
                  </div>
                </div>
              ))}
            </div>
          </>
        )}
      </dl>

      <button
        type="button"
        onClick={() => setOpen(!open)}
        className="mt-4 flex w-full items-center justify-center gap-1.5 rounded-lg border border-line2 py-2 text-[12.5px] font-semibold text-mut transition-colors hover:bg-panel2 hover:text-ink"
      >
        {open ? (
          <>
            <ChevronUp size={14} /> Show fewer markets
          </>
        ) : (
          <>
            <ChevronDown size={14} /> Show 17 more markets
          </>
        )}
      </button>
    </section>
  );
}
