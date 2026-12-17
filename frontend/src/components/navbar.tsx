import { useState } from "react";

const NAV_ITEMS = [
  "Workspace",
  "Capabilities",
  "Changelog",
  "Documentation",
] as const;

interface NavbarProps {
  theme: "dark" | "light";
  onToggleTheme: () => void;
  onNavigate?: (path: string) => void;
}

function ThemeToggleButton({
  theme,
  onToggleTheme,
}: {
  theme: "dark" | "light";
  onToggleTheme: () => void;
}) {
  const isDark = theme === "dark";
  return (
    <button
      type="button"
      onClick={onToggleTheme}
      aria-label={isDark ? "Switch to light mode" : "Switch to dark mode"}
      title={isDark ? "Switch to light mode" : "Switch to dark mode"}
      className="flex h-9 w-9 cursor-pointer items-center justify-center rounded-full border border-zinc-200 text-zinc-700 transition-colors hover:border-zinc-300 hover:bg-zinc-100 hover:text-zinc-950 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-zinc-400 dark:border-white/15 dark:text-white/75 dark:hover:border-white/30 dark:hover:bg-white/[0.06] dark:hover:text-white dark:focus-visible:outline-white/40"
    >
      {isDark ? (
        <svg
          aria-hidden="true"
          viewBox="0 0 16 16"
          className="h-4 w-4"
          fill="none"
          stroke="currentColor"
          strokeWidth="1.5"
          strokeLinecap="round"
        >
          <circle cx="8" cy="8" r="3" />
          <path d="M8 1.75v1.5M8 12.75v1.5M1.75 8h1.5M12.75 8h1.5M3.6 3.6l1.05 1.05M11.35 11.35l1.05 1.05M12.4 3.6l-1.05 1.05M4.65 11.35 3.6 12.4" />
        </svg>
      ) : (
        <svg
          aria-hidden="true"
          viewBox="0 0 16 16"
          className="h-4 w-4"
          fill="none"
          stroke="currentColor"
          strokeWidth="1.5"
          strokeLinecap="round"
          strokeLinejoin="round"
        >
          <path d="M13.25 9.6A5.5 5.5 0 0 1 6.4 2.75a5.5 5.5 0 1 0 6.85 6.85Z" />
        </svg>
      )}
    </button>
  );
}

export function Navbar({ theme, onToggleTheme, onNavigate }: NavbarProps) {
  const [menuOpen, setMenuOpen] = useState(false);

  return (
    <header className="fixed inset-x-0 top-0 z-30">
      <div className="flex h-16 w-full items-center justify-between px-6 sm:px-10">
        <div className="flex items-center gap-10 md:ml-5">
          <button
            type="button"
            onClick={() => onNavigate?.("/")}
            className="flex cursor-pointer items-center gap-2.5 rounded-md text-sm font-medium text-zinc-950 transition-colors hover:text-zinc-700 focus-visible:outline-2 focus-visible:outline-offset-4 focus-visible:outline-zinc-400 dark:text-white dark:hover:text-white/80 dark:focus-visible:outline-white/40"
          >
            <svg
              aria-hidden="true"
              viewBox="0 0 16 16"
              className="h-4 w-4 text-zinc-800 dark:text-white/80"
              fill="none"
            >
              <circle cx="8" cy="8" r="6" stroke="currentColor" strokeWidth="1.4" />
              <circle cx="8" cy="8" r="2" fill="currentColor" />
            </svg>
            <span>Chronodoc</span>
          </button>

          <nav aria-label="Primary" className="hidden items-center gap-7 md:flex">
            {NAV_ITEMS.map((label) => (
              <button
                key={label}
                type="button"
                className="cursor-pointer rounded-md text-sm font-normal text-zinc-600 transition-colors hover:text-zinc-950 focus-visible:outline-2 focus-visible:outline-offset-4 focus-visible:outline-zinc-400 dark:text-white/60 dark:hover:text-white dark:focus-visible:outline-white/40"
              >
                {label}
              </button>
            ))}
          </nav>
        </div>

        <div className="hidden items-center gap-3 md:flex">
          <ThemeToggleButton theme={theme} onToggleTheme={onToggleTheme} />
          <button
            type="button"
            onClick={() => onNavigate?.("/login")}
            className="cursor-pointer rounded-full bg-[linear-gradient(115deg,#8f0000_0%,#5c0048_38%,#0d0038_65%,#0008c4_100%)] px-5 py-2 text-sm font-semibold text-white shadow-[0_0_14px_rgba(143,0,0,0.35),0_0_18px_rgba(0,8,196,0.25)] transition hover:brightness-115 focus-visible:outline-2 focus-visible:outline-offset-4 focus-visible:outline-zinc-400 dark:focus-visible:outline-white/40"
          >
            Sign in
          </button>
        </div>

        <div className="flex items-center gap-2 md:hidden">
          <ThemeToggleButton theme={theme} onToggleTheme={onToggleTheme} />
          <button
            type="button"
            aria-expanded={menuOpen}
            aria-label={menuOpen ? "Close menu" : "Open menu"}
            onClick={() => setMenuOpen((prev) => !prev)}
            className="flex h-9 w-9 cursor-pointer items-center justify-center rounded-lg border border-zinc-200 text-zinc-800 transition-colors hover:border-zinc-300 hover:text-zinc-950 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-zinc-400 dark:border-white/15 dark:text-white/80 dark:hover:border-white/25 dark:hover:text-white dark:focus-visible:outline-white/40"
          >
            <svg
              aria-hidden="true"
              viewBox="0 0 16 16"
              className="h-4 w-4"
              fill="none"
              stroke="currentColor"
              strokeWidth="1.5"
              strokeLinecap="round"
            >
              {menuOpen ? (
                <>
                  <path d="M4 4l8 8" />
                  <path d="M12 4l-8 8" />
                </>
              ) : (
                <>
                  <path d="M2.5 5.5h11" />
                  <path d="M2.5 10.5h11" />
                </>
              )}
            </svg>
          </button>
        </div>
      </div>

      {menuOpen && (
        <div className="border-y border-stone-200 bg-[#f6f3ec] px-6 py-4 dark:border-white/[0.08] dark:bg-black md:hidden">
          <nav aria-label="Mobile" className="flex flex-col gap-1">
            {NAV_ITEMS.map((label) => (
              <button
                key={label}
                type="button"
                onClick={() => setMenuOpen(false)}
                className="flex h-9 cursor-pointer items-center rounded-lg px-2 text-left text-sm text-zinc-700 transition-colors hover:bg-zinc-100 hover:text-zinc-950 dark:text-white/70 dark:hover:bg-white/[0.05] dark:hover:text-white"
              >
                {label}
              </button>
            ))}
          </nav>
          <div className="mt-4 border-t border-zinc-200 pt-4 dark:border-white/[0.08]">
            <button
              type="button"
              onClick={() => {
                setMenuOpen(false);
                onNavigate?.("/login");
              }}
              className="cursor-pointer rounded-full bg-[linear-gradient(115deg,#8f0000_0%,#5c0048_38%,#0d0038_65%,#0008c4_100%)] px-5 py-2 text-sm font-semibold text-white shadow-[0_0_14px_rgba(143,0,0,0.35),0_0_18px_rgba(0,8,196,0.25)] transition hover:brightness-115"
            >
              Sign in
            </button>
          </div>
        </div>
      )}
    </header>
  );
}
