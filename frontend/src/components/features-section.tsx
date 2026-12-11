import { useRef, useState, type KeyboardEvent, type ReactNode } from "react";

const WAVEFORM_BARS = [
  28, 52, 38, 76, 60, 92, 48, 84, 66, 40, 72, 96, 54, 68, 44, 80, 58, 34, 62, 46,
  30, 56, 70, 36,
];

const PIPELINE_STAGES = [
  { step: "01", label: "Context", detail: "AST graph" },
  { step: "02", label: "Retrieve", detail: "Key symbols" },
  { step: "03", label: "Build", detail: "Window" },
  { step: "04", label: "Generate", detail: "Sections" },
  { step: "05", label: "Validate", detail: "Citations" },
  { step: "06", label: "Refine", detail: "Final doc" },
] as const;

type DocStyleKey = "google" | "meta" | "custom" | "default";

const DOC_STYLES: Record<
  DocStyleKey,
  {
    label: string;
    note: string;
    heading: string;
    body: string;
    tag: string;
  }
> = {
  google: {
    label: "Google-style",
    note: "Inspired by Google developer docs conventions",
    heading: "Verify session tokens",
    body: "Call verifySession() before handling protected routes. Returns a Session object or throws AuthError.",
    tag: "Imperative · Task-first",
  },
  meta: {
    label: "Meta-inspired",
    note: "Inspired by Meta engineering doc conventions",
    heading: "Session verification",
    body: "Context: Edge middleware validates JWTs prior to origin routing. Tradeoff: 15m TTL requires silent refresh.",
    tag: "Context · Tradeoffs",
  },
  custom: {
    label: "Custom org",
    note: "Uploaded ACME Engineering Style Guide v3",
    heading: "AUTH-04: Token Verification",
    body: "Owner: @backend-auth. All endpoints must enforce verifySession() with audit logging enabled.",
    tag: "Org template · Compliance",
  },
  default: {
    label: "Chronodoc default",
    note: "Balanced technical reference format",
    heading: "verifySession(token)",
    body: "Validates JWT signatures against db/schema.ts and attaches the authenticated user to the request context.",
    tag: "Structured · Reference",
  },
};

type VoiceMode = "direct" | "enhanced";

const HIERARCHY_LEVELS = [
  {
    level: "Organization",
    space: "Global Engineering Handbook",
    role: "Org Admin",
    indent: "ps-0",
  },
  {
    level: "Engineering",
    space: "Architecture & RFCs",
    role: "Maintainer",
    indent: "ps-4 sm:ps-6",
  },
  {
    level: "Backend Team",
    space: "Core Services & APIs",
    role: "Editor",
    indent: "ps-8 sm:ps-12",
  },
  {
    level: "Authentication Group",
    space: "Session & Token Flows",
    role: "Owner · Approve",
    indent: "ps-12 sm:ps-18",
  },
] as const;

const CARD_SHELL =
  "overflow-hidden rounded-xl border border-stone-200 bg-[#fbf9f5] dark:border-white/[0.1] dark:bg-[#0a0a0c]";

