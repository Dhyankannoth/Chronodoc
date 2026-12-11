const CODE_LINES = [
  { text: "});", tone: "muted" },
  { text: "", tone: "muted" },
  { text: "<html>", tone: "tag" },
  { text: "  <head>", tone: "tag" },
  { text: "    <title>Code Wall Effect</title>", tone: "tag" },
  { text: '    <meta charset="UTF-8">', tone: "attr" },
  { text: "  </head>", tone: "tag" },
  { text: "  <body>", tone: "tag" },
  { text: "    <script>", tone: "tag" },
  { text: "      function initApp() {", tone: "keyword" },
  { text: '        console.log("Welcome to CHRONODOC");', tone: "string" },
  { text: "      }", tone: "muted" },
  { text: "    </script>", tone: "tag" },
  { text: "  </body>", tone: "tag" },
  { text: "</html>", tone: "tag" },
  { text: "// Step 1: Deep Static Analysis", tone: "comment" },
  { text: "const graph = await project.analyze();", tone: "keyword" },
  { text: "const modules = graph.resolveDependencies();", tone: "keyword" },
  { text: "// Step 2: Grounded Retrieval", tone: "comment" },
  { text: "const context = await index.query(modules);", tone: "keyword" },
  { text: "const diff = await repo.detectChanges();", tone: "keyword" },
  { text: "if (diff.hasAffectedDocs) {", tone: "keyword" },
  { text: "  await pipeline.updateSections(diff, context);", tone: "string" },
  { text: "}", tone: "muted" },
] as const;

const TONE_CLASS: Record<(typeof CODE_LINES)[number]["tone"], string> = {
  tag: "text-blue-700/45 dark:text-blue-400/45",
  attr: "text-sky-700/40 dark:text-sky-400/40",
  keyword: "text-blue-800/55 dark:text-blue-300/55",
  string: "text-cyan-700/45 dark:text-cyan-400/45",
  comment: "text-blue-900/30 dark:text-blue-500/30",
  muted: "text-blue-800/30 dark:text-blue-300/30",
};

function CodeBlock() {
  return (
    <div
      dir="ltr"
      className="space-y-1.5 pb-1.5 text-start font-mono text-xs leading-6 sm:text-[15px] sm:leading-8 dark:[text-shadow:0_0_10px_rgba(23,37,84,0.45)]"
    >
      {CODE_LINES.map((line, index) => (
        <pre key={index} className={`whitespace-pre ${TONE_CLASS[line.tone]}`}>
          {line.text || " "}
        </pre>
      ))}
    </div>
  );
}

export function PrivateRepoSection() {
  return (
    <section
      id="private-repo"
      aria-labelledby="private-repo-heading"
      className="relative z-10 flex min-h-[85svh] items-center justify-center bg-[#f6f3ec] px-6 py-24 sm:px-10 sm:py-28 lg:px-20 lg:py-32 dark:bg-black"
    >
      <div className="mx-auto grid w-full max-w-6xl grid-cols-1 items-center gap-12 lg:grid-cols-12 lg:gap-16">
        <div className="min-w-0 lg:col-span-6">
          <span className="font-mono text-xs text-zinc-500 dark:text-white/60">
            Coming soon
          </span>
          <h2
            id="private-repo-heading"
            className="mt-3 max-w-lg text-4xl font-light leading-[1.06] tracking-[-0.03em] text-zinc-950 sm:text-5xl lg:text-[3.5rem] dark:text-white"
          >
            Try it with your own private repository
          </h2>

          <p className="mt-6 max-w-lg text-base leading-relaxed text-zinc-600 sm:text-lg dark:text-white/70">
            Connect your repository and keep an interactive Code Wiki in sync
            with every change, so documentation stays current as your codebase
            evolves.
          </p>

          <div className="mt-9">
            <button
              type="button"
              className="inline-flex min-h-[48px] cursor-pointer items-center gap-3.5 rounded-lg bg-zinc-950 px-6 py-3.5 text-base font-medium text-white transition-colors hover:bg-zinc-800 focus-visible:outline-2 focus-visible:outline-offset-4 focus-visible:outline-zinc-400 motion-reduce:transition-none dark:bg-[#f4f4f5] dark:text-[#09090b] dark:hover:bg-white dark:focus-visible:outline-white/50"
            >
              <span>Notify me when available</span>
              <svg
                aria-hidden="true"
                viewBox="0 0 16 16"
                className="h-4 w-4 shrink-0 text-white/75 rtl:rotate-180 dark:text-[#09090b]/75"
                fill="none"
                stroke="currentColor"
                strokeWidth="1.5"
                strokeLinecap="round"
                strokeLinejoin="round"
              >
                <path d="M3.5 8h9" />
                <path d="M9 4.5 12.5 8 9 11.5" />
              </svg>
            </button>
          </div>
        </div>

        <div className="relative h-[400px] overflow-hidden sm:h-[500px] lg:col-span-6 lg:h-[68svh] lg:min-h-[520px] lg:max-h-[700px]">
          <div
            aria-hidden="true"
            className="pointer-events-none absolute inset-0 bg-[radial-gradient(circle_at_50%_50%,rgba(37,99,235,0.08),rgba(30,58,138,0.03)_48%,transparent_72%)] dark:bg-[radial-gradient(circle_at_50%_50%,rgba(23,37,84,0.14),rgba(15,23,42,0.06)_48%,transparent_72%)]"
          />
          <div
            aria-hidden="true"
            className="h-full overflow-hidden [mask-image:linear-gradient(to_bottom,transparent_0%,black_20%,black_80%,transparent_100%)]"
          >
            <div className="animate-code-wall px-4 sm:px-8">
              <CodeBlock />
              <CodeBlock />
            </div>
          </div>
        </div>
      </div>
    </section>
  );
}
