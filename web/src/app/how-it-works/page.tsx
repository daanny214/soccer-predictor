import type { Metadata } from "next";
import Link from "next/link";
import {
  Cpu,
  Dices,
  FlaskConical,
  Goal,
  Hexagon,
  Scale,
  ShieldAlert,
} from "lucide-react";
import { requireLeagueData } from "@/lib/data";
import { LEAGUES } from "@/lib/leagues";
// Written by engine/season_calibration.py --write: past seasons replayed
// exactly as the live forecast runs, scored against what really happened.
import seasonCheck from "@/data/season-calibration.json";

const SURE_LABELS = [
  ["win_title", "title calls"],
  ["top4", "top-four calls"],
  ["relegation", "relegation calls"],
] as const;

const pct = (x: number) => `${Math.round(x * 100)}%`;

// The title band furthest off, so the page names its weakest spot itself
// instead of carrying a hand-typed claim that goes stale on the next rerun.
const weakest = seasonCheck.title_bands.reduce((a, b) =>
  Math.abs(b.actual - b.predicted) > Math.abs(a.actual - a.predicted) ? b : a,
);

export const metadata: Metadata = {
  title: "How it works",
  description:
    "The DannyStats method in plain English: per-league Elo ratings on 20 years of results, a Poisson/Dixon-Coles goals model, and Monte Carlo season simulations — benchmarked against a machine-learning model and the bookmaker.",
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
  // Every league is simulated the same number of times; read it off one
  // rather than hard-coding the number in prose.
  const sims = requireLeagueData(LEAGUES[0].slug).simulations.toLocaleString();
  return (
    <div className="py-12">
      <p className="label mb-1.5">The method, in plain English</p>
      <h1 className="mb-2 text-3xl font-extrabold tracking-tight">
        How it works
      </h1>
      <p className="mb-12 max-w-2xl text-[14px] leading-relaxed text-mut">
        No black box, no &quot;insider info&quot;, no AI mystique. A few
        well-understood statistical ideas, applied carefully to open data and
        checked against reality — and against a machine-learning model and the
        bookmaker. Here is the whole thing.
      </p>

      <div className="space-y-5">
        <Step
          icon={<Hexagon size={18} className="text-pitch" />}
          title="1 · Every club gets a strength rating"
        >
          <p>
            We replay two decades of league matches and maintain an{" "}
            <strong className="text-ink">Elo rating</strong> for every club — the
            same idea used to rank chess players. Beat a stronger side and your
            rating jumps; lose to a weaker one and it falls. Winning by three
            goals moves ratings more than scraping a one-goal win, and playing at
            home is worth a fixed rating bonus.
          </p>
          <p>
            Each league is its own pool, and between seasons ratings drift back
            toward the average while newly promoted clubs start below it — so
            promotion and relegation are handled honestly. The result is one
            number per club that sums up years of results.
          </p>
        </Step>

        <Step
          icon={<Goal size={18} className="text-away" />}
          title="2 · Ratings become scorelines"
        >
          <p>
            The gap between two clubs&apos; ratings tells us how many goals each
            is expected to score — a relationship we fit separately for each
            league, so a low-scoring league and a high-scoring one are priced
            differently. Those expected goals feed a{" "}
            <strong className="text-ink">Poisson model</strong> with the
            Dixon-Coles correction that fixes its one known blind spot (real
            football has more 0-0 and 1-1 draws than the naive maths predicts).
          </p>
          <p>
            That gives a probability for <em>every possible scoreline</em> —
            which we add up into the numbers you see: win/draw/loss, over or
            under 2.5 goals, both teams to score, and the most likely scores.
          </p>
        </Step>

        <Step
          icon={<Dices size={18} className="text-gold" />}
          title={`3 · The season is played ${sims} times`}
        >
          <p>
            For the big questions — who wins the title, who finishes top four,
            who goes down — we simulate every remaining match{" "}
            <span className="num text-ink">{sims}</span> times: each fixture
            sampled from its scoreline probabilities, the table rebuilt every
            time on points, goal difference and goals scored. Results already in
            the books are locked in, so the forecast sharpens after every match
            day.
          </p>
          <p>
            A club&apos;s &quot;chance of winning the title&quot; is simply the
            share of those {sims} simulated seasons it finished top.
          </p>
        </Step>

        <Step
          icon={<FlaskConical size={18} className="text-pitch" />}
          title="4 · Then we check our own homework"
        >
          <p>
            Before publishing, the model was made to predict entire past seasons
            it had never seen, and scored on how close its probabilities came to
            what actually happened. We also built a{" "}
            <strong className="text-ink">machine-learning model</strong>{" "}
            (gradient boosting) and benchmarked it head-to-head: given the same
            information the two finish neck-and-neck, and once the ML model is
            handed the market&apos;s own odds it reaches bookmaker-level
            accuracy. The full scorecard — including the misses — is published
            for every league:{" "}
            <Link
              href={`/${LEAGUES[0].slug}/track-record`}
              className="text-ink underline underline-offset-2"
            >
              see the {LEAGUES[0].name} track record
            </Link>
            .
          </p>
          <p>
            The season forecasts get the same treatment. We replayed{" "}
            <span className="num text-ink">{seasonCheck.forecasts}</span>{" "}
            forecasts across {seasonCheck.leagues} leagues and the{" "}
            {seasonCheck.seasons} seasons, made from points as early as{" "}
            {pct(seasonCheck.sure_early.cutoff)} of the way through, then
            checked them against the final tables. When we said{" "}
            {pct(seasonCheck.sure_threshold)} or more:
          </p>
          <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
            {SURE_LABELS.map(([key, label]) => {
              const t = seasonCheck.sure[key];
              return (
                <div
                  key={key}
                  className="rounded-lg border border-line bg-panel2 px-3 py-2.5 text-center"
                >
                  <div className="num text-[15px] font-bold text-pitch">
                    {t.came_true} of {t.n}
                  </div>
                  <div className="text-[11px] text-dim">{label} came true</div>
                </div>
              );
            })}
          </div>
          <p>
            That includes{" "}
            <span className="num text-ink">
              {seasonCheck.sure_early.came_true} of {seasonCheck.sure_early.n}
            </span>{" "}
            title calls made only about seven games in. It is not perfect in the
            middle: title chances we put between{" "}
            {pct(weakest.from)} and {pct(weakest.to)} averaged{" "}
            {pct(weakest.predicted)} and came true {pct(weakest.actual)}{" "}
            of the time. Small samples at the top end too — so read this as &quot;no
            sign of overconfidence&quot;, not a guarantee.
          </p>
        </Step>

        <Step
          icon={<Cpu size={18} className="text-away" />}
          title="5 · Which model you are looking at"
        >
          <p>
            Every probability on this site comes from the statistical model in
            steps 1–3, not the machine-learning one. Tested on more than 11,000
            matches it had never seen, the ML model working from the same
            information scored no better — more moving parts, no extra
            accuracy.
          </p>
          <p>
            Handed the bookmakers&apos; odds, the ML model does pull ahead, by
            about 2%. But it gets there by learning from the bookmaker: it ends
            up level with the market, which makes it the market&apos;s opinion
            served back, not a second one. An independent read on the season
            is the point of DannyStats, so the independent model is the one
            that ships.
          </p>
        </Step>

        <Step
          icon={<Scale size={18} className="text-mut" />}
          title="6 · What this model knowingly leaves out"
        >
          <p>
            Injuries, suspensions, line-ups, manager changes, morale: none of it
            is in here. Ratings only know results. That information gap is roughly
            why bookmakers — who price all of it — stay a few percent more
            accurate than any public results-based model, ours included. We close
            none of that gap by pretending otherwise; we publish the difference
            instead.
          </p>
        </Step>

        <Step
          icon={<ShieldAlert size={18} className="text-gold" />}
          title="7 · What these numbers are for"
        >
          <p>
            Context, perspective, and honest expectation-setting — not picking
            winners. A 70% chance fails three times out of ten. Nothing here is
            betting advice or financial advice, and no probability on this site is
            a promise.{" "}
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
