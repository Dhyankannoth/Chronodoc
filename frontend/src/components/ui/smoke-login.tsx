/**
 * Smoke Login. Designed & built by Aakash Mehra.
 * Adapted for Chronodoc OAuth-only sign-in (GitHub & Google).
 */
"use client";

import {
  useEffect,
  useRef,
  useState,
  type ButtonHTMLAttributes,
  type CSSProperties,
  type ReactNode,
} from "react";
import { AnimatePresence, motion, useReducedMotion } from "motion/react";
import { ArrowLeft, LoaderCircle, Moon, Sun } from "lucide-react";
import { cn } from "@/lib/utils";

export type SmokeLoginProvider = "github" | "google";
type Theme = "light" | "dark";

export type SmokeLoginProps = {
  title?: string;
  subtitle?: string;
  onProviderSignIn?: (provider: SmokeLoginProvider) => void | Promise<void>;
  onBack?: () => void;
  defaultTheme?: Theme;
  className?: string;
  /** Small print under the buttons. */
  footer?: ReactNode;
};

const wait = (ms: number) => new Promise((r) => setTimeout(r, ms)) as Promise<void>;

const THEMES: Record<Theme, Record<string, string>> = {
  light: {
    "--bg": "#f6f3ec",
    "--paper": "#faf8f3",
    "--sheet": "#ece8de",
    "--ink": "#09090b",
    "--muted": "#52525b",
    "--line": "#e4e4e7",
    "--field": "#ffffff",
    "--accent": "#5c0048",
    "--btn": "#09090b",
    "--btn-ink": "#ffffff",
    "--grain-blend": "multiply",
  },
  dark: {
    "--bg": "#000000",
    "--paper": "#09090b",
    "--sheet": "#141418",
    "--ink": "#ffffff",
    "--muted": "#a1a1aa",
    "--line": "#27272a",
    "--field": "#111114",
    "--accent": "#3f7dff",
    "--btn": "#ffffff",
    "--btn-ink": "#09090b",
    "--grain-blend": "soft-light",
  },
};

const GRAIN =
  "url(\"data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='180' height='180'%3E%3Cfilter id='n'%3E%3CfeTurbulence type='fractalNoise' baseFrequency='.8' numOctaves='3' stitchTiles='stitch'/%3E%3CfeColorMatrix values='0 0 0 0 .5 0 0 0 0 .5 0 0 0 0 .5 0 0 0 .6 0'/%3E%3C/filter%3E%3Crect width='100%25' height='100%25' filter='url(%23n)'/%3E%3C/svg%3E\")";