function VoicePreview() {
  const [voiceMode, setVoiceMode] = useState<VoiceMode>("enhanced");

  return (
    <div className={CARD_SHELL}>
      <div className="flex flex-wrap items-center justify-between gap-2 border-b border-zinc-200 px-4 py-3 dark:border-white/[0.08]">
        <span className="font-mono text-[11px] text-zinc-500 dark:text-white/60">
          Voice capture
        </span>
        <div
          role="tablist"
          aria-label="Voice documentation mode"
          className="inline-flex flex-wrap gap-1 rounded-md border border-zinc-200 bg-zinc-100 p-0.5 dark:border-white/[0.1] dark:bg-black"
        >
          <button
            type="button"
            role="tab"
            aria-selected={voiceMode === "direct"}
            onClick={() => setVoiceMode("direct")}
            className={`min-h-[32px] cursor-pointer rounded px-3 py-1 text-xs font-medium transition-colors motion-reduce:transition-none ${
              voiceMode === "direct"
                ? "bg-white text-zinc-950 shadow-xs dark:bg-white/[0.14] dark:text-white dark:shadow-none"
                : "text-zinc-600 hover:text-zinc-950 dark:text-white/60 dark:hover:text-white"
            }`}
          >
            Direct transcription
          </button>
          <button
            type="button"
            role="tab"
            aria-selected={voiceMode === "enhanced"}
            onClick={() => setVoiceMode("enhanced")}
            className={`min-h-[32px] cursor-pointer rounded px-3 py-1 text-xs font-medium transition-colors motion-reduce:transition-none ${
              voiceMode === "enhanced"
                ? "bg-white text-zinc-950 shadow-xs dark:bg-white/[0.14] dark:text-white dark:shadow-none"
                : "text-zinc-600 hover:text-zinc-950 dark:text-white/60 dark:hover:text-white"
            }`}
          >
            Structured doc
          </button>
        </div>
      </div>

      <div className="flex items-center gap-3 border-b border-zinc-200 bg-zinc-50 px-4 py-3 dark:border-white/[0.08] dark:bg-black/50">
        <svg
          aria-hidden="true"
          viewBox="0 0 16 16"
          className="h-4 w-4 shrink-0 text-zinc-700 dark:text-white/80"
          fill="none"
          stroke="currentColor"
          strokeWidth="1.5"
          strokeLinecap="round"
        >
          <rect x="6" y="2" width="4" height="7" rx="2" />
          <path d="M3.5 7.5a4.5 4.5 0 0 0 9 0" />
          <path d="M8 12v2" />
        </svg>
        <div
          aria-hidden="true"
          className="flex h-6 flex-1 items-center gap-1"
        >
          {WAVEFORM_BARS.map((height, idx) => (
            <span
              key={idx}
              style={{ height: `${height}%` }}
              className={`w-1 flex-1 rounded-full ${
                idx < 14
                  ? "bg-zinc-800 dark:bg-white/80"
                  : "bg-zinc-300 dark:bg-white/25"
              }`}
            />
          ))}
        </div>
        <span className="font-mono text-xs tabular-nums text-zinc-500 dark:text-white/60">
          00:42
        </span>
      </div>

      <div className="p-4">
        {voiceMode === "direct" ? (
          <div className="border-s-2 border-zinc-300 ps-3.5 dark:border-white/25">
            <div className="flex flex-wrap items-center justify-between gap-2 font-mono text-[11px] text-zinc-500 dark:text-white/55">
              <span>Direct Transcription</span>
              <span>Editable before saving</span>
            </div>
            <p className="mt-2 text-xs leading-relaxed text-zinc-700 dark:text-white/80">
              &ldquo;So basically we moved token refresh into edge middleware so
              if a session expires it retries once before sending back a
              401.&rdquo;
            </p>
          </div>
        ) : (
          <div className="border-s-2 border-zinc-800 ps-3.5 dark:border-white/50">
            <div className="flex flex-wrap items-center justify-between gap-2 font-mono text-[11px] text-zinc-500 dark:text-white/55">
              <span>AI-Enhanced Technical Documentation</span>
              <span>Structured draft</span>
            </div>
            <div className="mt-2 text-sm font-medium text-zinc-950 dark:text-white">
              Edge Session Refresh Flow
            </div>
            <p className="mt-1 text-xs leading-relaxed text-zinc-600 dark:text-white/75">
              Token renewal executes within edge middleware. Expired access
              tokens trigger a single silent refresh attempt prior to returning{" "}
              <code className="font-mono text-[11px] text-zinc-900 dark:text-white/90">
                401 Unauthorized
              </code>
              .
            </p>
          </div>
        )}
      </div>
    </div>
  );
}

