import type { Metadata } from "next";
import Link from "next/link";
import { GitFork, Table2, Trophy } from "lucide-react";
import { cupRace, data, GROUP_NAMES } from "@/lib/data";
import { pct1, slugify } from "@/lib/format";
import { TeamBadge } from "@/components/TeamBadge";
import { Bracket } from "@/components/Bracket";

export const metadata: Metadata = {
  title: "Tournament forecast",
  description:
    "Every team's chance of winning the 2026 World Cup, advancing from their group and reaching each knockout round — from 50,000 Monte Carlo simulations.",
};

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

export default function ForecastPage() {
  return (
    <div className="py-12">
      <p className="label mb-1.5">
        {data.tournament.simulations.toLocaleString()} simulated tournaments
      </p>
      <h1 className="mb-2 text-3xl font-extrabold tracking-tight">
        Tournament forecast
      </h1>
      <p className="mb-10 max-w-xl text-[14px] text-mut">
        How far each of the 48 teams goes, on average, when the whole
        tournament is simulated {data.tournament.simulations.toLocaleString()}{" "}
        times. Updated after every match day.
      </p>

      {/* bracket */}
      <section className="mb-14">
        <h2 className="mb-1 flex items-center gap-2.5 text-xl font-extrabold tracking-tight">
          <GitFork size={19} className="text-pitch" />
          The road to the final
        </h2>
        <p className="mb-5 text-[12.5px] text-dim">
          Named teams are the current most likely slot occupants with their
          chance of winning the group — the bracket fills in as the groups
          finish.
        </p>
        <Bracket />
      </section>

      {/* advancement table */}
      <section className="mb-14">
        <h2 className="mb-5 flex items-center gap-2.5 text-xl font-extrabold tracking-tight">
          <Trophy size={19} className="text-gold" />
          Advancement probabilities
        </h2>
        <div className="overflow-x-auto rounded-xl border border-line">
          <table className="w-full min-w-[760px] border-collapse bg-panel text-left">
            <thead>
              <tr className="border-b border-line text-[10.5px] uppercase tracking-[0.12em] text-dim">
                <th className="px-3 py-2.5 font-semibold">#</th>
                <th className="px-2 py-2.5 font-semibold">Team</th>
                <th className="px-2 py-2.5 text-center font-semibold">Grp</th>
                <th className="px-2 py-2.5 text-right font-semibold">
                  Win group
                </th>
                <th className="px-2 py-2.5 text-right font-semibold">
                  Last 32
                </th>
                <th className="px-2 py-2.5 text-right font-semibold">
                  Last 16
                </th>
                <th className="px-2 py-2.5 text-right font-semibold">QF</th>
                <th className="px-2 py-2.5 text-right font-semibold">SF</th>
                <th className="px-2 py-2.5 text-right font-semibold">Final</th>
                <th className="px-2 py-2.5 text-right font-semibold">
                  Win cup
                </th>
              </tr>
            </thead>
            <tbody>
              {cupRace.map((t, i) => (
                <tr
                  key={t.team}
                  className="border-b border-line last:border-0 hover:bg-panel2"
                >
                  <td className="num px-3 py-2 text-[12px] text-dim">
                    {i + 1}
                  </td>
                  <td className="px-2 py-2">
                    <Link
                      href={`/team/${slugify(t.team)}`}
                      className="flex items-center gap-2 font-semibold hover:text-pitch"
                    >
                      <TeamBadge team={t.team} size="sm" />
                      <span className="text-[13px]">{t.team}</span>
                    </Link>
                  </td>
                  <td className="px-2 py-2 text-center">
                    <Link
                      href={`/group/${data.ratings.find((r) => r.team === t.team)?.group}`}
                      className="num text-[12px] text-mut hover:text-ink"
                    >
                      {data.ratings.find((r) => r.team === t.team)?.group}
                    </Link>
                  </td>
                  <Heat p={t.win_group} />
                  <Heat p={t.advance} />
                  <Heat p={t.reach_r16} />
                  <Heat p={t.reach_qf} />
                  <Heat p={t.reach_sf} />
                  <Heat p={t.reach_final} />
                  <Heat p={t.win_cup} />
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>

      {/* groups */}
      <section>
        <h2 className="mb-5 flex items-center gap-2.5 text-xl font-extrabold tracking-tight">
          <Table2 size={19} className="text-away" />
          Predicted group tables
        </h2>
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {data.tournament.groups.map((g) => (
            <Link
              key={g.group}
              href={`/group/${g.group}`}
              className="rounded-xl border border-line bg-panel p-4 transition-colors hover:border-line2"
            >
              <div className="mb-3 flex items-baseline justify-between">
                <span className="text-[15px] font-extrabold">
                  Group {g.group}
                </span>
                <span className="label !text-[9.5px]">exp. points</span>
              </div>
              <ol className="space-y-2">
                {g.expected_table.map((row, i) => (
                  <li
                    key={row.team}
                    className="flex items-center gap-2.5 text-[13px]"
                  >
                    <span className="num w-3 text-dim">{i + 1}</span>
                    <TeamBadge team={row.team} size="sm" />
                    <span
                      className={`flex-1 truncate ${i < 2 ? "font-semibold" : "text-mut"}`}
                    >
                      {row.team}
                    </span>
                    <span className="num text-[12.5px] text-mut">
                      {row.exp_points.toFixed(1)}
                    </span>
                  </li>
                ))}
              </ol>
            </Link>
          ))}
        </div>
      </section>
    </div>
  );
}
