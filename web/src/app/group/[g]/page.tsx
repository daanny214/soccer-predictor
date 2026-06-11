import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
import { fixturesByGroup, getForecast, GROUP_NAMES, groupTeams } from "@/lib/data";
import { pct, slugify } from "@/lib/format";
import { TeamBadge } from "@/components/TeamBadge";
import { FormDots } from "@/components/FormDots";
import { FixtureCard } from "@/components/FixtureCard";

export function generateStaticParams() {
  return GROUP_NAMES.map((g) => ({ g }));
}

export async function generateMetadata({
  params,
}: {
  params: Promise<{ g: string }>;
}): Promise<Metadata> {
  const { g } = await params;
  const teams = groupTeams(g);
  if (!teams.length) return {};
  return {
    title: `Group ${g} predictions`,
    description: `World Cup 2026 Group ${g}: ${teams.map((t) => t.team).join(", ")}. Predicted standings, advancement chances and every fixture.`,
  };
}

export default async function GroupPage({
  params,
}: {
  params: Promise<{ g: string }>;
}) {
  const { g } = await params;
  const teams = groupTeams(g);
  if (!teams.length) notFound();

  const fixtures = fixturesByGroup(g);
  const byExpPoints = teams
    .map((r) => ({
      rating: r,
      forecast: getForecast(r.team)!,
    }))
    .sort((a, b) => b.forecast.win_group - a.forecast.win_group);

  return (
    <div className="py-12">
      <p className="label mb-1.5">World Cup 2026</p>
      <h1 className="mb-8 text-3xl font-extrabold tracking-tight">
        Group {g}
      </h1>

      <section className="mb-12 overflow-x-auto rounded-xl border border-line">
        <table className="w-full min-w-[640px] border-collapse bg-panel text-left">
          <thead>
            <tr className="border-b border-line text-[10.5px] uppercase tracking-[0.12em] text-dim">
              <th className="px-3 py-2.5 font-semibold">Predicted</th>
              <th className="px-2 py-2.5 text-right font-semibold">Elo</th>
              <th className="px-2 py-2.5 text-center font-semibold">Form</th>
              <th className="px-2 py-2.5 text-right font-semibold">
                Win group
              </th>
              <th className="px-2 py-2.5 text-right font-semibold">
                Reach last 32
              </th>
            </tr>
          </thead>
          <tbody>
            {byExpPoints.map(({ rating, forecast }, i) => (
              <tr
                key={rating.team}
                className="border-b border-line last:border-0 hover:bg-panel2"
              >
                <td className="px-3 py-2.5">
                  <Link
                    href={`/team/${slugify(rating.team)}`}
                    className="flex items-center gap-2.5 font-semibold hover:text-pitch"
                  >
                    <span className="num w-3 text-[12px] text-dim">
                      {i + 1}
                    </span>
                    <TeamBadge team={rating.team} size="sm" />
                    <span className="text-[14px]">{rating.team}</span>
                  </Link>
                </td>
                <td className="num px-2 py-2.5 text-right text-[13px] text-mut">
                  {rating.elo}
                </td>
                <td className="px-2 py-2.5 text-center">
                  <FormDots form={rating.form} />
                </td>
                <td className="num px-2 py-2.5 text-right text-[13px] font-semibold">
                  {pct(forecast.win_group)}
                </td>
                <td className="num px-2 py-2.5 text-right text-[13px] font-semibold">
                  {pct(forecast.advance)}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </section>

      <h2 className="mb-4 text-xl font-extrabold tracking-tight">Fixtures</h2>
      <div className="grid gap-4 sm:grid-cols-2">
        {fixtures.map((f) => (
          <FixtureCard key={f.id} fixture={f} />
        ))}
      </div>
    </div>
  );
}
