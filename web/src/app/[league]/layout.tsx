import { notFound } from "next/navigation";
import { LEAGUES, getLeague } from "@/lib/leagues";

/** One static branch per league; anything else 404s at build time. */
export function generateStaticParams() {
  return LEAGUES.map((l) => ({ league: l.slug }));
}

export const dynamicParams = false;

export default async function LeagueLayout({
  children,
  params,
}: {
  children: React.ReactNode;
  params: Promise<{ league: string }>;
}) {
  const { league } = await params;
  if (!getLeague(league)) notFound();
  return children;
}
