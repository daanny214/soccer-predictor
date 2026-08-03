import Link from "next/link";
import { ArrowRight, FlaskConical, ShieldAlert, Trophy } from "lucide-react";
import { requireLeagueData } from "@/lib/data";
import { LEAGUES, leagueFlag } from "@/lib/leagues";
import { pct1 } from "@/lib/format";
import { TeamBadge } from "@/components/TeamBadge";

export default function Home() {
  const leagues = LEAGUES.map((l) => {
    const d = requireLeagueData(l.slug);
    return { ...l, favourite: d.titleRace[0], data: d };
  });

  const totalTeams = leagues.reduce((n, l) => n + l.data.ratings.length, 0);
  const totalMatches = leagues.reduce((n, l) => n + l.data.fixtures.length, 0);

  return (
    <div>
      {/* hero */}
      <section className="pitchlines -mx-4 border-b border-line px-4 py-16 sm:-mx-6 sm:px-6 sm:py-20">
        <div className="mx-auto max-w-6xl">
          <p className="label mb-4">
            {leagues.length} leagues · {totalTeams} clubs ·{" "}
            {totalMatches.toLocaleString()} matches predicted
          </p>
          <h1 className="max-w-3xl text-4xl font-extrabold leading-[1.05] tracking-tight sm:text-6xl">
            Pick a league. Get{" "}
            <span className="text-pitch">honest probabilities</span> for every
            match in it.
          </h1>
          <p className="mt-5 max-w-xl text-[15px] leading-relaxed text-mut">
            No sure odds. No guaranteed tips. Calibrated forecasts for Europe&apos;s
            top divisions, built from 20 years of results and thousands of
            simulated seasons — each with its own published track record.
          </p>
        </div>
      </section>

      {/* the picker */}
      <section className="py-14">
        <div className="mb-6">
          <p className="label mb-1.5">Choose your league</p>
          <h2 className="flex items-center gap-2.5 text-2xl font-extrabold tracking-tight">
            <Trophy size={22} className="text-gold" />
            Europe&apos;s top divisions
          </h2>
        </div>

        <ul className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          {leagues.map((l) => (
            <li key={l.slug}>
              <Link
                href={`/${l.slug}`}
                className="group flex h-full flex-col rounded-xl border border-line bg-panel p-4 transition-colors hover:border-pitch/40 hover:bg-panel2"
              >
                <div className="flex items-start justify-between gap-2">
                  <div className="min-w-0">
                    <div className="flex items-center gap-2">
                      <span className="text-[18px]" aria-hidden="true">
                        {leagueFlag(l.country)}
                      </span>
                      <span className="truncate text-[15px] font-bold">
                        {l.name}
                      </span>
                    </div>
                    <p className="mt-0.5 text-[12px] text-dim">{l.country}</p>
                  </div>
                  <ArrowRight
                    size={15}
                    className="mt-1 shrink-0 text-dim transition-transform group-hover:translate-x-0.5 group-hover:text-pitch"
                  />
                </div>

                <div className="mt-4 border-t border-line pt-3">
                  <p className="label mb-2">Title favourite</p>
                  <div className="flex items-center gap-2">
                    <TeamBadge team={l.favourite.team} size="sm" />
                    <span className="min-w-0 flex-1 truncate text-[13px] font-semibold">
                      {l.favourite.team}
                    </span>
                    <span className="num text-[12.5px] font-semibold text-gold">
                      {pct1(l.favourite.win_title)}
                    </span>
                  </div>
                </div>

                <p className="num mt-3 text-[11.5px] text-dim">
                  {l.data.ratings.length} teams ·{" "}
                  {l.data.fixtures.length} matches
                </p>
              </Link>
            </li>
          ))}
        </ul>
      </section>

      {/* trust strip */}
      <section className="grid gap-4 py-4 pb-14 md:grid-cols-2">
        <Link
          href="/how-it-works"
          className="group rounded-xl border border-line bg-panel p-5 transition-colors hover:border-line2"
        >
          <FlaskConical size={18} className="mb-3 text-away" />
          <h3 className="mb-1.5 text-[15px] font-bold">Open method</h3>
          <p className="text-[13px] leading-relaxed text-mut">
            Elo ratings, a Poisson goals model and simulated seasons —
            benchmarked against a machine-learning model and the bookmaker. The
            whole approach in plain English, nothing hidden.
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