export function SmokeLogin({
  title = "Welcome back",
  subtitle = "Sign in with GitHub or Google to continue.",
  onProviderSignIn = () => wait(1400),
  onBack,
  defaultTheme = "dark",
  className,
  footer,
}: SmokeLoginProps) {
  const [theme, setTheme] = useState(defaultTheme);
  const [busy, setBusy] = useState<null | SmokeLoginProvider>(null);
  const reduce = useReducedMotion();
  const dark = theme === "dark";

  const provider = async (p: SmokeLoginProvider) => {
    if (busy) return;
    setBusy(p);
    try {
      await onProviderSignIn(p);
    } finally {
      setBusy(null);
    }
  };

  // Each block drifts up out of a blur, one after another.
  const rise = (i: number) => ({
    initial: reduce ? { opacity: 0 } : { opacity: 0, y: 10, filter: "blur(10px)" },
    animate: { opacity: 1, y: 0, filter: "blur(0px)" },
    transition: { duration: 0.9, delay: 0.15 + i * 0.07, ease: [0.22, 1, 0.36, 1] as const },
  });

  return (
    <div
      style={THEMES[theme] as CSSProperties}
      className={cn(
        "relative grid min-h-dvh w-full grid-cols-[minmax(0,1fr)] gap-3 overflow-x-clip bg-[var(--bg)] p-3 font-sans text-[var(--ink)] transition-colors duration-700 lg:grid-cols-[1.08fr_1fr]",
        className,
      )}
    >
      {/* Paper tooth across the whole page. */}
      <div
        aria-hidden
        className="pointer-events-none absolute inset-0 z-0 opacity-40"
        style={{ backgroundImage: GRAIN, mixBlendMode: "var(--grain-blend)" as CSSProperties["mixBlendMode"] }}
      />

      {/* ---- left: the smoke, on a small stack of paper ---- */}
      <section className="relative z-[1] min-h-[42vh] lg:min-h-0">
        <div aria-hidden className="absolute inset-0 rotate-[-1.4deg] rounded-[28px] bg-[var(--sheet)] shadow-[0_1px_2px_rgb(0_0_0/0.06)] transition-colors duration-700" />
        <div aria-hidden className="absolute inset-0 rotate-[0.9deg] rounded-[28px] bg-[var(--paper)] shadow-[0_1px_2px_rgb(0_0_0/0.06),0_8px_24px_-12px_rgb(0_0_0/0.18)] transition-colors duration-700" />
        <div className="relative h-full overflow-hidden rounded-[28px] bg-[var(--paper)] shadow-[0_1px_0_rgb(255_255_255/0.6)_inset,0_1px_2px_rgb(0_0_0/0.08),0_24px_48px_-24px_rgb(0_0_0/0.35)] transition-colors duration-700">
          <SmokeCanvas dark={dark} />
          <div
            aria-hidden
            className="pointer-events-none absolute inset-0 opacity-60"
            style={{ backgroundImage: GRAIN, mixBlendMode: "var(--grain-blend)" as CSSProperties["mixBlendMode"] }}
          />

          {onBack && (
            <motion.div {...rise(0)} className="absolute left-4 top-4 sm:left-6 sm:top-6">
              <button
                type="button"
                onClick={onBack}
                aria-label="Back to home"
                className="flex h-9 cursor-pointer items-center gap-1.5 rounded-full border border-[var(--line)] bg-[var(--field)]/90 pl-2.5 pr-3.5 text-[13px] font-medium text-[var(--ink)] shadow-[0_1px_2px_rgb(0_0_0/0.08)] backdrop-blur-sm transition-[transform,background-color,border-color] duration-300 hover:border-[var(--muted)]/50 active:scale-95 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--accent)]"
              >
                <ArrowLeft className="size-4" aria-hidden="true" />
                <span>Back</span>
              </button>
            </motion.div>
          )}

          <motion.div {...rise(1)} className="absolute inset-x-6 bottom-6 hidden max-w-[22rem] sm:block">
            <p className="text-[28px] font-medium leading-[1.1] tracking-[-0.035em]">
              Code changes. Docs follow.
            </p>
            <p className="mt-2 text-[13px] text-[var(--muted)]">
              A quieter way into your shared workspace.
            </p>
          </motion.div>
        </div>
      </section>

      {/* ---- right: OAuth sign-in ---- */}
      <section className="relative z-[1] flex items-center justify-center px-5 py-16 sm:px-10">
        <ThemeSwitch theme={theme} onToggle={() => setTheme(dark ? "light" : "dark")} />

        <div className="w-full max-w-[360px]">
          <motion.h1 {...rise(2)} className="text-[34px] font-semibold leading-none tracking-[-0.045em]">
            {title}
          </motion.h1>
          <motion.p {...rise(3)} className="mt-3 text-[15px] text-[var(--muted)]">
            {subtitle}
          </motion.p>

          <motion.div {...rise(4)} className="mt-9 flex flex-col gap-3">
            <button
              type="button"
              onClick={() => provider("github")}
              disabled={!!busy}
              className="group relative flex h-12 w-full cursor-pointer items-center justify-center gap-2.5 rounded-[14px] bg-[linear-gradient(115deg,#8f0000_0%,#5c0048_38%,#0d0038_65%,#0008c4_100%)] text-[15px] font-medium text-white shadow-[0_0_16px_rgba(143,0,0,0.35),0_0_20px_rgba(0,8,196,0.25)] transition hover:brightness-115 active:scale-[0.985] disabled:opacity-80 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--accent)]"
            >
              {busy === "github" ? (
                <LoaderCircle className="size-[18px] animate-spin" />
              ) : (
                <>
                  <GitHubIcon className="size-[18px]" />
                  <span>Continue with GitHub</span>
                </>
              )}
            </button>

            <ProviderButton onClick={() => provider("google")} busy={busy === "google"} disabled={!!busy}>
              <GoogleIcon className="size-[18px]" />
              <span>Continue with Google</span>
            </ProviderButton>
          </motion.div>

          {footer && (
            <motion.div {...rise(5)} className="mt-10 text-center text-[12px] text-[var(--muted)]">
              {footer}
            </motion.div>
          )}
        </div>
      </section>
    </div>
  );
}

