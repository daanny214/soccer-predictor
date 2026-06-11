import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
import { Hexagon, TrendingUp } from "lucide-react";
import {
  data,
  fixturesForTeam,
  getForecast,
  getRating,
  teamFromSlug,
} from "@/lib/data";
import { pct1, slugify } from "@/lib/format";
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
    title: `${team} — World Cup 2026 forecast`,
    description: `${team}'s World Cup 2026 outlook: ${pct1(f?.win_cup ?? 0)} to win the cup, ${pct1(f?.advance ?? 0)} to reach the knockouts. Elo rating, form and every fixture predicted.`,
  };
}

const STAGES: { key: keyof ReturnType<typeof stageProbs>; label: string }[] = [
  { key: "win_group", label: "Win the group" },
  { key: "advance", label: "Reach last 32" },
  { key: "reach_r16", label: "Reach last 16" },
  { key: "reach_qf", label: "Quarter-final" },
  { key: "reach_sf", label: "Semi-final" },
  { key: "reach_final", label: "Reach the final" },
  { key: "win_cup", label: "Champions" },
];

function stageProbs(f: NonNullable<ReturnType<typeof getForecast>>) {
  return f;
}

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
            <Link
              href={`/group/${rating.group}`}
              className="font-semibold hover:text-ink"
            >
              Group {rating.group}
            </Link>
            <span className="num flex items-center gap-1.5">
              <Hexagon size={13} className="text-pitch" />
              Elo {rating.elo} · #{rating.rank} of 48
            </span>
            <FormDots form={rating.form} />
          </div>
        </div>
      </div>

      {/* outlook funnel */}
      <section className="mb-12 rounded-xl border border-line bg-panel p-5">
        <h2 className="mb-5 flex items-center gap-2 text-[13px] font-bold uppercase tracking-[0.12em] text-mut">
          <TrendingUp size={15} className="text-pitch" />
          Tournament outlook
        </h2>
        <dl className="space-y-3">
          {STAGES.map(({ key, label }) => {
            const p = forecast[key] as number;
            return (
              <div key={key} className="flex items-center gap-3">
                <dt className="w-36 shrink-0 text-[13px] text-mut sm:w-44">
                  {label}
                </dt>
                <dd className="flex flex-1 items-center gap-3">
                  <span className="h-[9px] flex-1 overflow-hidden rounded-full bg-panel2">
                    <span
                      className={`block h-full rounded-full ${
                        key === "win_cup" ? "bg-gold" : "bg-pitch"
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
        Group {rating.group} fixtures
      </h2>
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
        {fixtures.map((f) => (
          <FixtureCard key={f.id} fixture={f} />
        ))}
      </div>
    </div>
  );
}
