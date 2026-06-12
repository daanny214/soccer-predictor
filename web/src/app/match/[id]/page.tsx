import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
import {
  ArrowRight,
  CalendarDays,
  Goal,
  Info,
  MapPin,
  Sigma,
} from "lucide-react";
import { data, getFixture, getForecast, getRating } from "@/lib/data";
import { confidenceLabel, fmtDate, pct, pct1, slugify } from "@/lib/format";
import { TeamBadge } from "@/components/TeamBadge";
import { ProbBar } from "@/components/ProbBar";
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

  const maxScoreP = f.scorelines[0]?.p ?? 1;

  return (
    <div className="py-12">
      {/* header */}
      <div className="mb-2 flex flex-wrap items-center gap-x-4 gap-y-1 text-[12.5px] text-dim">
        <Link href="/fixtures" className="label hover:text-mut">
          Fixtures
        </Link>
        <span>/</span>
        <Link href={`/group/${f.group}`} className="label hover:text-mut">
          Group {f.group}
        </Link>
        <span className="num flex items-center gap-1">
          <CalendarDays size={12} /> {fmtDate(f.date)}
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

      {/* 1X2 */}
      <section className="mb-8 rounded-xl border border-line bg-panel p-5">
        <div className="mb-4 grid grid-cols-3 text-center">
          {(
            [
              [f.home, f.probs.home, "text-pitch"],
              ["Draw", f.probs.draw, "text-mut"],
              [f.away, f.probs.away, "text-away"],
            ] as const
          ).map(([name, p, cls]) => (
            <div key={name}>
              <div className={`num text-2xl font-bold sm:text-3xl ${cls}`}>
                {pct(p)}
              </div>
              <div className="mt-1 truncate px-1 text-[12px] text-mut">
                {name}
              </div>
            </div>
          ))}
        </div>
        <ProbBar probs={f.probs} />

        {/* double chance */}
        <div className="mt-5 grid grid-cols-3 gap-2.5">
          {(
            [
              [`${f.home} or draw`, "1X", f.double_chance.home_draw],
              ["Either team wins", "12", f.double_chance.home_away],
              [`Draw or ${f.away}`, "X2", f.double_chance.draw_away],
            ] as const
          ).map(([label, code, p]) => (
            <div
              key={code}
              className="rounded-lg border border-line bg-panel2 px-3 py-2.5 text-center"
            >
              <div className="num text-[15px] font-bold">{pct(p)}</div>
              <div className="mt-0.5 truncate text-[11px] text-mut">
                {label}
              </div>
              <div className="label text-[9px]! text-dim!">{code}</div>
            </div>
          ))}
        </div>
      </section>

      <div className="mb-8 grid gap-4 md:grid-cols-2">
        {/* goals markets */}
        <section className="rounded-xl border border-line bg-panel p-5">
          <h2 className="mb-4 flex items-center gap-2 text-[13px] font-bold uppercase tracking-[0.12em] text-mut">
            <Goal size={15} className="text-pitch" /> Goals markets
          </h2>
          <dl className="space-y-3.5">
            {(
              [
                ["Over 0.5 goals", f.goals.over05],
                ["Over 1.5 goals", f.goals.over15],
                ["Over 2.5 goals", f.goals.over25],
                ["Over 3.5 goals", f.goals.over35],
                ["Under 2.5 goals", f.goals.under25],
                ["Both teams to score", f.goals.btts],
              ] as const
            ).map(([label, p]) => (
              <div key={label} className="flex items-center gap-3">
                <dt className="w-44 shrink-0 text-[13.5px] text-mut">
                  {label}
                </dt>
                <dd className="flex flex-1 items-center gap-3">
                  <span className="h-2 flex-1 overflow-hidden rounded-full bg-panel2">
                    <span
                      className="block h-full rounded-full bg-away"
                      style={{ width: `${p * 100}%` }}
                    />
                  </span>
                  <span className="num w-11 text-right text-[13px] font-semibold">
                    {pct(p)}
                  </span>
                </dd>
              </div>
            ))}
          </dl>
        </section>

        {/* scorelines */}
        <section className="rounded-xl border border-line bg-panel p-5">
          <h2 className="mb-4 flex items-center gap-2 text-[13px] font-bold uppercase tracking-[0.12em] text-mut">
            <Sigma size={15} className="text-gold" /> Most likely scorelines
          </h2>
          <ol className="space-y-3">
            {f.scorelines.map((s) => (
              <li key={s.score} className="flex items-center gap-3">
                <span className="num w-12 shrink-0 text-[14px] font-bold">
                  {s.score}
                </span>
                <span className="h-2 flex-1 overflow-hidden rounded-full bg-panel2">
                  <span
                    className="block h-full rounded-full bg-gold/80"
                    style={{ width: `${(s.p / maxScoreP) * 100}%` }}
                  />
                </span>
                <span className="num w-12 text-right text-[12.5px] text-mut">
                  {pct1(s.p)}
                </span>
              </li>
            ))}
          </ol>
        </section>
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
