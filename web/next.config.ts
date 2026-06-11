import type { NextConfig } from "next";
import path from "path";

const nextConfig: NextConfig = {
  // predictions.json lives at the repo root, one level above web/
  turbopack: { root: path.join(__dirname, "..") },
  outputFileTracingRoot: path.join(__dirname, ".."),
};

export default nextConfig;
