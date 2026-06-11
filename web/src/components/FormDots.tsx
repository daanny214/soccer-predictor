const STYLES: Record<string, string> = {
  W: "bg-pitch/20 text-pitch border-pitch/40",
  D: "bg-draw/40 text-mut border-line2",
  L: "bg-loss/15 text-loss border-loss/40",
};

/** Last-five form as W/D/L tiles, oldest first. */
export function FormDots({ form }: { form: string[] }) {
  if (!form.length) return <span className="text-[12px] text-dim">—</span>;
  return (
    <span className="inline-flex gap-1" title={`Recent form: ${form.join(" ")}`}>
      {form.map((r, i) => (
        <span
          key={i}
          className={`num inline-flex h-[18px] w-[18px] items-center justify-center rounded-[5px] border text-[10px] font-semibold ${STYLES[r] ?? STYLES.D}`}
        >
          {r}
        </span>
      ))}
    </span>
  );
}
