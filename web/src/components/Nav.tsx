"use client";

import { useState } from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { ArrowLeftRight, Menu, ShieldAlert, X } from "lucide-react";
import { getLeague, leagueFlag } from "@/lib/leagues";
import { Logo } from "./Logo";

// "Method" intentionally absent — /how-it-works is reached from the
// track-record page and footer; the bar stays focused on the product.
const LINKS = [
  { path: "/fixtures", label: "Fixtures" },
  { path: "/forecast", label: "Forecast" },
  { path: "/track-record", label: "Track record" },
];

export function Nav() {
  const [open, setOpen] = useState(false);

  // Every league page lives under /<league>/…, so the first path segment is
  // the league whenever it matches one we publish.
  const pathname = usePathname();
  const league = getLeague(pathname.split("/")[1] ?? "");
  const links = league
    ? LINKS.map((l) => ({ href: `/${league.slug}${l.path}`, label: l.label }))
    : [];

  return (
    <header className="sticky top-0 z-50 border-b border-line bg-bg/85 backdrop-blur-md">
      <div className="mx-auto flex h-14 max-w-6xl items-center gap-3 px-4 sm:gap-5 sm:px-6">
        <Logo />

        {league && (
          <Link
            href="/"
            title="Pick another league"
            className="flex min-w-0 items-center gap-1.5 rounded-full border border-line2 bg-panel px-2.5 py-1 text-[12px] font-semibold text-mut transition-colors hover:border-pitch/40 hover:text-ink"
          >
            <span aria-hidden="true">{leagueFlag(league.country)}</span>
            <span className="truncate">{league.name}</span>
            <ArrowLeftRight size={11} className="shrink-0 text-dim" />
          </Link>
        )}

        {/* desktop links */}
        <nav className="hidden min-w-0 flex-1 items-center gap-1 sm:flex">
          {links.map((l) => (
            <Link
              key={l.href}
              href={l.href}
              className="whitespace-nowrap rounded-md px-3 py-1.5 text-[13.5px] font-medium text-mut transition-colors hover:bg-panel2 hover:text-ink"
            >
              {l.label}
            </Link>
          ))}
        </nav>

        <Link
          href="/responsible"
          className="ml-auto hidden items-center gap-1.5 text-[11px] font-semibold uppercase tracking-[0.1em] text-dim transition-colors hover:text-mut sm:flex"
        >
          <ShieldAlert size={13} strokeWidth={2.2} />
          Estimates, not guarantees · 18+
        </Link>

        {/* mobile menu button */}
        <button
          type="button"
          onClick={() => setOpen(!open)}
          aria-label={open ? "Close menu" : "Open menu"}
          aria-expanded={open}
          className="ml-auto flex h-9 w-9 items-center justify-center rounded-lg border border-line2 text-mut transition-colors hover:text-ink sm:hidden"
        >
          {open ? <X size={18} /> : <Menu size={18} />}
        </button>
      </div>

      {/* mobile dropdown */}
      {open && (
        <nav className="border-t border-line bg-bg/95 backdrop-blur-md sm:hidden">
          {[{ href: "/", label: "All leagues" }, ...links].map((l) => (
            <Link
              key={l.href}
              href={l.href}
              onClick={() => setOpen(false)}
              className="block border-b border-line px-5 py-3.5 text-[15px] font-semibold text-ink transition-colors hover:bg-panel2"
            >
              {l.label}
            </Link>
          ))}
          <Link
            href="/responsible"
            onClick={() => setOpen(false)}
            className="flex items-center gap-2 px-5 py-3.5 text-[12px] font-semibold uppercase tracking-[0.1em] text-dim"
          >
            <ShieldAlert size={14} strokeWidth={2.2} />
            Estimates, not guarantees · 18+
          </Link>
        </nav>
      )}
    </header>
  );
}
