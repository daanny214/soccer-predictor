import type { Metadata } from "next";
import { notFound } from "next/navigation";
import { Hexagon, TrendingUp } from "lucide-react";
import {
  data,
  fixturesForTeam,
  getForecast,
  getRating,
  teamFromSlug,
  LEAGUE_NAME,
} from "@/lib/data";
import { pct1, slugify } from "@/lib/format";
import type { SeasonForecast } from "@/lib/types";
import { TeamBadge } from "@/components/TeamBadge";
import { FormDots } from "@/components/FormDots";
import { FixtureCard } from "@/components/FixtureCard";

export function generateStaticParams() {
  return data.ratings.map((r) => ({ slug: slugify(r.team) }));
}

export async function generateMetadata({
  params,
}: {
  params: Promise<{ slug: string }>;
}): Promise<Metadata> {
  const { slug } = await params;
  const team = teamFromSlug(slug);
  if (!team) return {};
  const f = getForecast(team);
  return {
    title: `${team} — ${LEAGUE_NAME} forecast`,
    description: `${team}'s ${LEAGUE_NAME} outlook: ${pct1(f?.win_title ?? 0)} to win the title, ${pct1(f?.top4 ?? 0)} to finish top four. Elo rating, form and every fixture predicted.`,
  };
}

const OUTCOMES: { key: keyof SeasonForecast; label: string }[] = [
  { key: "win_title", label: "Win the title" },
  { key: "top4", label: "Finish top four" },
  { key: "top6", label: "Finish top six" },
  { key: "relegation", label: "Get relegated" },
];

export default async function TeamPage({
  params,
}: {
  params: Promise<{ slug: string }>;
}) {
  const { slug } = await params;
  const team = teamFromSlug(slug);
  if (!team) notFound();

  const rating = getRating(team)!;
  const forecast = getForecast(team)!;
  const fixtures = fixturesForTeam(team);

  return (
    <div className="py-12">
      {/* header */}
      <div className="mb-10 flex flex-wrap items-center gap-5">
        <TeamBadge team={team} size="lg" />
        <div className="min-w-0">
          <h1 className="text-3xl font-extrabold tracking-tight sm:text-4xl">
            {team}
          </h1>
          <div className="mt-1.5 flex flex-wrap items-center gap-x-4 gap-y-1.5 text-[13px] text-mut">
            <span className="num flex items-center gap-1.5">
              <Hexagon size={13} className="text-pitch" />
              Elo {rating.elo} · #{rating.rank} of {data.ratings.length}
            </span>
            <FormDots form={rating.form} />
          </div>
        </div>
      </div>

      {/* season outlook */}
      <section className="mb-12 rounded-xl border border-line bg-panel p-5">
        <h2 className="mb-5 flex items-center gap-2 text-[13px] font-bold uppercase tracking-[0.12em] text-mut">
          <TrendingUp size={15} className="text-pitch" />
          Season outlook
        </h2>
        <dl className="space-y-3">
          {OUTCOMES.map(({ key, label }) => {
            const p = forecast[key] as number;
            const isReleg = key === "relegation";
            return (
              <div key={key} className="flex items-center gap-3">
                <dt className="w-36 shrink-0 text-[13px] text-mut sm:w-44">
                  {label}
                </dt>
                <dd className="flex flex-1 items-center gap-3">
                  <span className="h-2.25 flex-1 overflow-hidden rounded-full bg-panel2">
                    <span
                      className={`block h-full rounded-full ${
                        key === "win_title"
                          ? "bg-gold"
                          : isReleg
                            ? "bg-away"
                            : "bg-pitch"
                      }`}
                      style={{ width: `${Math.max(p * 100, 0.5)}%` }}
                    />
                  </span>
                  <span className="num w-14 text-right text-[13px] font-semibold">
                    {pct1(p)}
                  </span>
                </dd>
              </div>
            );
          })}
        </dl>
      </section>

      {/* fixtures */}
      <h2 className="mb-4 text-xl font-extrabold tracking-tight">
        {team} fixtures
      </h2>
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
        {fixtures.map((f) => (
          <FixtureCard key={f.id} fixture={f} />
        ))}
      </div>
    </div>
  );
}
