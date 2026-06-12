"use client";

import type { ReactNode } from "react";
import { liveKey } from "@/lib/live";
import { useLiveMatches } from "./LiveProvider";

/** Live score for a fixture: pulsing LIVE chip while the match is being
 * played, FT score once it ends (bridging the gap until the next model
 * refresh), otherwise the provided fallback (e.g. "vs" or the prob bar). */
export function LiveScore({
  home,
  away,
  fallback = null,
  size = "sm",
}: {
  home: string;
  away: string;
  fallback?: ReactNode;
  size?: "sm" | "lg";
}) {
  const matches = useLiveMatches();
  const m = matches.get(liveKey(home, away));

  if (!m || m.state === "pre") return <>{fallback}</>;

  const score = `${m.homeScore}–${m.awayScore}`;

  if (m.state === "in") {
    return (
      <span
        className={`num inline-flex items-center gap-1.5 rounded-full border border-pitch/40 bg-pitch/10 font-bold text-pitch ${
          size === "lg"
            ? "px-3 py-1.5 text-[15px]"
            : "px-2 py-0.5 text-[12px]"
        }`}
      >
        <span className="relative flex h-1.5 w-1.5">
          <span className="absolute inline-flex h-full w-full animate-ping rounded-full bg-pitch opacity-75" />
          <span className="relative inline-flex h-1.5 w-1.5 rounded-full bg-pitch" />
        </span>
        {score}
        {m.clock && <span className="font-medium opacity-80">{m.clock}</span>}
      </span>
    );
  }

  return (
    <span
      className={`num inline-flex items-center gap-1.5 font-bold ${
        size === "lg" ? "text-[17px]" : "text-[13px]"
      }`}
    >
      <span className="label text-[9px]! text-dim!">FT</span>
      {score}
    </span>
  );
}