function ProviderButton({
  children,
  busy,
  ...props
}: { children: ReactNode; busy: boolean } & ButtonHTMLAttributes<HTMLButtonElement>) {
  return (
    <button
      type="button"
      {...props}
      className="flex h-12 w-full cursor-pointer items-center justify-center gap-2.5 rounded-[14px] border border-[var(--line)] bg-[var(--field)] text-[15px] font-medium shadow-[0_1px_2px_rgb(0_0_0/0.05)] transition-[transform,border-color,background-color] duration-300 hover:border-[var(--muted)]/50 active:scale-[0.985] disabled:opacity-70 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--accent)]"
    >
      {busy ? <LoaderCircle className="size-[18px] animate-spin" /> : children}
    </button>
  );
}

function ThemeSwitch({ theme, onToggle }: { theme: Theme; onToggle: () => void }) {
  const dark = theme === "dark";
  return (
    <button
      type="button"
      onClick={onToggle}
      aria-label={dark ? "Switch to light mode" : "Switch to dark mode"}
      className="absolute right-3 top-3 flex h-9 cursor-pointer items-center gap-2 rounded-full border border-[var(--line)] bg-[var(--field)] pl-2.5 pr-3.5 text-[13px] font-medium shadow-[0_1px_2px_rgb(0_0_0/0.05)] transition-[transform,background-color,border-color] duration-300 active:scale-95 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--accent)] sm:right-6 sm:top-6"
    >
      <span className="relative grid size-4 place-items-center">
        <AnimatePresence initial={false} mode="popLayout">
          <motion.span
            key={theme}
            initial={{ opacity: 0, rotate: -90, scale: 0.6, filter: "blur(4px)" }}
            animate={{ opacity: 1, rotate: 0, scale: 1, filter: "blur(0px)" }}
            exit={{ opacity: 0, rotate: 90, scale: 0.6, filter: "blur(4px)" }}
            transition={{ type: "spring", stiffness: 380, damping: 26 }}
            className="absolute"
          >
            {dark ? <Moon className="size-4" /> : <Sun className="size-4" />}
          </motion.span>
        </AnimatePresence>
      </span>
      {dark ? "Dark" : "Light"}
    </button>
  );
}

/* ---------------------------------------------------------------------------
 * Smoke
 * ------------------------------------------------------------------------- */

// Smoke is all soft gradients, so render small and let the browser upscale it.
const RENDER_SCALE = 0.4;

const VERT = `attribute vec2 a;void main(){gl_Position=vec4(a,0.,1.);}`;

const FRAG = `
precision highp float;
uniform vec2 uRes;
uniform float uTime;
uniform vec2 uMouse;
uniform float uDark;

float hash(vec2 p){ p = fract(p * vec2(234.34, 435.345)); p += dot(p, p + 34.23); return fract(p.x * p.y); }
float noise(vec2 p){
  vec2 i = floor(p), f = fract(p), u = f * f * (3. - 2. * f);
  return mix(mix(hash(i), hash(i + vec2(1, 0)), u.x), mix(hash(i + vec2(0, 1)), hash(i + vec2(1, 1)), u.x), u.y);
}
float fbm(vec2 p){
  float v = 0., a = .5;
  mat2 r = mat2(.8, .6, -.6, .8);
  for (int i = 0; i < 5; i++) { v += a * noise(p); p = r * p * 2.02 + vec2(1.7, 9.2); a *= .5; }
  return v;
}

void main(){
  vec2 uv = gl_FragCoord.xy / uRes;
  float ar = uRes.x / uRes.y;
  vec2 p = vec2(uv.x * ar, uv.y) * 1.25;
  float t = uTime * .07;

  // The pointer stirs a slow eddy into the smoke.
  vec2 d = p - vec2(uMouse.x * ar, uMouse.y) * 1.25;
  float k = exp(-dot(d, d) * 1.6);
  p += vec2(-d.y, d.x) * k * .55;

  // Two rounds of domain warping: the classic recipe for curling, billowing plumes.
  vec2 q = vec2(fbm(p + vec2(0., t)), fbm(p + vec2(5.2, 1.3) - t * .8));
  vec2 r = vec2(fbm(p + 3. * q + vec2(1.7, 9.2) + t * 1.2), fbm(p + 3. * q + vec2(8.3, 2.8) - t));
  float f = fbm(p + 2.6 * r + vec2(t * .4, -t * .3));

  float smoke = smoothstep(.3, .85, f);
  smoke *= smoke;
  float wisp = smoothstep(.55, .75, f) * (1. - smoothstep(.75, .95, f)); // bright rims on the plumes
  float vein = (1. - smoothstep(.0, .045, abs(f - .58))) * smoothstep(.42, .62, r.y); // hero gradient thread along a plume edge

  // Hero section palette: crimson (#8f0000) -> plum (#5c0048) -> cobalt blue (#3f7dff / #0008c4)
  float grad = clamp(uv.x * 0.65 + (1.0 - uv.y) * 0.35 + (r.x - 0.5) * 0.25, 0.0, 1.0);
  vec3 crimson = vec3(0.56, 0.04, 0.06);
  vec3 plum = vec3(0.36, 0.02, 0.30);
  vec3 cobalt = vec3(0.14, 0.34, 0.96);
  vec3 heroTint = mix(mix(crimson, plum, smoothstep(0.0, 0.45, grad)), cobalt, smoothstep(0.45, 1.0, grad));

  // light: deep ink & hero-tinted smoke on warm #f6f3ec paper
  vec3 paper = vec3(.965, .953, .925);
  vec3 lit = mix(paper, mix(vec3(.08, .05, .09), heroTint * 0.45, 0.35), smoke * .9);
  lit = mix(lit, heroTint, vein * .75);
  lit += (1. - smoke) * wisp * .03;

  // dark: deep space black with crimson/plum/cobalt hero plumes
  vec3 night = mix(vec3(.01, .01, .02), vec3(.02, .015, .04), uv.y);
  vec3 drk = night + mix(vec3(.24, .18, .32), heroTint, 0.65) * smoke * .78 + heroTint * wisp * .28;
  drk += mix(heroTint, vec3(0.45, 0.68, 1.0), 0.35) * vein * .95;

  vec3 col = mix(lit, drk, uDark);
  col += (hash(gl_FragCoord.xy + fract(t)) - .5) / 255.; // dither against banding
  gl_FragColor = vec4(col, 1.);
}`;

