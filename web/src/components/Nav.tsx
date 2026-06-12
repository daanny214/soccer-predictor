"use client";

import { useState } from "react";
import Link from "next/link";
import { Menu, ShieldAlert, X } from "lucide-react";
import { Logo } from "./Logo";

// "Method" intentionally absent — /how-it-works is reached from the
// track-record page and footer; the bar stays focused on the product.
const LINKS = [
  { href: "/fixtures", label: "Fixtures" },
  { href: "/forecast", label: "Forecast" },
  { href: "/track-record", label: "Track record" },
];

export function Nav() {
  const [open, setOpen] = useState(false);

  return (
    <header className="sticky top-0 z-50 border-b border-line bg-bg/85 backdrop-blur-md">
      <div className="mx-auto flex h-14 max-w-6xl items-center gap-6 px-4 sm:px-6">
        <Logo />

        {/* desktop links */}
        <nav className="hidden min-w-0 flex-1 items-center gap-1 sm:flex">
          {LINKS.map((l) => (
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
          className="hidden items-center gap-1.5 text-[11px] font-semibold uppercase tracking-[0.1em] text-dim transition-colors hover:text-mut sm:flex"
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
          {[{ href: "/", label: "Home" }, ...LINKS].map((l) => (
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
