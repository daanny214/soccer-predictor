import type { MetadataRoute } from "next";
import { requireLeagueData } from "@/lib/data";
import { GENERATED_AT, LEAGUES } from "@/lib/leagues";
import { slugify } from "@/lib/format";

const BASE = "https://dannystats.vercel.app";

export default function sitemap(): MetadataRoute.Sitemap {
  const lastModified = new Date(GENERATED_AT);

  const statics = [
    { path: "", priority: 1.0 },
    { path: "/how-it-works", priority: 0.5 },
    { path: "/responsible", priority: 0.3 },
  ].map(({ path, priority }) => ({
    url: `${BASE}${path}`,
    lastModified,
    priority,
  }));

  const perLeague = LEAGUES.flatMap((l) => {
    const d = requireLeagueData(l.slug);
    return [
      { url: `${BASE}/${l.slug}`, lastModified, priority: 0.9 },
      { url: `${BASE}/${l.slug}/fixtures`, lastModified, priority: 0.9 },
      { url: `${BASE}/${l.slug}/forecast`, lastModified, priority: 0.9 },
      { url: `${BASE}/${l.slug}/track-record`, lastModified, priority: 0.6 },
      // the "[team] vs [team] prediction" SEO targets
      ...d.fixtures.map((f) => ({
        url: `${BASE}/${l.slug}/match/${f.id}`,
        lastModified,
        priority: 0.8,
      })),
      ...d.ratings.map((r) => ({
        url: `${BASE}/${l.slug}/team/${slugify(r.team)}`,
        lastModified,
        priority: 0.6,
      })),
    ];
  });

  return [...statics, ...perLeague];
}