function StandardsPreview() {
  const [docStyle, setDocStyle] = useState<DocStyleKey>("google");
  const activeStyle = DOC_STYLES[docStyle];

  return (
    <div className={CARD_SHELL}>
      <div
        className="flex flex-wrap gap-1.5 border-b border-zinc-200 px-4 py-3 dark:border-white/[0.08]"
        role="tablist"
        aria-label="Documentation style"
      >
        {(Object.keys(DOC_STYLES) as DocStyleKey[]).map((key) => (
          <button
            key={key}
            type="button"
            role="tab"
            aria-selected={docStyle === key}
            onClick={() => setDocStyle(key)}
            className={`min-h-[32px] cursor-pointer rounded-md px-3 py-1 text-xs transition-colors motion-reduce:transition-none ${
              docStyle === key
                ? "bg-zinc-900 font-medium text-white dark:bg-white/[0.12] dark:text-white"
                : "text-zinc-600 hover:bg-zinc-100 hover:text-zinc-950 dark:text-white/60 dark:hover:bg-white/[0.04] dark:hover:text-white"
            }`}
          >
            {DOC_STYLES[key].label}
          </button>
        ))}
      </div>

      <div className="p-4">
        <div className="font-mono text-[11px] text-zinc-500 dark:text-white/55">
          {activeStyle.tag}
        </div>
        <div className="mt-2 text-sm font-medium text-zinc-950 dark:text-white">
          {activeStyle.heading}
        </div>
        <p className="mt-1.5 text-xs leading-relaxed text-zinc-600 dark:text-white/75">
          {activeStyle.body}
        </p>
      </div>

      <div className="border-t border-zinc-200 bg-zinc-50 px-4 py-2.5 text-[11px] text-zinc-500 dark:border-white/[0.08] dark:bg-black/40 dark:text-white/55">
        {activeStyle.note}
      </div>
    </div>
  );
}

type AccordionFeature = {
  id: string;
  num: string;
  title: string;
  category: string;
  description: string;
  renderPreview: () => ReactNode;
};

