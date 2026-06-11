import type { Metadata } from "next";
import Link from "next/link";
import { AlertTriangle, CheckCircle2, LineChart, Target } from "lucide-react";
import { data } from "@/lib/data";
import { CalibrationChart } from "@/components/CalibrationChart";

export const metadata: Metadata = {
  title: "Track record",
  description:
    "The model's published accuracy: out-of-sample calibration on thousands of internationals, World Cup 2022 backtest, and where it got things wrong.",
};

export default function TrackRecordPage() {
  const bt = data.backtest;
  const holdout = bt.holdout;

  const baselines = [
    { label: "DannyOdds model", brier: bt.brier, cls: "bg-pitch" },
    {
      label: "Always predict base rates",
      brier: bt.brier_base_rate_baseline,
      cls: "bg-draw",
    },
    {
      label: "Coin-flip (uniform)",
      brier: bt.brier_uniform_baseline,
      cls: "bg-draw",
    },
  ];
  const maxBrier = Math.max(...baselines.map((b) => b.brier));

  return (
    <div className="py-12">
      <p className="label mb-1.5">Receipts, published</p>
      <h1 className="mb-2 text-3xl font-extrabold tracking-tight">
        Track record
      </h1>
      <p className="mb-12 max-w-2xl text-[14px] leading-relaxed text-mut">
        Anyone can publish predictions. The only way to know whether they
        mean anything is to score them against what actually happened —
        before the tournament, out of sample, no excuses. This page is that
        scorecard, and it updates with the model.
      </p>

      {/* calibration */}
      <section className="mb-12 rounded-xl border border-line bg-panel p-5 sm:p-6">
        <h2 className="mb-1 flex items-center gap-2.5 text-xl font-extrabold tracking-tight">
          <LineChart size={19} className="text-pitch" />
          Calibration — the test that matters
        </h2>
        <p className="mb-6 max-w-2xl text-[13px] leading-relaxed text-mut">
          Every probability the model assigned across{" "}
          <span className="num text-ink">
            {holdout.n_matches.toLocaleString()}
          </span>{" "}
          competitive internationals since 2018 — none of which it saw in
          advance — bucketed and compared with how often the outcome really
          happened. The closer the green line hugs the dashed diagonal, the
          more the percentages mean exactly what they say.
        </p>
        <CalibrationChart points={holdout.calibration} />
        <div className="mt-4 grid grid-cols-2 gap-3 sm:grid-cols-4">
          {holdout.calibration
            .filter((c) => [2, 4, 6, 8].includes(holdout.calibration.indexOf(c)))
            .map((c) => (
              <div
                key={c.bucket}
                className="rounded-lg border border-line bg-panel2 px-3 py-2.5 text-center"
              >
                <div className="num text-[15px] font-bold text-pitch">
                  {(c.actual * 100).toFixed(1)}%
                </div>
                <div className="text-[11px] text-dim">
                  when we said {(c.predicted * 100).toFixed(0)}%
                </div>
              </div>
            ))}
        </div>
      </section>

      <div className="mb-12 grid gap-4 md:grid-cols-2">
        {/* WC2022 backtest */}
        <section className="rounded-xl border border-line bg-panel p-5">
          <h2 className="mb-1 flex items-center gap-2 text-[15px] font-bold">
            <Target size={16} className="text-gold" />
            World Cup {bt.tournament_tested} backtest
          </h2>
          <p className="mb-5 text-[12.5px] leading-relaxed text-mut">
            Trained only on matches before the {bt.tournament_tested} World
            Cup, then made to predict all {bt.n_matches} of its matches.
            Brier score measures error — lower is better, and a coin-flip
            scores {bt.brier_uniform_baseline.toFixed(2)}.
          </p>
          <dl className="space-y-3">
            {baselines.map((b) => (
              <div key={b.label} className="flex items-center gap-3">
                <dt className="w-44 shrink-0 text-[12.5px] text-mut">
                  {b.label}
                </dt>
                <dd className="flex flex-1 items-center gap-3">
                  <span className="h-[8px] flex-1 overflow-hidden rounded-full bg-panel2">
                    <span
                      className={`block h-full rounded-full ${b.cls}`}
                      style={{ width: `${(b.brier / maxBrier) * 100}%` }}
                    />
                  </span>
                  <span className="num w-12 text-right text-[12.5px] font-semibold">
                    {b.brier.toFixed(3)}
                  </span>
                </dd>
              </div>
            ))}
          </dl>
          <p className="mt-4 flex items-start gap-2 text-[12px] leading-relaxed text-dim">
            <CheckCircle2 size={13} className="mt-0.5 shrink-0 text-pitch" />
            Bookmaker closing odds — the strongest public benchmark — scored
            roughly 0.59 on the same tournament. We aim to be close to the
            market, not to beat it; nobody reliably beats it.
          </p>
        </section>

        {/* honest misses */}
        <section className="rounded-xl border border-line bg-panel p-5">
          <h2 className="mb-1 flex items-center gap-2 text-[15px] font-bold">
            <AlertTriangle size={16} className="text-loss" />
            Where it was wrong
          </h2>
          <p className="mb-4 text-[12.5px] leading-relaxed text-mut">
            A track record that only shows hits is marketing. In the 2022
            backtest, the model&apos;s two single most confident calls both
            lost:
          </p>
          <ul className="space-y-3 text-[13px]">
            <li className="rounded-lg border border-line bg-panel2 px-3.5 py-3">
              <span className="font-semibold">Brazil over Cameroon</span>
              <span className="num text-mut"> — 89% · lost 0–1</span>
            </li>
            <li className="rounded-lg border border-line bg-panel2 px-3.5 py-3">
              <span className="font-semibold">
                Argentina over Saudi Arabia
              </span>
              <span className="num text-mut"> — 84% · lost 1–2</span>
            </li>
          </ul>
          <p className="mt-4 text-[12px] leading-relaxed text-dim">
            That is what probability means: an 89% favourite loses roughly
            one match in nine, and Qatar 2022 was the most upset-heavy World
            Cup on record. Across thousands of matches the percentages hold —
            on any single match, anything can happen. Treat every number on
            this site accordingly.
          </p>
        </section>
      </div>

      <p className="text-[12.5px] text-dim">
        Want the detail behind these numbers?{" "}
        <Link href="/how-it-works" className="underline underline-offset-2">
          Read how the model works
        </Link>
        . Estimates, not guarantees · 18+.
      </p>
    </div>
  );
}
