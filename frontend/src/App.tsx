"use client";

import { useEffect, useState } from "react";
import { FeaturesSection } from "@/components/features-section";
import { Navbar } from "@/components/navbar";
import { PrivateRepoSection } from "@/components/private-repo-section";
import { OrbitalHeroSection } from "@/components/ui/orbital-hero-section";

type Theme = "dark" | "light";

function getInitialTheme(): Theme {
  if (typeof window === "undefined") return "dark";
  const stored = window.localStorage.getItem("chronodoc-theme");
  if (stored === "light" || stored === "dark") return stored;
  return "dark";
}

// Tracks narrow viewport breakpoint for responsive hero layout
function useNarrow(query = "(max-width: 767px)") {
  const [narrow, setNarrow] = useState(false);
  useEffect(() => {
    const m = window.matchMedia(query);
    const sync = () => setNarrow(m.matches);
    sync();
    m.addEventListener("change", sync);
    return () => m.removeEventListener("change", sync);
  }, [query]);
  return narrow;
}

export default function App() {
  const narrow = useNarrow();
  const [theme, setTheme] = useState<Theme>(getInitialTheme);

  useEffect(() => {
    document.documentElement.classList.toggle("dark", theme === "dark");
    window.localStorage.setItem("chronodoc-theme", theme);
  }, [theme]);

  return (
    <main className="min-h-screen bg-[#f6f3ec] text-zinc-950 dark:bg-black dark:text-white">
      <Navbar
        theme={theme}
        onToggleTheme={() =>
          setTheme((prev) => (prev === "dark" ? "light" : "dark"))
        }
      />
      <section className="relative min-h-[100svh] w-full bg-[#f6f3ec] md:min-h-screen dark:bg-black">
        <OrbitalHeroSection
          theme={theme}
          focus={narrow ? [0.5, 0.86] : [0.74, 0.48]}
          scrim={narrow ? "top" : "left"}
          scrimStrength={narrow ? 0.94 : 0.92}
          viewRadius={narrow ? 2.1 : 3.1}
          lead={narrow ? 0.05 : 0.12}
          glow={narrow ? 0.5 : 1}
        >
          <div className="flex h-full min-h-[100svh] items-start px-6 pt-20 sm:px-10 md:min-h-screen md:items-center md:pt-12 lg:px-20">
            <div className="max-w-[34rem] md:ml-15 md:-mt-5">
              <h1 className="text-[2.5rem] font-light leading-[1.05] tracking-[-0.03em] text-zinc-950 sm:text-6xl lg:text-[4.25rem] dark:text-white">
                Code changes.
                <br />
                Docs follow.
              </h1>

              <p className="mt-6 max-w-md text-[0.95rem] leading-relaxed text-zinc-600 md:mt-7 dark:text-white/60">
                Chronodoc tracks your repository and updates the docs
                automatically, in a shared workspace your whole team can edit
                together.
              </p>

              <div className="mt-8 flex flex-wrap items-center md:mt-10">
                <a
                  href="#"
                  className="rounded-full bg-[linear-gradient(115deg,#8f0000_0%,#5c0048_38%,#0d0038_65%,#0008c4_100%)] px-8 py-4 text-base font-semibold text-white shadow-[0_0_16px_rgba(143,0,0,0.35),0_0_20px_rgba(0,8,196,0.25)] transition hover:brightness-115"
                >
                  Get started
                </a>
              </div>
            </div>
          </div>
        </OrbitalHeroSection>
      </section>
      <FeaturesSection />
      <PrivateRepoSection />
    </main>
  );
}
