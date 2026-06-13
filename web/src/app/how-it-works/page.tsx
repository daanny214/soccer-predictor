import type { Metadata } from "next";
import Link from "next/link";
import {
  Dices,
  FlaskConical,
  Goal,
  Hexagon,
  Scale,
  ShieldAlert,
} from "lucide-react";
import { data } from "@/lib/data";

export const metadata: Metadata = {
  title: "How it works",
  description:
    "The DannyStats method in plain English: Elo ratings on 150 years of internationals, a Poisson goals model, and 50,000 Monte Carlo tournament simulations.",
};

function Step({
  icon,
  title,
  children,
}: {
  icon: React.ReactNode;
  title: string;
  children: React.ReactNode;
}) {
  return (
    <section className="rounded-xl border border-line bg-panel p-5 sm:p-6">
      <h2 className="mb-3 flex items-center gap-2.5 text-lg font-extrabold tracking-tight">
        {icon}
        {title}
      </h2>
      <div className="space-y-3 text-[14px] leading-relaxed text-mut">
        {children}
      </div>
    </section>
  );
}

export default function HowItWorksPage() {
  return (
    <div className="py-12">
      <p className="label mb-1.5">The method, in plain English</p>
      <h1 className="mb-2 text-3xl font-extrabold tracking-tight">
        How it works
      </h1>
      <p className="mb-12 max-w-2xl text-[14px] leading-relaxed text-mut">
        No black box, no &quot;insider info&quot;, no AI mystique. Three
        well-understood statistical ideas, applied carefully to open data and
        checked against reality. Here is the whole thing.
      </p>

      <div className="space-y-5">
        <Step
          icon={<Hexagon size={18} className="text-pitch" />}
          title="1 · Every team gets a strength rating"
        >
          <p>
            We replay every international match since 1872 — about 49,000 of
            them — and maintain an <strong className="text-ink">Elo rating</strong>{" "}
            for each national team, the same idea used to rank chess players.
            Beat a stronger team and your rating jumps; lose to a weaker one
            and it falls. Wins in a World Cup move ratings about three times
            as much as friendlies, winning by three goals moves them more
            than scraping a one-goal win, and home advantage is worth about
            100 rating points.
          </p>
          <p>
            The result is a single number per team that summarises 150 years
            of evidence, weighted towards recent, meaningful results.
          </p>
        </Step>

        <Step
          icon={<Goal size={18} className="text-away" />}
          title="2 · Ratings become scorelines"
        >
          <p>
            The gap between two teams&apos; ratings tells us how many goals
            each is expected to score — a relationship we fit on twenty years
            of historical matches. Those expected goals feed a{" "}
            <strong className="text-ink">Poisson model</strong>, the standard
            statistical description of how goals arrive in football, with the
            Dixon-Coles correction that fixes its one known blind spot
            (real football has more 0-0 and 1-1 draws than the naive maths
            predicts).
          </p>
          <p>
            That gives a probability for <em>every possible scoreline</em> —
            which we add up into the numbers you see: win/draw/loss, over or
            under 2.5 goals, both teams to score, and the most likely scores.
          </p>
        </Step>

        <Step
          icon={<Dices size={18} className="text-gold" />}
          title="3 · The tournament is played 50,000 times"
        >
          <p>
            For the big questions — who wins the cup, who escapes the group —
            we simulate the entire remaining tournament{" "}
            <span className="num text-ink">
              {data.tournament.simulations.toLocaleString()}
            </span>{" "}
            times: every group match sampled from its scoreline
            probabilities, group tables computed with FIFA&apos;s real
            tiebreakers, the best third-placed teams routed into the bracket,
            knockouts played to a champion. Results already in the books are
            locked in, so the forecast sharpens after every match day.
          </p>
          <p>
            A team&apos;s &quot;chance of winning the World Cup&quot; is
            simply the share of those 50,000 parallel tournaments it won.
          </p>
        </Step>

        <Step
          icon={<FlaskConical size={18} className="text-pitch" />}
          title="4 · Then we check our own homework"
        >
          <p>
            Before publishing anything, the model was made to predict{" "}
            <span className="num text-ink">
              {data.backtest.holdout.n_matches.toLocaleString()}
            </span>{" "}
            competitive internationals it had never seen, plus the entire{" "}
            {data.backtest.tournament_tested} World Cup using only
            pre-tournament data. The results — including the misses — are on
            the{" "}
            <Link
              href="/track-record"
              className="text-ink underline underline-offset-2"
            >
              track record page
            </Link>
            , and they refresh as the tournament unfolds.
          </p>
        </Step>

        <Step
          icon={<Scale size={18} className="text-mut" />}
          title="5 · What this model knowingly leaves out"
        >
          <p>
            Injuries, suspensions, line-ups, manager changes, morale: none of
            it is in here. Ratings only know results. That information gap is
            roughly why bookmakers — who price all of it — stay a few percent
            more accurate than any public results-based model, ours included.
            We close none of that gap by pretending otherwise; we publish the
            difference instead.
          </p>
        </Step>

        <Step
          icon={<ShieldAlert size={18} className="text-gold" />}
          title="6 · What these numbers are for"
        >
          <p>
            Context, perspective, and honest expectation-setting — not
            picking winners. A 70% chance fails three times out of ten.
            Nothing here is betting advice or financial advice, and no
            probability on this site is a promise.{" "}
            <Link
              href="/responsible"
              className="text-ink underline underline-offset-2"
            >
              Please play responsibly. 18+
            </Link>
            .
          </p>
        </Step>
      </div>
    </div>
  );
}
