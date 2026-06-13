import type { Metadata } from "next";
import { Archivo, IBM_Plex_Mono } from "next/font/google";
import { Nav } from "@/components/Nav";
import { Footer } from "@/components/Footer";
import { LiveProvider } from "@/components/LiveProvider";
import { data } from "@/lib/data";
import "./globals.css";

const archivo = Archivo({
  subsets: ["latin"],
  variable: "--font-archivo",
});

const plexMono = IBM_Plex_Mono({
  subsets: ["latin"],
  weight: ["400", "500", "600"],
  variable: "--font-plex-mono",
});

export const metadata: Metadata = {
  metadataBase: new URL("https://dannystats.vercel.app"),
  title: {
    default: "DannyStats — World Cup 2026 probability forecasts",
    template: "%s · DannyStats",
  },
  description:
    "Honest, data-driven probability forecasts for every 2026 FIFA World Cup match — powered by Elo ratings and 50,000 tournament simulations, with a published track record. Estimates, not guarantees.",
  openGraph: {
    siteName: "DannyStats",
    type: "website",
    url: "/",
  },
  twitter: {
    card: "summary_large_image",
  },
};

export default function RootLayout({
  children,
}: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="en" className={`${archivo.variable} ${plexMono.variable}`}>
      {/* suppressHydrationWarning: browser extensions (e.g. ColorZilla)
          inject attributes into <body> before React hydrates */}
      <body className="font-sans antialiased" suppressHydrationWarning>
        <Nav />
        <LiveProvider>
          <main className="mx-auto max-w-6xl px-4 sm:px-6">{children}</main>
        </LiveProvider>
        <Footer
          generatedAt={data.generated_at}
          modelVersion={data.model_version}
        />
      </body>
    </html>
  );
}
