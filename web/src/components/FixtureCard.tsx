import Link from "next/link";
import { MapPin } from "lucide-react";
import type { Fixture } from "@/lib/types";
import { fmtDateShort, fmtTime, stageLabel } from "@/lib/format";
import { TeamBadge } from "./TeamBadge";
import { ProbBar } from "./ProbBar";
import { LiveScore } from "./LiveScore";

export function FixtureCard({ fixture: f }: { fixture: Fixture }) {
  const time = fmtTime(f.date);
  return (
    <Link
      href={`/match/${f.id}`}
      className="group block rounded-xl border border-line bg-panel p-4 transition-colors hover:border-line2 hover:bg-panel2"
    >
      <div className="mb-3 flex items-center justify-between text-[11px]">
        <span className="label">{stageLabel(f.stage, f.group)}</span>
        <span className="num flex items-center gap-1 text-dim">
          <MapPin size={11} />
          {f.venue} · {fmtDateShort(f.date)}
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
