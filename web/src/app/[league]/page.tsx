import type { Metadata } from "next";
import Link from "next/link";
import {
  ArrowRight,
  CalendarDays,
  FlaskConical,
  LineChart,
  ShieldAlert,
  Trophy,
} from "lucide-react";
import { requireLeagueData } from "@/lib/data";
import { getLeague, leagueFlag } from "@/lib/leagues";
import {
  ESTIMATED_DATE_NOTE,
  fmtDate,
  fmtDateApprox,
  pct1,
  slugify,
} from "@/lib/format";
import { FixtureCard } from "@/components/FixtureCard";
import { TeamBadge } from "@/components/TeamBadge";

export async function generateMetadata({
  params,
}: {
  params: Promise<{ league: string }>;
}): Promise<Metadata> {
  const { league } = await params;
  const l = getLeague(league);
  if (!l) return {};
  return {
    title: `${l.name} predictions`,
    description: `Calibrated win, draw and loss probabilities for every ${l.name} match, plus title, top-four and relegation chances from simulated seasons.`,
  };
}

export default async function LeagueHome({
  params,
}: {
  params: Promise<{ league: string }>;
}) {
  const { league } = await params;
  const d = requireLeagueData(league);

  const race = d.titleRace.slice(0, 10);
  const maxTitle = race[0].win_title;
  const matchday = d.nextMatchday();

  return (
    <div>
      {/* hero */}
      <section className="pitchlines -mx-4 border-b border-line px-4 py-16 sm:-mx-6 sm:px-6 sm:py-20">
        <div className="mx-auto max-w-6xl">
          <p className="label mb-4">
            <Link href="/" className="transition-colors hover:text-mut">
              All leagues
            </Link>{" "}
            · {d.ratings.length} teams · {d.fixtures.length} matches
          </p>
          <h1 className="max-w-3xl text-4xl font-extrabold leading-[1.05] tracking-tight sm:text-6xl">
            <span aria-hidden="true">{leagueFlag(d.league.country)}</span>{" "}
            Honest probabilities for{" "}
            <span className="text-pitch">every {d.name} match</span>.
          </h1>
          <p className="mt-5 max-w-xl text-[15px] leading-relaxed text-mut">
            No sure odds. No guaranteed tips. Just calibrated forecasts from{" "}
            <span className="num text-ink">
              {d.simulations.toLocaleString()}
            </span>{" "}
            season simulations on 20 years of match data — with the model&apos;s
            full track record published for anyone to check.
          </p>
          <div className="mt-8 flex flex-wrap items-center gap-3">
            <Link
              href={`/${d.slug}/forecast`}
              className="inline-flex items-center gap-2 rounded-lg bg-pitch px-4 py-2.5 text-[14px] font-bold text-[#04130c] transition-opacity hover:opacity-90"
            >
              Season forecast
              <ArrowRight size={16} strokeWidth={2.5} />
            </Link>
            <Link
              href={`/${d.slug}/track-record`}
              className="inline-flex items-center gap-2 rounded-lg border border-line2 px-4 py-2.5 text-[14px] font-semibold text-mut transition-colors hover:bg-panel2 hover:text-ink"
            >
              <LineChart size={16} />
              See the track record
            </Link>
          </div>
        </div>
      </section>

      {/* title race */}
      <section className="py-14">
        <div className="mb-6 flex items-end justify-between">
          <div>
            <p className="label mb-1.5">The title race</p>
            <h2 className="flex items-center gap-2.5 text-2xl font-extrabold tracking-tight">
              <Trophy size={22} className="text-gold" />
              Who wins the title?
            </h2>
          </div>
          <Link
            href={`/${d.slug}/forecast`}
            className="flex items-center gap-1 text-[13px] font-semibold text-mut hover:text-ink"
          >
            All {d.ratings.length} teams <ArrowRight size={14} />
          </Link>
        </div>

        <ol className="overflow-hidden rounded-xl border border-line bg-panel">
          {race.map((t, i) => (
            <li key={t.team} className={i > 0 ? "border-t border-line" : ""}>
              <Link
                href={`/${d.slug}/team/${slugify(t.team)}`}
                className="flex items-center gap-2.5 px-4 py-3 transition-colors hover:bg-panel2 sm:gap-4"
              >
                <span className="num w-5 text-right text-[13px] text-dim">
                  {i + 1}
                </span>
                <TeamBadge team={t.team} size="sm" />
                <span className="w-24 shrink-0 truncate text-[13.5px] font-semibold sm:w-56 sm:text-[14px]">
                  {t.team}
                </span>
                <span className="h-2.5 flex-1 overflow-hidden rounded-full bg-panel2">
                  <span
                    className="block h-full rounded-full bg-linear-to-r from-gold/70 to-gold"
                    style={{ width: `${(t.win_title / maxTitle) * 100}%` }}
                  />
                </span>
                <span className="num w-14 text-right text-[13px] font-semibold">
                  {pct1(t.win_title)}
                </span>
              </Link>
            </li>
          ))}
        </ol>
      </section>

      {/* next match day */}
      <section className="py-4">
        <div className="mb-6 flex items-end justify-between">
          <div>
            <p className="label mb-1.5">Match day</p>
            <h2 className="flex items-center gap-2.5 text-2xl font-extrabold tracking-tight">
              <CalendarDays size={22} className="text-pitch" />
              {matchday.fixtures.every((f) => f.date_estimated)
                ? fmtDateApprox(matchday.date)
                : fmtDate(matchday.date)}
            </h2>
            {matchday.fixtures.every((f) => f.date_estimated) && (
              <p className="mt-1 text-[12px] text-dim">{ESTIMATED_DATE_NOTE}</p>
            )}
          </div>
          <Link
            href={`/${d.slug}/fixtures`}
            className="flex items-center gap-1 text-[13px] font-semibold text-mut hover:text-ink"
          >
            All fixtures <ArrowRight size={14} />
          </Link>
        </div>
        <div className="grid gap-4 sm:grid-cols-2">
          {matchday.fixtures.map((f) => (
            <FixtureCard key={f.id} fixture={f} league={d.slug} />
          ))}
        </div>
      </section>

      {/* trust strip */}
      <section className="grid gap-4 py-14 md:grid-cols-3">
        <Link
          href={`/${d.slug}/track-record`}
          className="group rounded-xl border border-line bg-panel p-5 transition-colors hover:border-line2"
        >
          <LineChart size={18} className="mb-3 text-pitch" />
          <h3 className="mb-1.5 text-[15px] font-bold">Proven calibration</h3>
          <p className="text-[13px] leading-relaxed text-mut">
            Validated on{" "}
            <span className="num text-ink">
              {d.holdout.n_matches.toLocaleString()}
            </span>{" "}
            {d.name} matches out-of-sample. When we say 65%, it happens about
            65% of the time — see the curve.
          </p>
        </Link>
        <Link
          href="/how-it-works"
          className="group rounded-xl border border-line bg-panel p-5 transition-colors hover:border-line2"
        >
          <FlaskConical size={18} className="mb-3 text-away" />
          <h3 className="mb-1.5 text-[15px] font-bold">Open method</h3>
          <p className="text-[13px] leading-relaxed text-mut">
            Elo ratings, a Poisson goals model and a simulated season — the
            whole approach explained in plain English, nothing hidden.
          </p>
        </Link>
        <Link
          href="/responsible"
          className="group rounded-xl border border-line bg-panel p-5 transition-colors hover:border-line2"
        >
          <ShieldAlert size={18} className="mb-3 text-gold" />
          <h3 className="mb-1.5 text-[15px] font-bold">
            Estimates, not guarantees
          </h3>
          <p className="text-[13px] leading-relaxed text-mut">
            Probabilities are not promises. A 75% favourite still loses one
            match in four. 18+, play responsibly.
          </p>
        </Link>
      </section>
    </div>
  );
}
