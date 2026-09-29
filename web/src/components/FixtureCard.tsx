import Link from "next/link";
import { CalendarDays, MapPin } from "lucide-react";
import type { Fixture } from "@/lib/types";
import {
  fmtDateApprox,
  fmtDateShort,
  fmtTime,
  matchdayLabel,
} from "@/lib/format";
import { TeamBadge } from "./TeamBadge";
import { ProbBar } from "./ProbBar";
import { LiveScore } from "./LiveScore";

export function FixtureCard({
  fixture: f,
  league,
}: {
  fixture: Fixture;
  /** League slug — match pages are namespaced per league. */
  league: string;
}) {
  // An estimated date has no real kickoff time either — the engine writes a
  // placeholder, so showing it would invent precision we do not have.
  const time = f.date_estimated ? "" : fmtTime(f.date);
  return (
    <Link
      href={`/${league}/match/${f.id}`}
      className="group block rounded-xl border border-line bg-panel p-4 transition-colors hover:border-line2 hover:bg-panel2"
    >
      <div className="mb-3 flex items-center justify-between text-[11px]">
        <span className="label">{matchdayLabel(f.matchday)}</span>
        {/* league results data carries no stadium names — show the venue
            only when there is one */}
        <span className="num flex items-center gap-1 text-dim">
          {f.venue ? <MapPin size={11} /> : <CalendarDays size={11} />}
          {f.venue && `${f.venue} · `}
          {f.date_estimated ? fmtDateApprox(f.date) : fmtDateShort(f.date)}
          {time && ` · ${time}`}
        </span>
      </div>

      <div className="mb-3 flex items-center justify-between gap-3">
        <div className="flex min-w-0 items-center gap-2.5">
          <TeamBadge team={f.home} host={!f.neutral} />
          <span className="truncate text-[15px] font-semibold">{f.home}</span>
        </div>
        {f.result ? (
          <span className="num shrink-0 text-[15px] font-semibold">
            {f.result.home_score}–{f.result.away_score}
          </span>
        ) : (
          <LiveScore
            home={f.home}
            away={f.away}
            fallback={<span className="label shrink-0 text-dim!">vs</span>}
          />
        )}
        <div className="flex min-w-0 flex-row-reverse items-center gap-2.5">
          <TeamBadge team={f.away} />
          <span className="truncate text-[15px] font-semibold">{f.away}</span>
        </div>
      </div>

      <ProbBar probs={f.probs} labels />
    </Link>
  );
}
