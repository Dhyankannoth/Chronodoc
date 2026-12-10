import { useState, type ReactNode } from "react";

const WAVEFORM_BARS = [
  28, 52, 38, 76, 60, 92, 48, 84, 66, 40, 72, 96, 54, 68, 44, 80, 58, 34, 62, 46,
  30, 56, 70, 36,
];

const PIPELINE_STAGES = [
  { step: "01", label: "Project Context", detail: "AST & file graph" },
  { step: "02", label: "Retrieval", detail: "Relevant symbols" },
  { step: "03", label: "Context Building", detail: "Grounded window" },
  { step: "04", label: "Generation", detail: "Targeted sections" },
  { step: "05", label: "Validation", detail: "Citation check" },
  { step: "06", label: "Refined Docs", detail: "Ready for review" },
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
    indent: "pl-0",
  },
  {
    level: "Engineering",
    space: "Architecture & RFCs",
    role: "Maintainer",
    indent: "pl-4 sm:pl-6",
  },
  {
    level: "Backend Team",
    space: "Core Services & APIs",
    role: "Editor",
    indent: "pl-8 sm:pl-12",
  },
  {
    level: "Authentication Group",
    space: "Session & Token Flows",
    role: "Owner · Approve",
    indent: "pl-12 sm:pl-18",
  },
] as const;

function VoicePreview() {
  const [voiceMode, setVoiceMode] = useState<VoiceMode>("enhanced");

  return (
    <div className="space-y-3 rounded-xl border border-white/[0.08] bg-[#09090b] p-3.5">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <span className="font-mono text-[11px] text-white/45">
          Voice capture
        </span>
        <div
          role="tablist"
          aria-label="Voice documentation mode"
          className="inline-flex rounded-md border border-white/[0.1] bg-black p-0.5"
        >
          <button
            type="button"
            role="tab"
            aria-selected={voiceMode === "direct"}
            onClick={() => setVoiceMode("direct")}
            className={`cursor-pointer rounded px-2.5 py-1 text-[11px] font-medium transition-colors ${voiceMode === "direct"
              ? "bg-white/[0.12] text-white"
              : "text-white/50 hover:text-white/80"
              }`}
          >
            Direct Transcription
          </button>
          <button
            type="button"
            role="tab"
            aria-selected={voiceMode === "enhanced"}
            onClick={() => setVoiceMode("enhanced")}
            className={`cursor-pointer rounded px-2.5 py-1 text-[11px] font-medium transition-colors ${voiceMode === "enhanced"
              ? "bg-white/[0.12] text-white"
              : "text-white/50 hover:text-white/80"
              }`}
          >
            AI-Enhanced
          </button>
        </div>
      </div>

      <div className="flex items-center gap-3 rounded-md border border-white/[0.08] bg-black px-3.5 py-2.5">
        <svg
          aria-hidden="true"
          viewBox="0 0 16 16"
          className="h-4 w-4 shrink-0 text-white/80"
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
              className={`w-1 flex-1 rounded-full ${idx < 14 ? "bg-white/80" : "bg-white/20"
                }`}
            />
          ))}
        </div>
        <span className="font-mono text-xs tabular-nums text-white/45">
          00:42
        </span>
      </div>

      {voiceMode === "direct" ? (
        <div className="rounded-md border border-white/[0.08] bg-black p-3.5">
          <div className="flex items-center justify-between font-mono text-[11px] text-white/45">
            <span>Direct Transcription</span>
            <span>Editable before saving</span>
          </div>
          <p className="mt-2 text-xs leading-relaxed text-white/75">
            &ldquo;So basically we moved token refresh into edge middleware so
            if a session expires it retries once before sending back a
            401.&rdquo;
          </p>
        </div>
      ) : (
        <div className="rounded-md border border-white/[0.08] bg-black p-3.5">
          <div className="flex items-center justify-between font-mono text-[11px] text-white/45">
            <span>AI-Enhanced Technical Documentation</span>
            <span>Structured draft</span>
          </div>
          <div className="mt-2 text-xs font-medium text-white/95">
            Edge Session Refresh Flow
          </div>
          <p className="mt-1 text-xs leading-relaxed text-white/65">
            Token renewal executes within edge middleware. Expired access tokens
            trigger a single silent refresh attempt prior to returning{" "}
            <code className="font-mono text-[11px] text-white/85">
              401 Unauthorized
            </code>
            .
          </p>
        </div>
      )}
    </div>
  );
}

