import type { MetadataRoute } from "next";
import { data, GROUP_NAMES } from "@/lib/data";
import { slugify } from "@/lib/format";

const BASE = "https://dannystats.vercel.app";

export default function sitemap(): MetadataRoute.Sitemap {
  const lastModified = new Date(data.generated_at);

  const statics = [
    { path: "", priority: 1.0 },
    { path: "/fixtures", priority: 0.9 },
    { path: "/forecast", priority: 0.9 },
    { path: "/track-record", priority: 0.6 },
    { path: "/how-it-works", priority: 0.5 },
    { path: "/responsible", priority: 0.3 },
  ].map(({ path, priority }) => ({
    url: `${BASE}${path}`,
    lastModified,
    priority,
  }));

  const matches = data.fixtures.map((f) => ({
    url: `${BASE}/match/${f.id}`,
    lastModified,
    priority: 0.8, // the "[team] vs [team] prediction" SEO targets
  }));

  const groups = GROUP_NAMES.map((g) => ({
    url: `${BASE}/group/${g}`,
    lastModified,
    priority: 0.6,
  }));

  const teams = data.ratings.map((r) => ({
    url: `${BASE}/team/${slugify(r.team)}`,
    lastModified,
    priority: 0.6,
  }));

  return [...statics, ...matches, ...groups, ...teams];
}
