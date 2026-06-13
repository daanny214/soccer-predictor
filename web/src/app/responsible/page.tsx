import type { Metadata } from "next";
import { ExternalLink, HeartHandshake, ShieldAlert } from "lucide-react";

export const metadata: Metadata = {
  title: "Responsible gambling",
  description:
    "DannyStats publishes statistical estimates, not betting tips. 18+ only. Support resources for problem gambling.",
};

const RESOURCES = [
  {
    name: "Gambling Therapy",
    url: "https://www.gamblingtherapy.org",
    blurb: "Free global online support and advice, including Africa-based services.",
  },
  {
    name: "GamCare",
    url: "https://www.gamcare.org.uk",
    blurb: "Information, self-assessment tools and structured support.",
  },
  {
    name: "BeGambleAware",
    url: "https://www.begambleaware.org",
    blurb: "Independent advice on safer gambling and free confidential help.",
  },
];

export default function ResponsiblePage() {
  return (
    <div className="mx-auto max-w-2xl py-12">
      <p className="label mb-1.5">Please read this one</p>
      <h1 className="mb-8 text-3xl font-extrabold tracking-tight">
        Estimates, not guarantees
      </h1>

      <div className="space-y-4 text-[14.5px] leading-relaxed text-mut">
        <p>
          DannyStats is an analytics site. We publish{" "}
          <strong className="text-ink">statistical probability estimates</strong>{" "}
          for football matches — the same kind of numbers a weather forecast
          gives you. We do not sell tips, we do not offer &quot;sure
          odds&quot;, and we never will. Anyone promising guaranteed football
          results is lying to you.
        </p>
        <p>
          A 75% probability means the other outcome happens{" "}
          <strong className="text-ink">one time in four</strong>. Over many
          matches our percentages are honest — on any single match, anything
          can happen. No number on this site is a prediction of certainty,
          betting advice, or financial advice.
        </p>
        <p>
          If you choose to bet, that choice and its consequences are yours.
          Never stake money you cannot afford to lose, never chase losses,
          and treat betting as paid entertainment — not income.
        </p>
      </div>

      <div className="mt-10 rounded-xl border border-gold/30 bg-gold/5 p-5">
        <h2 className="mb-2 flex items-center gap-2 text-[15px] font-bold">
          <ShieldAlert size={16} className="text-gold" />
          18+ only
        </h2>
        <p className="text-[13.5px] leading-relaxed text-mut">
          This site&apos;s content is intended for adults. If you are under
          18, gambling is illegal for you and this site is not for you.
        </p>
      </div>

      <div className="mt-6 rounded-xl border border-line bg-panel p-5">
        <h2 className="mb-4 flex items-center gap-2 text-[15px] font-bold">
          <HeartHandshake size={16} className="text-pitch" />
          If gambling stops being fun
        </h2>
        <p className="mb-4 text-[13.5px] leading-relaxed text-mut">
          Help is free, confidential and works. If betting is causing you
          stress, debt, or you find you cannot stop:
        </p>
        <ul className="space-y-3">
          {RESOURCES.map((r) => (
            <li key={r.name}>
              <a
                href={r.url}
                rel="noopener"
                target="_blank"
                className="group flex items-start gap-2"
              >
                <ExternalLink
                  size={14}
                  className="mt-1 shrink-0 text-dim group-hover:text-pitch"
                />
                <span>
                  <span className="text-[14px] font-semibold underline decoration-line2 underline-offset-2 group-hover:text-pitch">
                    {r.name}
                  </span>
                  <span className="block text-[12.5px] text-dim">
                    {r.blurb}
                  </span>
                </span>
              </a>
            </li>
          ))}
        </ul>
      </div>
    </div>
  );
}
