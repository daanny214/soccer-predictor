import { ImageResponse } from "next/og";
import { getLeagueData } from "@/lib/data";
import { fifaCode } from "@/lib/format";

export const size = { width: 1200, height: 630 };
export const contentType = "image/png";
export const alt = "Match prediction";

export default async function OGImage({
  params,
}: {
  params: Promise<{ league: string; id: string }>;
}) {
  const { league, id } = await params;
  const f = getLeagueData(league)?.getFixture(id);

  const pctText = (p: number) => `${Math.round(p * 100)}%`;

  return new ImageResponse(
    (
      <div
        style={{
          width: "100%",
          height: "100%",
          display: "flex",
          flexDirection: "column",
          justifyContent: "space-between",
          background: "#06080b",
          padding: 64,
          fontFamily: "sans-serif",
        }}
      >
        <div
          style={{
            display: "flex",
            justifyContent: "space-between",
            alignItems: "center",
          }}
        >
          <div style={{ display: "flex", fontSize: 34, fontWeight: 700 }}>
            <span style={{ color: "#e9edf3" }}>Danny</span>
            <span style={{ color: "#00e589" }}>Stats</span>
          </div>
          <span style={{ fontSize: 24, color: "#8a94a6" }}>
            {f ? `Matchday ${f.matchday}` : "DannyStats"}
          </span>
        </div>

        {f && (
          <div style={{ display: "flex", flexDirection: "column", gap: 40 }}>
            <div
              style={{
                display: "flex",
                alignItems: "center",
                justifyContent: "space-between",
              }}
            >
              <div
                style={{
                  display: "flex",
                  flexDirection: "column",
                  width: 480,
                  gap: 6,
                }}
              >
                <span style={{ fontSize: 30, color: "#59647a" }}>
                  {fifaCode(f.home)}
                </span>
                <span
                  style={{ fontSize: 54, fontWeight: 700, color: "#e9edf3" }}
                >
                  {f.home}
                </span>
              </div>
              <span style={{ fontSize: 34, color: "#59647a" }}>vs</span>
              <div
                style={{
                  display: "flex",
                  flexDirection: "column",
                  alignItems: "flex-end",
                  width: 480,
                  gap: 6,
                }}
              >
                <span style={{ fontSize: 30, color: "#59647a" }}>
                  {fifaCode(f.away)}
                </span>
                <span
                  style={{
                    fontSize: 54,
                    fontWeight: 700,
                    color: "#e9edf3",
                    textAlign: "right",
                  }}
                >
                  {f.away}
                </span>
              </div>
            </div>

            <div
              style={{ display: "flex", flexDirection: "column", gap: 18 }}
            >
              <div
                style={{
                  display: "flex",
                  width: "100%",
                  height: 22,
                  gap: 6,
                }}
              >
                <div
                  style={{
                    width: `${f.probs.home * 100}%`,
                    background: "#00e589",
                    borderRadius: 11,
                  }}
                />
                <div
                  style={{
                    width: `${f.probs.draw * 100}%`,
                    background: "#39424f",
                    borderRadius: 11,
                  }}
                />
                <div
                  style={{
                    width: `${f.probs.away * 100}%`,
                    background: "#58a6ff",
                    borderRadius: 11,
                  }}
                />
              </div>
              <div
                style={{
                  display: "flex",
                  justifyContent: "space-between",
                  fontSize: 32,
                  fontWeight: 700,
                }}
              >
                <span style={{ color: "#00e589" }}>
                  {pctText(f.probs.home)}
                </span>
                <span style={{ color: "#8a94a6" }}>
                  draw {pctText(f.probs.draw)}
                </span>
                <span style={{ color: "#58a6ff" }}>
                  {pctText(f.probs.away)}
                </span>
              </div>
            </div>
          </div>
        )}

        <div
          style={{
            display: "flex",
            justifyContent: "space-between",
            fontSize: 22,
            color: "#59647a",
          }}
        >
          <span>Model probabilities · not betting advice</span>
          <span>Estimates, not guarantees · 18+</span>
        </div>
      </div>
    ),
    { ...size }
  );
}
