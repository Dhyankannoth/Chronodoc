export function AuthPageSkeleton() {
  return (
    <div
      aria-busy="true"
      aria-label="Loading sign-in page"
      className="grid min-h-dvh w-full grid-cols-[minmax(0,1fr)] gap-3 bg-[#f6f3ec] p-3 dark:bg-black lg:grid-cols-[1.08fr_1fr]"
    >
      {/* Left stacked paper skeleton */}
      <div className="relative min-h-[42vh] lg:min-h-0">
        <div className="h-full animate-pulse rounded-[28px] bg-zinc-200/80 dark:bg-zinc-900/90">
          <div className="flex h-full flex-col justify-between p-6">
            <div className="h-9 w-20 rounded-full bg-zinc-300/80 dark:bg-zinc-800" />
            <div className="hidden max-w-[22rem] space-y-2.5 sm:block">
              <div className="h-7 w-64 rounded-lg bg-zinc-300/80 dark:bg-zinc-800" />
              <div className="h-4 w-48 rounded-md bg-zinc-300/60 dark:bg-zinc-800/70" />
            </div>
          </div>
        </div>
      </div>

      {/* Right form skeleton */}
      <div className="relative flex items-center justify-center px-5 py-16 sm:px-10">
        <div className="absolute right-3 top-3 h-9 w-20 animate-pulse rounded-full bg-zinc-200 dark:bg-zinc-900 sm:right-6 sm:top-6" />

        <div className="w-full max-w-[360px] animate-pulse">
          <div className="h-9 w-52 rounded-lg bg-zinc-200 dark:bg-zinc-800" />
          <div className="mt-3 h-4 w-72 rounded-md bg-zinc-200/80 dark:bg-zinc-900" />

          <div className="mt-9 flex flex-col gap-3">
            <div className="h-12 w-full rounded-[14px] bg-zinc-300/80 dark:bg-zinc-800" />
            <div className="h-12 w-full rounded-[14px] bg-zinc-200 dark:bg-zinc-900" />
          </div>
        </div>
      </div>
    </div>
  );
}

export function HomePageSkeleton() {
  return (
    <div
      aria-busy="true"
      aria-label="Loading page"
      className="min-h-screen bg-[#f6f3ec] px-6 pt-6 dark:bg-black sm:px-10"
    >
      <div className="flex h-12 animate-pulse items-center justify-between">
        <div className="h-5 w-28 rounded-md bg-zinc-200 dark:bg-zinc-900" />
        <div className="flex items-center gap-3">
          <div className="h-9 w-9 rounded-full bg-zinc-200 dark:bg-zinc-900" />
          <div className="h-9 w-20 rounded-full bg-zinc-300/80 dark:bg-zinc-800" />
        </div>
      </div>

      <div className="mx-auto mt-28 max-w-[34rem] animate-pulse space-y-5 md:ml-15 lg:ml-20">
        <div className="h-14 w-80 rounded-xl bg-zinc-200 dark:bg-zinc-900" />
        <div className="h-14 w-64 rounded-xl bg-zinc-200 dark:bg-zinc-900" />
        <div className="h-4 w-96 max-w-full rounded-md bg-zinc-200/80 dark:bg-zinc-900/80" />
        <div className="h-4 w-72 max-w-full rounded-md bg-zinc-200/80 dark:bg-zinc-900/80" />
        <div className="pt-4">
          <div className="h-13 w-36 rounded-full bg-zinc-300/80 dark:bg-zinc-800" />
        </div>
      </div>
    </div>
  );
}