function StandardsPreview() {
  const [docStyle, setDocStyle] = useState<DocStyleKey>("google");
  const activeStyle = DOC_STYLES[docStyle];

  return (
    <div className="space-y-3 rounded-xl border border-white/[0.08] bg-[#09090b] p-3.5">
      <div className="flex flex-wrap gap-1.5">
        {(Object.keys(DOC_STYLES) as DocStyleKey[]).map((key) => (
          <button
            key={key}
            type="button"
            onClick={() => setDocStyle(key)}
            className={`cursor-pointer rounded-md border px-2.5 py-1 text-[11px] transition-colors ${docStyle === key
              ? "border-white/30 bg-white/[0.1] text-white"
              : "border-white/[0.08] text-white/50 hover:border-white/20 hover:text-white/80"
              }`}
          >
            {DOC_STYLES[key].label}
          </button>
        ))}
      </div>

      <div className="rounded-md border border-white/[0.08] bg-black p-3.5">
        <div className="font-mono text-[11px] text-white/40">
          {activeStyle.tag}
        </div>
        <div className="mt-1.5 text-xs font-medium text-white/95">
          {activeStyle.heading}
        </div>
        <p className="mt-1 text-xs leading-relaxed text-white/60">
          {activeStyle.body}
        </p>
        <div className="mt-2.5 border-t border-white/[0.06] pt-2 text-[11px] text-white/40">
          {activeStyle.note}
        </div>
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
      <div className="grid grid-cols-2 gap-2.5 rounded-xl border border-white/[0.08] bg-[#09090b] p-3.5 sm:grid-cols-3">
        {PIPELINE_STAGES.map((stage, idx) => (
          <div
            key={stage.step}
            className="rounded-md border border-white/[0.08] bg-black p-3"
          >
            <div className="flex items-center justify-between font-mono text-[11px] text-white/40">
              <span className="tabular-nums">{stage.step}</span>
              {idx < PIPELINE_STAGES.length - 1 ? (
                <span aria-hidden="true" className="text-white/25">
                  →
                </span>
              ) : (
                <span className="text-emerald-400/85">Done</span>
              )}
            </div>
            <div className="mt-1.5 text-xs font-medium text-white/90">
              {stage.label}
            </div>
            <div className="mt-0.5 text-[11px] text-white/45">
              {stage.detail}
            </div>
          </div>
        ))}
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
      <div className="space-y-2.5 rounded-xl border border-white/[0.08] bg-[#09090b] p-3.5 font-mono text-xs">
        <div className="flex items-center justify-between text-[11px] text-white/50">
          <span>org/core-api · main</span>
          <span className="text-white/70">Commit 8f3a21</span>
        </div>
        <div className="rounded-md border border-white/[0.08] bg-black px-3 py-2 text-[11px] text-white/65">
          Detected change in{" "}
          <span className="text-white/90">src/auth/jwt.ts</span>
        </div>
        <div className="space-y-1 rounded-md border border-white/[0.08] bg-black p-2.5 text-[11px]">
          <div className="text-red-300/80">- Session TTL: 60m</div>
          <div className="text-emerald-300/85">
            + Session TTL: 15m (edge refresh)
          </div>
        </div>
        <div className="flex items-center justify-between pt-0.5 text-[11px] text-white/45">
          <span>docs/auth.md</span>
          <span className="text-white/75">Review &amp; sync to repo</span>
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
      <div className="rounded-xl border border-white/[0.08] bg-[#09090b] p-3.5">
        <div className="flex flex-wrap items-center justify-between gap-2 border-b border-white/[0.06] pb-3">
          <div className="flex items-center gap-2">
            <span className="font-mono text-xs text-white/85">
              api-gateway.md
            </span>
            <span className="font-mono text-[11px] tabular-nums text-white/40">
              v4.2 · 12m ago
            </span>
          </div>
          <div className="flex items-center gap-2">
            <div className="flex -space-x-1.5">
              <span className="flex h-6 w-6 items-center justify-center rounded-full border border-black bg-white/15 font-mono text-[11px] text-white">
                AK
              </span>
              <span className="flex h-6 w-6 items-center justify-center rounded-full border border-black bg-white/10 font-mono text-[11px] text-white/90">
                MR
              </span>
              <span className="flex h-6 w-6 items-center justify-center rounded-full border border-black bg-white/[0.07] font-mono text-[11px] text-white/80">
                JL
              </span>
            </div>
            <span className="font-mono text-[11px] text-white/50">
              MR editing §2
            </span>
          </div>
        </div>

        <div className="mt-3 grid grid-cols-1 gap-3 sm:grid-cols-12">
          <div className="space-y-1.5 rounded-md border border-white/[0.08] bg-black p-3 text-xs sm:col-span-7">
            <div className="font-medium text-white/90">
              Rate Limiting &amp; Retries
            </div>
            <p className="leading-relaxed text-white/60">
              Gateway routes enforce per-tenant token buckets.{" "}
              <span className="border-b border-white/35 bg-white/[0.06] px-1 text-white/90">
                Webhook workers bypass IP limits
              </span>{" "}
              via an internal queue.
            </p>
          </div>
          <div className="rounded-md border border-white/[0.08] bg-black p-3 text-xs sm:col-span-5">
            <div className="flex items-center justify-between font-mono text-[11px] text-white/45">
              <span>JL · Comment</span>
              <span>Review</span>
            </div>
            <p className="mt-1.5 leading-relaxed text-white/70">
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
      <div className="space-y-2 rounded-xl border border-white/[0.08] bg-[#09090b] p-3.5">
        {HIERARCHY_LEVELS.map((node) => (
          <div key={node.level} className={node.indent}>
            <div className="flex flex-wrap items-center justify-between gap-2 rounded-md border border-white/[0.08] bg-black px-3 py-2 text-xs">
              <div className="flex items-center gap-2">
                <span
                  aria-hidden="true"
                  className="h-1.5 w-1.5 rounded-full bg-white/45"
                />
                <span className="font-medium text-white/90">{node.level}</span>
                <span className="text-white/40">·</span>
                <span className="text-white/55">{node.space}</span>
              </div>
              <span className="rounded border border-white/[0.08] px-2 py-0.5 font-mono text-[11px] text-white/60">
                {node.role}
              </span>
            </div>
          </div>
        ))}
      </div>
    ),
  },
];

