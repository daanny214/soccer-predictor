"use client";

import {
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import type { CalibrationPoint } from "@/lib/types";

/** Reliability curve: model-predicted probability vs observed frequency.
 * A perfectly calibrated model sits on the diagonal. */
export function CalibrationChart({ points }: { points: CalibrationPoint[] }) {
  const chartData = points.map((p) => ({
    predicted: +(p.predicted * 100).toFixed(1),
    actual: +(p.actual * 100).toFixed(1),
    perfect: +(p.predicted * 100).toFixed(1),
    n: p.n,
  }));

  return (
    <div className="h-[320px] w-full">
      <ResponsiveContainer>
        <LineChart
          data={chartData}
          margin={{ top: 8, right: 12, bottom: 4, left: -16 }}
        >
          <CartesianGrid stroke="#1b222d" strokeDasharray="3 3" />
          <XAxis
            dataKey="predicted"
            type="number"
            domain={[0, 100]}
            tickFormatter={(v) => `${v}%`}
            stroke="#59647a"
            fontSize={11}
            label={{
              value: "what the model predicted",
              position: "insideBottom",
              offset: -2,
              fill: "#59647a",
              fontSize: 11,
            }}
          />
          <YAxis
            type="number"
            domain={[0, 100]}
            tickFormatter={(v) => `${v}%`}
            stroke="#59647a"
            fontSize={11}
          />
          <Tooltip
            contentStyle={{
              background: "#10151d",
              border: "1px solid #242d3a",
              borderRadius: 8,
              fontSize: 12,
            }}
            labelStyle={{ color: "#8a94a6" }}
            formatter={(value, name) => [
              `${value}%`,
              name === "actual" ? "actually happened" : "perfect calibration",
            ]}
            labelFormatter={(v) => `predicted ${v}%`}
          />
          <Line
            dataKey="perfect"
            stroke="#39424f"
            strokeDasharray="6 4"
            dot={false}
            strokeWidth={1.5}
            isAnimationActive={false}
          />
          <Line
            dataKey="actual"
            stroke="#00e589"
            strokeWidth={2.5}
            dot={{ r: 3.5, fill: "#00e589", strokeWidth: 0 }}
            isAnimationActive={false}
          />
        </LineChart>
      </ResponsiveContainer>
    </div>
  );
}
