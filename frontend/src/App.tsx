"use client";

import { useEffect, useRef, useState } from "react";
import { AnimatePresence, motion, useReducedMotion } from "motion/react";
import { AuthPage } from "@/components/auth-page";
import { FeaturesSection } from "@/components/features-section";
import { Navbar } from "@/components/navbar";
import { PrivateRepoSection } from "@/components/private-repo-section";
import { OrbitalHeroSection } from "@/components/ui/orbital-hero-section";
import {
  AuthPageSkeleton,
  HomePageSkeleton,
} from "@/components/ui/route-skeleton";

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
  const reduce = useReducedMotion();
  const [theme, setTheme] = useState<Theme>(getInitialTheme);
  const [pathname, setPathname] = useState<string>(() =>
    typeof window !== "undefined" ? window.location.pathname : "/"
  );
  const [pendingRoute, setPendingRoute] = useState<string | null>(null);
  const transitionTimerRef = useRef<number | null>(null);

  useEffect(() => {
    document.documentElement.classList.toggle("dark", theme === "dark");
    window.localStorage.setItem("chronodoc-theme", theme);
  }, [theme]);

  useEffect(() => {
    const onPopState = () => {
      if (transitionTimerRef.current !== null) {
        window.clearTimeout(transitionTimerRef.current);
        transitionTimerRef.current = null;
      }
      setPendingRoute(null);
      setPathname(window.location.pathname);
    };
    window.addEventListener("popstate", onPopState);
    return () => {
      window.removeEventListener("popstate", onPopState);
      if (transitionTimerRef.current !== null) {
        window.clearTimeout(transitionTimerRef.current);
      }
    };
  }, []);

  const navigate = (to: string) => {
    if (window.location.pathname === to) return;
    if (transitionTimerRef.current !== null) {
      window.clearTimeout(transitionTimerRef.current);
    }

    window.history.pushState({}, "", to);
    window.scrollTo(0, 0);

    if (reduce) {
      setPathname(to);
      setPendingRoute(null);
      return;
    }

    setPendingRoute(to);
    transitionTimerRef.current = window.setTimeout(() => {
      setPathname(to);
      setPendingRoute(null);
      transitionTimerRef.current = null;
    }, 220);
  };

  const isAuthRoute = pathname === "/login" || pathname === "/signup";
  const isPendingAuth = pendingRoute === "/login" || pendingRoute === "/signup";

  return (
    <AnimatePresence mode="wait">
      {pendingRoute !== null ? (
        <motion.div
          key="route-skeleton"
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          exit={{ opacity: 0 }}
          transition={{ delay: 0.0005, duration: 0.15, ease: [0.22, 1, 0.36, 1] }}
        >
          {isPendingAuth ? <AuthPageSkeleton /> : <HomePageSkeleton />}
        </motion.div>
      ) : isAuthRoute ? (
        <motion.div
          key="auth"
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          exit={{ opacity: 0 }}
          transition={
            reduce
              ? { duration: 0.01 }
              : { delay: 0.0005, duration: 0.45, ease: [0.22, 1, 0.36, 1] }
          }
        >
          <AuthPage
            initialMode={pathname === "/signup" ? "signup" : "login"}
            onNavigate={navigate}
          />
        </motion.div>
      ) : (
        <motion.main
          key="home"
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          exit={{ opacity: 0 }}
          transition={
            reduce
              ? { duration: 0.01 }
              : { delay: 0.0005, duration: 0.35, ease: [0.22, 1, 0.36, 1] }
          }
          className="min-h-screen bg-[#f6f3ec] text-zinc-950 dark:bg-black dark:text-white"
        >
          <Navbar
            theme={theme}
            onToggleTheme={() =>
              setTheme((prev) => (prev === "dark" ? "light" : "dark"))
            }
            onNavigate={navigate}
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
                  href="/login"
                  onClick={(e) => {
                    e.preventDefault();
                    navigate("/login");
                  }}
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
        </motion.main>
      )}
    </AnimatePresence>
  );
}
