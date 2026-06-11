import Link from "next/link";
import { ShieldAlert } from "lucide-react";
import { Logo } from "./Logo";

const LINKS = [
  { href: "/fixtures", label: "Fixtures" },
  { href: "/forecast", label: "Forecast" },
  { href: "/track-record", label: "Track record" },
  { href: "/how-it-works", label: "Method" },
];

export function Nav() {
  return (
    <header className="sticky top-0 z-50 border-b border-line bg-bg/85 backdrop-blur-md">
      <div className="mx-auto flex h-14 max-w-6xl items-center gap-6 px-4 sm:px-6">
        <Logo />
        <nav className="flex min-w-0 flex-1 items-center gap-1 overflow-x-auto">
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
      </div>
    </header>
  );
}
