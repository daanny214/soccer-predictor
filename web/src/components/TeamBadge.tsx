import { fifaCode } from "@/lib/format";

const SIZES = {
  sm: { box: "h-6 w-6", text: "text-[8px]" },
  md: { box: "h-8 w-8", text: "text-[9.5px]" },
  lg: { box: "h-12 w-12", text: "text-[13px]" },
} as const;

/** Roundel with the team's FIFA code — crisp and uniform where flags would
 * be noisy. Host nations get a pitch-green ring. */
export function TeamBadge({
  team,
  size = "md",
  host = false,
}: {
  team: string;
  size?: keyof typeof SIZES;
  host?: boolean;
}) {
  const s = SIZES[size];
  return (
    <span
      className={`${s.box} num inline-flex shrink-0 items-center justify-center rounded-full border bg-panel2 font-semibold text-mut ${
        host ? "border-pitch/50 text-pitch" : "border-line2"
      }`}
      aria-hidden="true"
    >
      <span className={s.text}>{fifaCode(team)}</span>
    </span>
  );
}