const FEATURES: AccordionFeature[] = [
  {
    id: "pipelines",
    num: "01",
    title: "Documentation, engineered for accuracy",
    category: "AI Pipelines",
    description:
      "Context-aware codebase analysis, retrieval, validation, and targeted updates work together to ground documentation in real project context and reduce hallucinations.",
    renderPreview: () => (
      <div className={CARD_SHELL}>
        <div className="grid grid-cols-2 divide-y divide-zinc-200 sm:grid-cols-3 sm:divide-x dark:divide-white/[0.08]">
          {PIPELINE_STAGES.map((stage, idx) => (
            <div key={stage.step} className="min-w-0 p-3.5">
              <div className="flex items-center justify-between font-mono text-[11px] text-zinc-500 dark:text-white/55">
                <span className="tabular-nums">{stage.step}</span>
                {idx < PIPELINE_STAGES.length - 1 ? (
                  <span
                    aria-hidden="true"
                    className="text-zinc-400 rtl:rotate-180 dark:text-white/35"
                  >
                    →
                  </span>
                ) : (
                  <span className="text-zinc-900 dark:text-white/75">
                    Output
                  </span>
                )}
              </div>
              <div className="mt-1.5 text-xs font-medium text-zinc-950 dark:text-white">
                {stage.label}
              </div>
              <div className="mt-0.5 text-[11px] text-zinc-600 dark:text-white/60">
                {stage.detail}
              </div>
            </div>
          ))}
        </div>
        <div className="flex flex-wrap items-center justify-between gap-2 border-t border-zinc-200 bg-zinc-50 px-4 py-2.5 font-mono text-[11px] text-zinc-500 dark:border-white/[0.08] dark:bg-black/40 dark:text-white/55">
          <span>Grounded across 14 symbols</span>
          <span>Targeted section output</span>
        </div>
      </div>
    ),
  },
  {
    id: "voice",
    num: "02",
    title: "Speak your knowledge, we'll structure it",
    category: "Voice-to-Documentation",
    description:
      "Document architecture decisions and implementation notes by speaking. Keep your exact wording with direct transcription, or let AI organize your explanation into structured technical docs.",
    renderPreview: () => <VoicePreview />,
  },
  {
    id: "sync",
    num: "03",
    title: "Documentation that evolves with your code",
    category: "Repository Sync",
    description:
      "Connect repositories to detect relevant code changes, identify affected docs, and review proposed updates before syncing approved changes back.",
    renderPreview: () => (
      <div className={`${CARD_SHELL} font-mono text-xs`}>
        <div className="flex flex-wrap items-center justify-between gap-2 border-b border-zinc-200 px-4 py-3 text-[11px] dark:border-white/[0.08]">
          <span className="text-zinc-900 dark:text-white/85">
            org/core-api · main
          </span>
          <span className="text-zinc-500 dark:text-white/55">
            Commit 8f3a21 · src/auth/jwt.ts
          </span>
        </div>
        <div className="divide-y divide-zinc-200 bg-zinc-50 text-[11px] dark:divide-white/[0.06] dark:bg-black/40">
          <div className="bg-red-50 px-4 py-2 text-red-700 dark:bg-red-500/[0.07] dark:text-red-300">
            - Session TTL: 60m
          </div>
          <div className="bg-emerald-50 px-4 py-2 text-emerald-700 dark:bg-emerald-500/[0.07] dark:text-emerald-300">
            + Session TTL: 15m (edge refresh)
          </div>
        </div>
        <div className="flex flex-wrap items-center justify-between gap-2 border-t border-zinc-200 px-4 py-2.5 text-[11px] text-zinc-600 dark:border-white/[0.08] dark:text-white/60">
          <span>docs/auth.md</span>
          <span className="text-zinc-900 dark:text-white/85">
            Review &amp; sync to repo
          </span>
        </div>
      </div>
    ),
  },
  {
    id: "standards",
    num: "04",
    title: "Your standards, your documentation style",
    category: "Standards & Templates",
    description:
      "Upload custom style guides or select approaches inspired by engineering teams at Google or Meta so AI output matches your conventions.",
    renderPreview: () => <StandardsPreview />,
  },
  {
    id: "collaboration",
    num: "05",
    title: "Documentation is a team effort",
    category: "Collaborative Workspace",
    description:
      "Work together in a shared web workspace with collaborative editing, inline comments, review workflows, and full revision history.",
    renderPreview: () => (
      <div className={CARD_SHELL}>
        <div className="flex flex-wrap items-center justify-between gap-2 border-b border-zinc-200 px-4 py-3 dark:border-white/[0.08]">
          <div className="flex items-center gap-2.5">
            <span className="font-mono text-xs text-zinc-900 dark:text-white/90">
              api-gateway.md
            </span>
            <span className="font-mono text-[11px] tabular-nums text-zinc-500 dark:text-white/55">
              v4.2 · 12m ago
            </span>
          </div>
          <div className="flex items-center gap-2">
            <div className="flex -space-x-1.5" aria-hidden="true">
              <span className="flex h-6 w-6 items-center justify-center rounded-full border border-white bg-zinc-900 font-mono text-[11px] text-white dark:border-[#0a0a0c] dark:bg-white/15">
                AK
              </span>
              <span className="flex h-6 w-6 items-center justify-center rounded-full border border-white bg-zinc-700 font-mono text-[11px] text-white dark:border-[#0a0a0c] dark:bg-white/10 dark:text-white/90">
                MR
              </span>
              <span className="flex h-6 w-6 items-center justify-center rounded-full border border-white bg-zinc-500 font-mono text-[11px] text-white dark:border-[#0a0a0c] dark:bg-white/[0.07] dark:text-white/85">
                JL
              </span>
            </div>
            <span className="font-mono text-[11px] text-zinc-500 dark:text-white/60">
              MR editing §2
            </span>
          </div>
        </div>

        <div className="grid grid-cols-1 divide-y divide-zinc-200 sm:grid-cols-12 sm:divide-x sm:divide-y-0 dark:divide-white/[0.08]">
          <div className="space-y-1.5 p-4 text-xs sm:col-span-7">
            <div className="font-medium text-zinc-950 dark:text-white">
              Rate Limiting &amp; Retries
            </div>
            <p className="leading-relaxed text-zinc-600 dark:text-white/70">
              Gateway routes enforce per-tenant token buckets.{" "}
              <span className="border-b border-zinc-400 bg-zinc-100 px-1 text-zinc-950 dark:border-white/40 dark:bg-white/[0.08] dark:text-white">
                Webhook workers bypass IP limits
              </span>{" "}
              via an internal queue.
            </p>
          </div>
          <div className="bg-zinc-50 p-4 text-xs sm:col-span-5 dark:bg-black/35">
            <div className="flex items-center justify-between font-mono text-[11px] text-zinc-500 dark:text-white/55">
              <span>JL · Comment</span>
              <span>Review</span>
            </div>
            <p className="mt-1.5 leading-relaxed text-zinc-700 dark:text-white/80">
              Added backoff cap details for retry bursts. Ready to approve.
            </p>
          </div>
        </div>
      </div>
    ),
  },
  {
    id: "hierarchy",
    num: "06",
    title: "Built for teams of every size",
    category: "Hierarchy & Access Control",
    description:
      "Mirror your organization's structure across departments, teams, and subgroups. Assign documentation ownership and role-based permissions at every level.",
    renderPreview: () => (
      <div
        className={`${CARD_SHELL} divide-y divide-zinc-200 dark:divide-white/[0.08]`}
      >
        {HIERARCHY_LEVELS.map((node) => (
          <div
            key={node.level}
            className="flex flex-wrap items-center justify-between gap-2 px-4 py-3 text-xs"
          >
            <div className={`flex flex-wrap items-center gap-2 ${node.indent}`}>
              <span
                aria-hidden="true"
                className="h-1.5 w-1.5 rounded-full bg-zinc-400 dark:bg-white/50"
              />
              <span className="font-medium text-zinc-950 dark:text-white">
                {node.level}
              </span>
              <span className="text-zinc-400 dark:text-white/45">·</span>
              <span className="text-zinc-600 dark:text-white/65">
                {node.space}
              </span>
            </div>
            <span className="font-mono text-[11px] text-zinc-500 dark:text-white/60">
              {node.role}
            </span>
          </div>
        ))}
      </div>
    ),
  },
];