function SmokeCanvas({ dark }: { dark: boolean }) {
  const ref = useRef<HTMLCanvasElement | null>(null);
  const darkRef = useRef(dark ? 1 : 0);
  const redraw = useRef<() => void>(() => {});

  useEffect(() => {
    const canvas = ref.current;
    const gl = canvas?.getContext("webgl", { antialias: false, alpha: false, depth: false });
    if (!canvas || !gl) return; // The paper colour behind stands in.

    const shader = (type: number, src: string) => {
      const s = gl.createShader(type)!;
      gl.shaderSource(s, src);
      gl.compileShader(s);
      return s;
    };
    const program = gl.createProgram()!;
    gl.attachShader(program, shader(gl.VERTEX_SHADER, VERT));
    gl.attachShader(program, shader(gl.FRAGMENT_SHADER, FRAG));
    gl.linkProgram(program);
    if (!gl.getProgramParameter(program, gl.LINK_STATUS)) return;
    gl.useProgram(program);

    gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer());
    gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), gl.STATIC_DRAW);
    gl.enableVertexAttribArray(0);
    gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 0, 0);
    const uRes = gl.getUniformLocation(program, "uRes");
    const uTime = gl.getUniformLocation(program, "uTime");
    const uMouse = gl.getUniformLocation(program, "uMouse");
    const uDark = gl.getUniformLocation(program, "uDark");

    const reduce = window.matchMedia("(prefers-reduced-motion: reduce)");
    const start = performance.now();
    const mouse = { x: 0.7, y: 0.4, tx: 0.7, ty: 0.4 };
    let shade = darkRef.current;
    let time = 40; // start mid-drift so the first frame is already full of smoke
    let raf = 0;
    let last = 0;

    const draw = () => {
      gl.uniform2f(uRes, canvas.width, canvas.height);
      gl.uniform1f(uTime, time);
      gl.uniform2f(uMouse, mouse.x, mouse.y);
      gl.uniform1f(uDark, shade);
      gl.drawArrays(gl.TRIANGLES, 0, 3);
    };
    const loop = (now: number) => {
      raf = requestAnimationFrame(loop);
      if (now - last < 1000 / 30 - 2) return; // slow smoke doesn't need more than 30fps
      const dt = Math.min((now - last) / 1000, 0.1);
      last = now;
      time = 40 + (now - start) / 1000;
      // Ease the pointer and the theme so both glide rather than snap.
      mouse.x += (mouse.tx - mouse.x) * Math.min(1, dt * 2.2);
      mouse.y += (mouse.ty - mouse.y) * Math.min(1, dt * 2.2);
      shade += (darkRef.current - shade) * Math.min(1, dt * 3.5);
      draw();
    };
    const play = () => {
      cancelAnimationFrame(raf);
      if (reduce.matches) draw();
      else raf = requestAnimationFrame(loop);
    };
    // Under reduced motion there is no loop, so a theme change redraws once.
    redraw.current = () => {
      if (!reduce.matches) return;
      shade = darkRef.current;
      draw();
    };

    const onMove = (e: PointerEvent) => {
      const b = canvas.getBoundingClientRect();
      mouse.tx = (e.clientX - b.left) / b.width;
      mouse.ty = 1 - (e.clientY - b.top) / b.height;
    };

    const ro = new ResizeObserver(() => {
      const s = Math.min(window.devicePixelRatio || 1, 2) * RENDER_SCALE;
      canvas.width = Math.max(1, Math.round(canvas.clientWidth * s));
      canvas.height = Math.max(1, Math.round(canvas.clientHeight * s));
      gl.viewport(0, 0, canvas.width, canvas.height);
      draw();
    });
    ro.observe(canvas);
    canvas.addEventListener("pointermove", onMove);
    reduce.addEventListener("change", play);
    play();

    return () => {
      cancelAnimationFrame(raf);
      ro.disconnect();
      canvas.removeEventListener("pointermove", onMove);
      reduce.removeEventListener("change", play);
    };
  }, []);

  useEffect(() => {
    darkRef.current = dark ? 1 : 0;
    redraw.current();
  }, [dark]);

  return <canvas ref={ref} aria-hidden className="absolute inset-0 size-full" />;
}

