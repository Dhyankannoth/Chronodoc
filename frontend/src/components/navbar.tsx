import { useState } from "react";

const NAV_ITEMS = [
  "Workspace",
  "Capabilities",
  "Changelog",
  "Documentation",
] as const;

export function Navbar() {
  const [menuOpen, setMenuOpen] = useState(false);

  return (
    <header className="fixed inset-x-0 top-0 z-30">
      <div className="flex h-16 w-full items-center justify-between px-6 sm:px-10">
        <div className="flex items-center gap-10 md:ml-5">
          <button
            type="button"
            className="flex cursor-pointer items-center gap-2.5 rounded-md text-sm font-medium text-white transition-colors hover:text-white/80 focus-visible:outline-2 focus-visible:outline-offset-4 focus-visible:outline-white/40"
          >
            <svg
              aria-hidden="true"
              viewBox="0 0 16 16"
              className="h-4 w-4 text-white/80"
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
                className="cursor-pointer rounded-md text-sm font-normal text-white/60 transition-colors hover:text-white focus-visible:outline-2 focus-visible:outline-offset-4 focus-visible:outline-white/40"
              >
                {label}
              </button>
            ))}
          </nav>
        </div>

        <div className="hidden items-center md:flex">
          <button
            type="button"
            className="cursor-pointer rounded-md text-sm font-normal text-white/70 transition-colors hover:text-white focus-visible:outline-2 focus-visible:outline-offset-4 focus-visible:outline-white/40"
          >
            Sign in
          </button>
        </div>

        <button
          type="button"
          aria-expanded={menuOpen}
          aria-label={menuOpen ? "Close menu" : "Open menu"}
          onClick={() => setMenuOpen((prev) => !prev)}
          className="flex h-9 w-9 cursor-pointer items-center justify-center rounded-lg border border-white/15 text-white/80 transition-colors hover:border-white/25 hover:text-white focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-white/40 md:hidden"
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

      {menuOpen && (
        <div className="border-y border-white/[0.08] bg-black px-6 py-4 md:hidden">
          <nav aria-label="Mobile" className="flex flex-col gap-1">
            {NAV_ITEMS.map((label) => (
              <button
                key={label}
                type="button"
                onClick={() => setMenuOpen(false)}
                className="flex h-9 cursor-pointer items-center rounded-lg px-2 text-left text-sm text-white/70 transition-colors hover:bg-white/[0.05] hover:text-white"
              >
                {label}
              </button>
            ))}
          </nav>
          <div className="mt-4 border-t border-white/[0.08] pt-4">
            <button
              type="button"
              onClick={() => setMenuOpen(false)}
              className="cursor-pointer text-sm text-white/70 transition-colors hover:text-white"
            >
              Sign in
            </button>
          </div>
        </div>
      )}
    </header>
  );
}
