import Link from "next/link";

/** Brand mark: three rising probability bars on a rounded tile. */
export function LogoMark({ size = 26 }: { size?: number }) {
  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 26 26"
      fill="none"
      aria-hidden="true"
    >
      <rect width="26" height="26" rx="6.5" fill="var(--color-pitch)" />
      <rect x="5" y="14" width="3.6" height="7" rx="1.1" fill="#04130c" />
      <rect x="11.2" y="9.5" width="3.6" height="11.5" rx="1.1" fill="#04130c" />
      <rect x="17.4" y="5" width="3.6" height="16" rx="1.1" fill="#04130c" />
    </svg>
  );
}

export function Logo() {
  return (
    <Link href="/" className="flex items-center gap-2.5 shrink-0">
      <LogoMark />
      <span className="text-[17px] font-extrabold tracking-tight leading-none">
        Danny<span className="text-pitch">Stats</span>
      </span>
    </Link>
  );
}
