import Link from "next/link";
import { CalendarCheck, Database, GitBranch, ShieldAlert } from "lucide-react";
import { LogoMark } from "./Logo";

export function Footer({
  generatedAt,
  dataThrough,
  modelVersion,
}: {
  generatedAt: string;
  /** Newest result behind the forecasts — not when the build ran. */
  dataThrough?: string;
  modelVersion: string;
}) {
  const updated = new Date(generatedAt)
    .toUTCString()
    .replace(":00 GMT", " UTC");
  // Shown as a date rather than "x days ago" on purpose: this page is static,
  // so a countdown would freeze at whatever it said when the page was built.
  const through =
    dataThrough &&
    new Date(`${dataThrough}T00:00:00Z`).toLocaleDateString("en-GB", {
      day: "numeric",
      month: "long",
      year: "numeric",
      timeZone: "UTC",
    });
  return (
    <footer className="mt-20 border-t border-line">
      <div className="mx-auto grid max-w-6xl gap-10 px-4 py-12 sm:px-6 md:grid-cols-3">
        <div className="space-y-3">
          <div className="flex items-center gap-2.5">
            <LogoMark size={22} />
            <span className="text-[15px] font-extrabold tracking-tight">
              Danny<span className="text-pitch">Stats</span>
            </span>
          </div>
          <p className="max-w-xs text-[13px] leading-relaxed text-mut">
            Data-driven probability forecasts for the top football leagues.
            Honest numbers from open data — every forecast is backed by a
            published track record.
          </p>
        </div>

        <div className="space-y-2.5 text-[13px]">
          <div className="label">Model</div>
          <div className="flex items-center gap-2 text-mut">
            <GitBranch size={14} className="text-dim" />
            <span className="num">{modelVersion}</span>
          </div>
          <div className="flex items-center gap-2 text-mut">
            <Database size={14} className="text-dim" />
            <span>
              Updated <span className="num">{updated}</span>
            </span>
          </div>
          {through && (
            <div className="flex items-center gap-2 text-mut">
              <CalendarCheck size={14} className="text-dim" />
              <span>
                Results through <span className="num">{through}</span>
              </span>
            </div>
          )}
          <p className="text-[12.5px] leading-relaxed text-dim">
            Match data:{" "}
            <a
              href="https://www.football-data.co.uk"
              className="underline decoration-line2 underline-offset-2 hover:text-mut"
              rel="noopener"
            >
              football-data.co.uk
            </a>
            . Forecasts refresh after each match day.
          </p>
        </div>

        <div className="space-y-2.5 text-[13px]">
          <div className="label">Play responsibly</div>
          <div className="flex items-start gap-2 text-mut">
            <ShieldAlert size={14} className="mt-0.5 shrink-0 text-dim" />
            <p className="leading-relaxed">
              These are statistical estimates, not guarantees, and not financial
              advice. 18+ only.{" "}
              <Link
                href="/responsible"
                className="underline decoration-line2 underline-offset-2 hover:text-ink"
              >
                Responsible gambling
              </Link>
            </p>
          </div>
        </div>
      </div>
      <div className="border-t border-line py-4">
        <p className="mx-auto max-w-6xl px-4 text-[12px] text-dim sm:px-6">
          © 2026 DannyStats · Estimates, not guarantees · 18+
        </p>
      </div>
    </footer>
  );
}