export function FeaturesSection() {
  const [activeIndex, setActiveIndex] = useState<number | null>(null);
  const triggerRefs = useRef<Array<HTMLButtonElement | null>>([]);

  function handleTriggerKeyDown(
    event: KeyboardEvent<HTMLButtonElement>,
    index: number
  ) {
    const count = FEATURES.length;
    if (event.key === "ArrowDown") {
      event.preventDefault();
      const next = (index + 1) % count;
      setActiveIndex(next);
      triggerRefs.current[next]?.focus();
    } else if (event.key === "ArrowUp") {
      event.preventDefault();
      const prev = (index - 1 + count) % count;
      setActiveIndex(prev);
      triggerRefs.current[prev]?.focus();
    } else if (event.key === "Home") {
      event.preventDefault();
      setActiveIndex(0);
      triggerRefs.current[0]?.focus();
    } else if (event.key === "End") {
      event.preventDefault();
      const last = count - 1;
      setActiveIndex(last);
      triggerRefs.current[last]?.focus();
    } else if (event.key === "Escape") {
      setActiveIndex(null);
    }
  }

  return (
    <section
      id="features"
      aria-labelledby="features-heading"
      className="relative z-10 bg-[#f6f3ec] px-6 py-24 sm:px-10 md:py-32 lg:px-20 dark:bg-black"
    >
      <div className="mx-auto max-w-6xl">
        <div className="max-w-2xl">
          <h2
            id="features-heading"
            className="text-3xl font-light leading-[1.12] tracking-[-0.025em] text-zinc-950 sm:text-4xl lg:text-[2.75rem] dark:text-white"
          >
            Documentation built for modern engineering teams
          </h2>
          <p className="mt-5 text-base leading-relaxed text-zinc-600 sm:text-[1.05rem] dark:text-white/70">
            From intelligent documentation pipelines to effortless
            collaboration, Chronodoc helps teams create accurate, consistent and
            continuously evolving technical knowledge.
          </p>
        </div>

        <div
          onMouseLeave={() => setActiveIndex(null)}
          className="mt-12 divide-y divide-zinc-200 border-y border-zinc-200 dark:divide-white/[0.08] dark:border-white/[0.08]"
        >
          {FEATURES.map((feature, index) => {
            const isActive = index === activeIndex;
            const triggerId = `${feature.id}-trigger`;
            const panelId = `${feature.id}-panel`;

            return (
              <div
                key={feature.id}
                onMouseEnter={() => setActiveIndex(index)}
                className="py-5"
              >
                <button
                  ref={(el) => {
                    triggerRefs.current[index] = el;
                  }}
                  id={triggerId}
                  type="button"
                  aria-expanded={isActive}
                  aria-controls={panelId}
                  onClick={() =>
                    setActiveIndex((prev) => (prev === index ? null : index))
                  }
                  onFocus={() => setActiveIndex(index)}
                  onKeyDown={(e) => handleTriggerKeyDown(e, index)}
                  className="flex min-h-[44px] w-full cursor-pointer items-center justify-between gap-4 text-start focus-visible:outline-2 focus-visible:outline-offset-4 focus-visible:outline-zinc-400 dark:focus-visible:outline-white/50"
                >
                  <div className="flex min-w-0 items-baseline gap-4">
                    <span
                      className={`w-6 shrink-0 font-mono text-xs tabular-nums transition-colors duration-150 motion-reduce:transition-none ${
                        isActive
                          ? "text-zinc-950 dark:text-white/90"
                          : "text-zinc-400 dark:text-white/50"
                      }`}
                    >
                      {feature.num}
                    </span>
                    <span
                      className={`text-lg font-medium transition-colors duration-150 motion-reduce:transition-none sm:text-xl ${
                        isActive
                          ? "text-zinc-950 dark:text-white"
                          : "text-zinc-700 hover:text-zinc-950 dark:text-white/75 dark:hover:text-white"
                      }`}
                    >
                      {feature.title}
                    </span>
                  </div>

                  <div className="flex shrink-0 items-center gap-4">
                    <span className="hidden font-mono text-[11px] text-zinc-500 sm:inline dark:text-white/55">
                      {feature.category}
                    </span>
                    <svg
                      aria-hidden="true"
                      viewBox="0 0 16 16"
                      className={`h-4 w-4 shrink-0 transition-transform duration-150 motion-reduce:transition-none ${
                        isActive
                          ? "rotate-45 text-zinc-950 dark:text-white/90"
                          : "text-zinc-400 dark:text-white/50"
                      }`}
                      fill="none"
                      stroke="currentColor"
                      strokeWidth="1.5"
                      strokeLinecap="round"
                    >
                      <path d="M8 3.5v9" />
                      <path d="M3.5 8h9" />
                    </svg>
                  </div>
                </button>

                <div
                  id={panelId}
                  role="region"
                  aria-labelledby={triggerId}
                  aria-hidden={!isActive}
                  inert={isActive ? undefined : true}
                  className={`grid transition-[grid-template-rows,opacity] duration-150 ease-out motion-reduce:transition-none ${
                    isActive
                      ? "grid-rows-[1fr] opacity-100"
                      : "grid-rows-[0fr] opacity-0"
                  }`}
                >
                  <div className="overflow-hidden">
                    <div className="grid grid-cols-1 items-start gap-6 pt-4 pb-1 sm:ps-10 lg:grid-cols-12 lg:gap-8">
                      <p className="text-sm leading-relaxed text-zinc-600 lg:col-span-5 dark:text-white/70">
                        {feature.description}
                      </p>
                      <div className="lg:col-span-7">
                        {feature.renderPreview()}
                      </div>
                    </div>
                  </div>
                </div>
              </div>
            );
          })}
        </div>
      </div>
    </section>
  );
}
