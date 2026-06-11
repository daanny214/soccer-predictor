import { Trophy } from "lucide-react";
import {
  type BracketMatch,
  FINAL,
  QF_LEFT,
  QF_RIGHT,
  R16_LEFT,
  R16_RIGHT,
  R32_LEFT,
  R32_RIGHT,
  SF_LEFT,
  SF_RIGHT,
  likelyOccupant,
  slotLabel,
} from "@/lib/bracket";
import { pct } from "@/lib/format";

function Slot({ slot }: { slot: string }) {
  const likely = likelyOccupant(slot);
  return (
    <div className="flex items-baseline justify-between gap-2 px-2.5 py-1.5">
      {likely ? (
        <>
          <span className="truncate text-[11.5px] font-semibold">
            {likely.team}
          </span>
          <span className="num shrink-0 text-[10px] text-dim">
            {pct(likely.p)}
          </span>
        </>
      ) : (
        <span className="truncate text-[10.5px] font-medium text-dim">
          {slotLabel(slot)}
        </span>
      )}
    </div>
  );
}

function MatchBox({ match }: { match: BracketMatch }) {
  return (
    <div className="w-[148px] rounded-lg border border-line bg-panel">
      <div className="border-b border-line">
        <Slot slot={match.slots[0]} />
      </div>
      <Slot slot={match.slots[1]} />
    </div>
  );
}

function Column({
  matches,
  title,
}: {
  matches: BracketMatch[];
  title?: string;
}) {
  return (
    <div className="flex flex-col justify-around gap-3">
      {title && <div className="label sr-only">{title}</div>}
      {matches.map((m) => (
        <MatchBox key={m.no} match={m} />
      ))}
    </div>
  );
}

/** The full 32-team knockout tree, group winners' most likely occupants
 * pre-filled from the simulation. Scrolls horizontally on small screens. */
export function Bracket() {
  return (
    <div className="overflow-x-auto pb-2">
      <div className="min-w-[1180px]">
        <div className="mb-2 grid grid-cols-9 text-center">
          {["R32", "R16", "QF", "SF", "Final", "SF", "QF", "R16", "R32"].map(
            (t, i) => (
              <span key={i} className="label">
                {t}
              </span>
            )
          )}
        </div>
        <div className="grid grid-cols-9 items-stretch gap-2">
          <Column matches={R32_LEFT} />
          <Column matches={R16_LEFT} />
          <Column matches={QF_LEFT} />
          <Column matches={[SF_LEFT]} />
          <div className="flex flex-col items-center justify-center gap-2">
            <Trophy size={20} className="text-gold" />
            <MatchBox match={FINAL} />
            <span className="label !text-[9px]">Jul 19 · East Rutherford</span>
          </div>
          <Column matches={[SF_RIGHT]} />
          <Column matches={QF_RIGHT} />
          <Column matches={R16_RIGHT} />
          <Column matches={R32_RIGHT} />
        </div>
      </div>
    </div>
  );
}
