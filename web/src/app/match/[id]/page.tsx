import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
import { ArrowRight, CalendarDays, Info, MapPin } from "lucide-react";
import { MarketsPanel } from "@/components/MarketsPanel";
import { ScorelinesPanel } from "@/components/ScorelinesPanel";
import { data, getFixture, getForecast, getRating } from "@/lib/data";
import {
  confidenceLabel,
  fmtKickoff,
  pct,
  pct1,
  slugify,
  stageLabel,
} from "@/lib/format";
import { TeamBadge } from "@/components/TeamBadge";
import { ProbsCard } from "@/components/ProbsCard";
import { FormDots } from "@/components/FormDots";
import { ConfidenceChip } from "@/components/ConfidenceChip";
import { LiveScore } from "@/components/LiveScore";

export function generateStaticParams() {
  return data.fixtures.map((f) => ({ id: f.id }));
}

export async function generateMetadata({
  params,
}: {
  params: Promise<{ id: string }>;
}): Promise<Metadata> {
  const { id } = await params;
  const f = getFixture(id);
  if (!f) return {};
  return {
    title: `${f.home} vs ${f.away} prediction — Group ${f.group}`,
    description: `World Cup 2026: ${f.home} vs ${f.away}. Modelled probabilities: ${f.home} ${pct(f.probs.home)}, draw ${pct(f.probs.draw)}, ${f.away} ${pct(f.probs.away)}. ${confidenceLabel(f.confidence)}.`,
  };
}

function TeamPanel({ team }: { team: string }) {
  const rating = getRating(team);
  const forecast = getForecast(team);
  if (!rating || !forecast) return null;
  return (
    <Link
      href={`/team/${slugify(team)}`}
      className="group flex flex-col gap-3 rounded-xl border border-line bg-panel p-4 transition-colors hover:border-line2"
    >
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-2.5">
          <TeamBadge team={team} />
          <div>
            <div className="text-[14.5px] font-bold leading-tight">{team}</div>
            <div className="num text-[11.5px] text-dim">
              Elo {rating.elo} · #{rating.rank} of 48
            </div>
          </div>
        </div>
        <ArrowRight
          size={15}
          className="text-dim transition-transform group-hover:translate-x-0.5"
        />
      </div>
      <div className="flex items-center justify-between">
        <FormDots form={rating.form} />
        <span className="num text-[11.5px] text-mut">
          Win cup {pct1(forecast.win_cup)}
        </span>
      </div>
    </Link>
  );
}

export default async function MatchPage({
  params,
}: {
  params: Promise<{ id: string }>;
}) {
  const { id } = await params;
  const f = getFixture(id);
  if (!f) notFound();

  return (
    <div className="py-12">
      {/* header */}
      <div className="mb-2 flex flex-wrap items-center gap-x-4 gap-y-1 text-[12.5px] text-dim">
        <Link href="/fixtures" className="label hover:text-mut">
          Fixtures
        </Link>
        <span>/</span>
        {f.stage === "group" ? (
          <Link href={`/group/${f.group}`} className="label hover:text-mut">
            {stageLabel(f.stage, f.group)}
          </Link>
        ) : (
          <span className="label">{stageLabel(f.stage)}</span>
        )}
        <span className="num flex items-center gap-1">
          <CalendarDays size={12} /> {fmtKickoff(f.date)}
        </span>
        <span className="num flex items-center gap-1">
          <MapPin size={12} /> {f.venue}
          {!f.neutral && " · home venue"}
        </span>
      </div>

      <h1 className="mb-1 text-3xl font-extrabold tracking-tight sm:text-4xl">
        {f.home} <span className="text-dim">vs</span> {f.away}
      </h1>

      {f.result ? (
        <p className="num mb-2 text-xl font-bold text-pitch">
          Final score {f.result.home_score}–{f.result.away_score}
        </p>
      ) : (
        <div className="mt-2">
          <LiveScore home={f.home} away={f.away} size="lg" />
        </div>
      )}

      <div className="mb-8 mt-3 flex flex-wrap items-center gap-2.5">
        <ConfidenceChip confidence={f.confidence} />
        <span className="flex items-center gap-1.5 rounded-full border border-line2 bg-panel2 px-2.5 py-1 text-[11px] text-mut">
          <Info size={12} />
          {f.rationale}
        </span>
      </div>

      {/* 1X2 — re-prices itself live while the match is played */}
      <ProbsCard fixture={f} />

      <div className="mb-8 grid items-start gap-4 md:grid-cols-2">
        <MarketsPanel fixture={f} />

        <ScorelinesPanel fixture={f} />
      </div>

      {/* teams */}
      <div className="grid gap-4 sm:grid-cols-2">
        <TeamPanel team={f.home} />
        <TeamPanel team={f.away} />
      </div>

      <p className="mt-8 text-[12px] leading-relaxed text-dim">
        Probabilities are model estimates, not guarantees — even strong
        favourites lose. How these numbers are made:{" "}
        <Link href="/how-it-works" className="underline underline-offset-2">
          method
        </Link>{" "}
        ·{" "}
        <Link href="/track-record" className="underline underline-offset-2">
          track record
        </Link>
        . 18+.
      </p>
    </div>
  );
}