/* ---------------------------------------------------------------------------
 * Brand glyphs
 * ------------------------------------------------------------------------- */

type IconProps = { className?: string };

function GoogleIcon({ className }: IconProps) {
  return (
    <svg viewBox="0 0 24 24" aria-hidden className={className}>
      <path fill="#4285F4" d="M22.56 12.25c0-.78-.07-1.53-.2-2.25H12v4.26h5.92c-.26 1.37-1.04 2.53-2.21 3.31v2.77h3.57c2.08-1.92 3.28-4.74 3.28-8.09z" />
      <path fill="#34A853" d="M12 23c2.97 0 5.46-.98 7.28-2.66l-3.57-2.77c-.98.66-2.23 1.06-3.71 1.06-2.86 0-5.29-1.93-6.16-4.53H2.18v2.84C3.99 20.53 7.7 23 12 23z" />
      <path fill="#FBBC05" d="M5.84 14.09c-.22-.66-.35-1.36-.35-2.09s.13-1.43.35-2.09V7.07H2.18C1.43 8.55 1 10.22 1 12s.43 3.45 1.18 4.93l2.85-2.22.81-.62z" />
      <path fill="#EA4335" d="M12 5.38c1.62 0 3.06.56 4.21 1.64l3.15-3.15C17.45 2.09 14.97 1 12 1 7.7 1 3.99 3.47 2.18 7.07l3.66 2.84c.87-2.6 3.3-4.53 6.16-4.53z" />
    </svg>
  );
}

function GitHubIcon({ className }: IconProps) {
  return (
    <svg viewBox="0 0 24 24" aria-hidden fill="currentColor" className={className}>
      <path d="M12 .5C5.65.5.5 5.65.5 12c0 5.08 3.29 9.39 7.86 10.91.57.1.78-.25.78-.55 0-.27-.01-1.17-.02-2.12-3.2.7-3.88-1.36-3.88-1.36-.52-1.33-1.28-1.68-1.28-1.68-1.05-.72.08-.7.08-.7 1.16.08 1.77 1.19 1.77 1.19 1.03 1.76 2.7 1.25 3.36.96.1-.75.4-1.25.73-1.54-2.55-.29-5.24-1.28-5.24-5.68 0-1.25.45-2.28 1.19-3.08-.12-.29-.52-1.46.11-3.04 0 0 .97-.31 3.17 1.18a10.98 10.98 0 0 1 5.78 0c2.2-1.49 3.17-1.18 3.17-1.18.63 1.58.23 2.75.11 3.04.74.8 1.19 1.83 1.19 3.08 0 4.41-2.69 5.38-5.26 5.67.41.36.78 1.06.78 2.13 0 1.54-.01 2.78-.01 3.16 0 .31.21.66.79.55A11.51 11.51 0 0 0 23.5 12C23.5 5.65 18.35.5 12 .5Z" />
    </svg>
  );
}
