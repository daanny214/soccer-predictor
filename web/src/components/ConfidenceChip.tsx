import { Activity, Crosshair, Scale, Zap } from "lucide-react";
import { confidenceLabel } from "@/lib/format";

const ICONS: Record<string, typeof Scale> = {
  close_match: Scale,
  slight_favourite: Activity,
  clear_favourite: Crosshair,
  strong_favourite: Zap,
};

export function ConfidenceChip({ confidence }: { confidence: string }) {
  const Icon = ICONS[confidence] ?? Scale;
  const strong = confidence === "strong_favourite";
  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-1 text-[11px] font-semibold ${
        strong
          ? "border-pitch/40 bg-pitch/10 text-pitch"
          : "border-line2 bg-panel2 text-mut"
      }`}
    >
      <Icon size={12} strokeWidth={2.2} />
      {confidenceLabel(confidence)}
    </span>
  );
}
