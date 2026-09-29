import type { Metadata } from "next";
import Link from "next/link";
import { CalendarDays, ChevronRight } from "lucide-react";
import { requireLeagueData } from "@/lib/data";
import { getLeague } from "@/lib/leagues";
import {
  ESTIMATED_DATE_NOTE,
  fmtDate,
  fmtDateApprox,
  fmtTime,
  pct,
  matchdayLabel,
} from "@/lib/format";
import { TeamBadge } from "@/components/TeamBadge";
import { ProbBar } from "@/components/ProbBar";
import { LiveScore } from "@/components/LiveScore";

export async function generateMetadata({
  params,
}: {
  params: Promise<{ league: string }>;
}): Promise<Metadata> {
  const { league } = await params;
  const l = getLeague(league);
  if (!l) return {};
  return {
    title: `${l.name} fixtures & predictions`,
    description: `Every ${l.name} fixture with modelled win, draw and loss probabilities.`,
  };
}

export default async function FixturesPage({
  params,
}: {
  params: Promise<{ league: string }>;
}) {
  const { league } = await params;
  const d = requireLeagueData(league);
  const days = d.fixturesByDate();

  return (
    <div className="py-12">
      <p className="label mb-1.5">
        <Link href={`/${d.slug}`} className="transition-colors hover:text-mut">
          {d.name}
        </Link>{" "}
        · every fixture, predicted
      </p>
      <h1 className="mb-2 text-3xl font-extrabold tracking-tight">
        Fixtures &amp; predictions
      </h1>
      <p className="mb-10 max-w-xl text-[14px] text-mut">
        Modelled probabilities for all {d.fixtures.length} {d.name} matches.
        Bars show home win, draw and away win chances. Tap a fixture for goals
        markets, scorelines and the reasoning.
      </p>

      <div className="space-y-10">
        {days.map(({ date, fixtures }) => {
          const approx = fixtures.every((f) => f.date_estimated);
          return (
            <section key={date}>
              <h2 className="mb-3 flex items-center gap-2 text-[14px] font-bold text-mut">
                <CalendarDays size={15} className="text-pitch" />
                {approx ? fmtDateApprox(date) : fmtDate(date)}
                {approx && (
                  <span
                    className="font-normal text-dim"
                    title={ESTIMATED_DATE_NOTE}
                  >
                    · date estimated
                  </span>
                )}
              </h2>
              <ol className="overflow-hidden rounded-xl border border-line bg-panel">
                {fixtures.map((f, i) => (
                  <li
                    key={f.id}
                    className={i > 0 ? "border-t border-line" : ""}
                  >
                    <Link
                      href={`/${d.slug}/match/${f.id}`}
                      className="grid grid-cols-[1fr_auto] items-center gap-x-4 gap-y-2 px-4 py-3.5 transition-colors hover:bg-panel2 sm:grid-cols-[6rem_1fr_minmax(8rem,12rem)_1fr_auto]"
                    >
                      <span className="hidden sm:block">
                        <span className="label block">
                          {matchdayLabel(f.matchday)}
                        </span>
                        {!f.date_estimated && fmtTime(f.date) && (
                          <span className="num mt-0.5 block text-[11px] text-dim">
                            {fmtTime(f.date)} WAT
                          </span>
                        )}
                      </span>

                      <span className="flex min-w-0 items-center gap-2 sm:justify-end">
                        <span className="order-2 truncate text-[14px] font-semibold sm:order-1">
                          {f.home}
                        </span>
                        <span className="order-1 sm:order-2">
                          <TeamBadge
                            team={f.home}
                            size="sm"
                            host={!f.neutral}
                          />
                        </span>
                      </span>

                      <span className="col-span-2 row-start-2 sm:col-span-1 sm:row-start-auto">
                        {f.result ? (
                          <span className="num block text-center text-[14px] font-bold">
                            {f.result.home_score}–{f.result.away_score}
                          </span>
                        ) : (
                          <span className="flex justify-center">
                            <LiveScore
                              home={f.home}
                              away={f.away}
                              fallback={
                                <span className="w-full">
                                  <ProbBar probs={f.probs} />
                                </span>
                              }
                            />
                          </span>
                        )}
                      </span>

                      <span className="flex min-w-0 items-center justify-end gap-2 sm:justify-start">
                        <TeamBadge team={f.away} size="sm" />
                        <span className="truncate text-[14px] font-semibold">
                          {f.away}
                        </span>
                      </span>

                      <span className="num hidden items-center gap-2 text-[11.5px] text-dim sm:flex">
                        {pct(f.probs.home)} / {pct(f.probs.draw)} /{" "}
                        {pct(f.probs.away)}
                        <ChevronRight size={14} />
                      </span>
                    </Link>
                  </li>
                ))}
              </ol>
            </section>
          );
        })}
      </div>
    </div>
  );
}
