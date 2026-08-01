import { ImageResponse } from "next/og";

export const size = { width: 1200, height: 630 };
export const contentType = "image/png";
export const alt = "DannyStats — honest probabilities for football's top leagues";

export default function OGImage() {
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
          padding: 72,
          fontFamily: "sans-serif",
        }}
      >
        <div style={{ display: "flex", alignItems: "center", gap: 22 }}>
          <div
            style={{
              width: 64,
              height: 64,
              borderRadius: 16,
              background: "#00e589",
              display: "flex",
              alignItems: "flex-end",
              justifyContent: "center",
              gap: 6,
              paddingBottom: 12,
            }}
          >
            <div style={{ width: 9, height: 16, borderRadius: 3, background: "#04130c" }} />
            <div style={{ width: 9, height: 26, borderRadius: 3, background: "#04130c" }} />
            <div style={{ width: 9, height: 38, borderRadius: 3, background: "#04130c" }} />
          </div>
          <div style={{ display: "flex", fontSize: 52, fontWeight: 700 }}>
            <span style={{ color: "#e9edf3" }}>Danny</span>
            <span style={{ color: "#00e589" }}>Stats</span>
          </div>
        </div>

        <div
          style={{
            display: "flex",
            flexDirection: "column",
            fontSize: 72,
            fontWeight: 700,
            color: "#e9edf3",
            lineHeight: 1.1,
          }}
        >
          <span>Honest probabilities for</span>
          <span style={{ display: "flex", gap: 18 }}>
            <span style={{ color: "#00e589" }}>every match</span>
            <span>of the season.</span>
          </span>
        </div>

        <div
          style={{
            display: "flex",
            justifyContent: "space-between",
            fontSize: 24,
            color: "#8a94a6",
          }}
        >
          <span>TOP FOOTBALL LEAGUES · SEASON SIMULATIONS</span>
          <span>Estimates, not guarantees · 18+</span>
        </div>
      </div>
    ),
    { ...size }
  );
}
