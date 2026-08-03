import type { Metadata } from "next";
import Link from "next/link";
import { Table2, Trophy } from "lucide-react";
import { requireLeagueData } from "@/lib/data";
import { getLeague } from "@/lib/leagues";
import { pct1, slugify } from "@/lib/format";
import { TeamBadge } from "@/components/TeamBadge";

export async function generateMetadata({
  params,
}: {
  params: Promise<{ league: string }>;
}): Promise<Metadata> {
  const { league } = await params;
  const l = getLeague(league);
  if (!l) return {};
  const sims = requireLeagueData(league).simulations.toLocaleString();
  return {
    title: `${l.name} season forecast`,
    description: `Every team's chance of winning ${l.name}, finishing in the European places and being relegated — from ${sims} Monte Carlo season simulations.`,
  };
}

/** Probability cell with heat shading — the table reads at a glance. */
function Heat({ p }: { p: number }) {
  return (
    <td className="relative px-2 py-2 text-right">
      <span
        className="absolute inset-y-1 right-0 left-0 rounded-md bg-pitch"
        style={{ opacity: Math.sqrt(p) * 0.28 }}
        aria-hidden="true"
      />
      <span className="num relative text-[12px]">{pct1(p)}</span>
    </td>
  );
}

export default async function ForecastPage({
  params,
}: {
  params: Promise<{ league: string }>;
}) {
  const { league } = await params;
  const d = requireLeagueData(league);
  const sims = d.simulations.toLocaleString();

  return (
    <div className="py-12">
      <p className="label mb-1.5">
        <Link href={`/${d.slug}`} className="transition-colors hover:text-mut">
          {d.name}
        </Link>{" "}
        · {sims} simulated seasons
      </p>
      <h1 className="mb-2 text-3xl font-extrabold tracking-tight">
        Season forecast
      </h1>
      <p className="mb-10 max-w-xl text-[14px] text-mut">
        Where each team finishes, on average, when the rest of {d.name} is
        simulated {sims} times. Updated after every match day.
      </p>

      {/* outcome probabilities */}
      <section className="mb-14">
        <h2 className="mb-5 flex items-center gap-2.5 text-xl font-extrabold tracking-tight">
          <Trophy size={19} className="text-gold" />
          Title, top four &amp; relegation
        </h2>
        <div className="overflow-x-auto rounded-xl border border-line">
          <table className="w-full min-w-[560px] border-collapse bg-panel text-left">
            <thead>
              <tr className="border-b border-line text-[10.5px] uppercase tracking-[0.12em] text-dim">
                <th className="px-3 py-2.5 font-semibold">#</th>
                <th className="px-2 py-2.5 font-semibold">Team</th>
                <th className="px-2 py-2.5 text-right font-semibold">Title</th>
                <th className="px-2 py-2.5 text-right font-semibold">Top 4</th>
                <th className="px-2 py-2.5 text-right font-semibold">Top 6</th>
                <th className="px-2 py-2.5 text-right font-semibold">Relegation</th>
              </tr>
            </thead>
            <tbody>
              {d.titleRace.map((t, i) => (
                <tr
                  key={t.team}
                  className="border-b border-line last:border-0 hover:bg-panel2"
                >
                  <td className="num px-3 py-2 text-[12px] text-dim">{i + 1}</td>
                  <td className="px-2 py-2">
                    <Link
                      href={`/${d.slug}/team/${slugify(t.team)}`}
                      className="flex items-center gap-2 font-semibold hover:text-pitch"
                    >
                      <TeamBadge team={t.team} size="sm" />
                      <span className="text-[13px]">{t.team}</span>
                    </Link>
                  </td>
                  <Heat p={t.win_title} />
                  <Heat p={t.top4} />
                  <Heat p={t.top6} />
                  <Heat p={t.relegation} />
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>

      {/* projected final table */}
      <section>
        <h2 className="mb-5 flex items-center gap-2.5 text-xl font-extrabold tracking-tight">
          <Table2 size={19} className="text-away" />
          Projected final table
        </h2>
        <div className="overflow-x-auto rounded-xl border border-line">
          <table className="w-full min-w-[420px] border-collapse bg-panel text-left">
            <thead>
              <tr className="border-b border-line text-[10.5px] uppercase tracking-[0.12em] text-dim">
                <th className="px-3 py-2.5 font-semibold">#</th>
                <th className="px-2 py-2.5 font-semibold">Team</th>
                <th className="px-2 py-2.5 text-right font-semibold">
                  Exp. points
                </th>
              </tr>
            </thead>
            <tbody>
              {d.table.map((row, i) => (
                <tr
                  key={row.team}
                  className="border-b border-line last:border-0 hover:bg-panel2"
                >
                  <td className="num px-3 py-2 text-[12px] text-dim">{i + 1}</td>
                  <td className="px-2 py-2">
                    <Link
                      href={`/${d.slug}/team/${slugify(row.team)}`}
                      className="flex items-center gap-2 font-semibold hover:text-pitch"
                    >
                      <TeamBadge team={row.team} size="sm" />
                      <span className="text-[13px]">{row.team}</span>
                    </Link>
                  </td>
                  <td className="num px-2 py-2 text-right text-[13px] font-semibold">
                    {row.exp_points.toFixed(1)}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>
    </div>
  );
}