export function FeaturesSection() {
  const [activeIndex, setActiveIndex] = useState<number | null>(null);

  return (
    <section
      id="features"
      className="relative z-10 border-t border-white/[0.08] bg-black px-6 py-24 sm:px-10 md:py-32 lg:px-20"
    >
      <div className="mx-auto max-w-6xl">
        <div className="max-w-2xl">
          <h2 className="text-3xl font-light leading-[1.12] tracking-[-0.025em] text-white sm:text-4xl lg:text-[2.75rem]">
            Documentation, reimagined for modern engineering teams
          </h2>
          <p className="mt-5 text-base leading-relaxed text-white/60 sm:text-[1.05rem]">
            From intelligent documentation pipelines to effortless
            collaboration, Chronodoc helps teams create accurate, consistent and
            continuously evolving technical knowledge.
          </p>
        </div>

        <div
          onMouseLeave={() => setActiveIndex(null)}
          className="mt-12 divide-y divide-white/[0.08] border-y border-white/[0.08]"
        >
          {FEATURES.map((feature, index) => {
            const isActive = index === activeIndex;
            return (
              <div
                key={feature.id}
                onMouseEnter={() => setActiveIndex(index)}
                className={`px-4 -mx-4 py-5 transition-colors duration-150 ${
                  isActive ? "bg-white/[0.025]" : "hover:bg-white/[0.015]"
                }`}
              >
                <button
                  type="button"
                  aria-expanded={isActive}
                  onClick={() =>
                    setActiveIndex((prev) => (prev === index ? null : index))
                  }
                  onFocus={() => setActiveIndex(index)}
                  className="flex w-full cursor-pointer items-center justify-between gap-4 text-left focus-visible:outline-2 focus-visible:outline-offset-4 focus-visible:outline-white/40"
                >
                  <div className="flex items-baseline gap-4">
                    <span
                      className={`w-6 shrink-0 font-mono text-xs tabular-nums transition-colors duration-150 ${
                        isActive ? "text-white/85" : "text-white/35"
                      }`}
                    >
                      {feature.num}
                    </span>
                    <span
                      className={`text-lg font-medium transition-colors duration-150 sm:text-xl ${
                        isActive
                          ? "text-white"
                          : "text-white/70 hover:text-white"
                      }`}
                    >
                      {feature.title}
                    </span>
                  </div>

                  <div className="flex items-center gap-4">
                    <span className="hidden font-mono text-[11px] text-white/40 sm:inline">
                      {feature.category}
                    </span>
                    <svg
                      aria-hidden="true"
                      viewBox="0 0 16 16"
                      className={`h-4 w-4 shrink-0 transition-transform duration-150 ${
                        isActive
                          ? "rotate-45 text-white/80"
                          : "text-white/35"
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
                  className={`grid transition-[grid-template-rows,opacity] duration-150 ease-out ${
                    isActive
                      ? "grid-rows-[1fr] opacity-100"
                      : "grid-rows-[0fr] opacity-0"
                  }`}
                >
                  <div className="overflow-hidden">
                    <div className="grid grid-cols-1 items-start gap-6 pt-4 pb-1 sm:pl-10 lg:grid-cols-12 lg:gap-8">
                      <p className="text-sm leading-relaxed text-white/60 lg:col-span-5">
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
