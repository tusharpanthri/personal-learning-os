"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";

const LINKS = [
  { href: "/library", label: "Library" },
  { href: "/chat", label: "Chat" },
  { href: "/study", label: "Study Aids" },
];

export function NavBar() {
  const pathname = usePathname();

  return (
    <header className="border-b-[3px] border-ink bg-paper">
      <div className="mx-auto flex max-w-5xl items-center justify-between px-6 py-5">
        <Link href="/library" className="flex items-center gap-2 font-display text-xl font-bold uppercase tracking-tight">
          <span className="inline-block h-4 w-4 rotate-6 border-2 border-ink bg-yellow" />
          Learning OS
        </Link>
        <nav className="flex gap-2">
          {LINKS.map((link) => {
            const active = pathname?.startsWith(link.href);
            return (
              <Link
                key={link.href}
                href={link.href}
                className={`rounded-full border-2 border-ink px-4 py-1.5 font-display text-sm font-bold uppercase tracking-wide transition-all ${
                  active
                    ? "-translate-y-0.5 bg-coral text-ink shadow-brutal-sm"
                    : "bg-surface text-ink hover:-translate-y-0.5 hover:shadow-brutal-sm"
                }`}
              >
                {link.label}
              </Link>
            );
          })}
        </nav>
      </div>
    </header>
  );
}
