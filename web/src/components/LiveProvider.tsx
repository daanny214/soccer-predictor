"use client";

import {
  createContext,
  useContext,
  useEffect,
  useState,
  type ReactNode,
} from "react";
import { fetchLive, type LiveMatch } from "@/lib/live";

const POLL_MS = 45_000;

const LiveContext = createContext<Map<string, LiveMatch>>(new Map());

export function useLiveMatches(): Map<string, LiveMatch> {
  return useContext(LiveContext);
}

/** Polls the public scoreboard while the tab is visible and shares the
 * result with every LiveScore on the page. Starts empty, so server and
 * first client render always agree. */
export function LiveProvider({ children }: { children: ReactNode }) {
  const [matches, setMatches] = useState<Map<string, LiveMatch>>(new Map());

  useEffect(() => {
    let timer: ReturnType<typeof setTimeout>;
    let cancelled = false;

    const tick = async () => {
      if (!document.hidden) {
        try {
          const next = await fetchLive();
          if (!cancelled) setMatches(next);
        } catch {
          // feed unavailable — keep whatever we had
        }
      }
      if (!cancelled) timer = setTimeout(tick, POLL_MS);
    };

    tick();
    const onVisible = () => {
      if (!document.hidden) {
        clearTimeout(timer);
        tick();
      }
    };
    document.addEventListener("visibilitychange", onVisible);
    return () => {
      cancelled = true;
      clearTimeout(timer);
      document.removeEventListener("visibilitychange", onVisible);
    };
  }, []);

  return (
    <LiveContext.Provider value={matches}>{children}</LiveContext.Provider>
  );
}
