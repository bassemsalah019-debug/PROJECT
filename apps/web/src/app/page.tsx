import Link from "next/link";

const STATS = [
  { label: "Synthetic test F1", value: "0.877", note: "meets FaultSeg3D benchmark" },
  { label: "F3 coherence", value: "0.937", note: "North Sea, zero-shot" },
  { label: "Penobscot coherence", value: "0.987", note: "2nd real survey" },
  { label: "Full-survey inference", value: "~24s", note: "651×951×462 on one GPU" },
];

export default function Home() {
  return (
    <main className="bg-grid relative min-h-screen overflow-hidden">
      {/* ambient brand glow */}
      <div
        aria-hidden
        className="pointer-events-none absolute -top-40 left-1/2 h-[36rem] w-[36rem] -translate-x-1/2 rounded-full opacity-30 blur-3xl"
        style={{
          background:
            "radial-gradient(circle, var(--color-primary-500), transparent 60%)",
        }}
      />

      <header className="relative z-10 mx-auto flex max-w-6xl items-center justify-between px-6 py-6">
        <div className="flex items-center gap-2.5">
          <div className="grid h-8 w-8 place-items-center rounded-md bg-primary-500/15 ring-1 ring-primary-500/40">
            <span className="font-display text-lg font-bold text-primary-400">F</span>
          </div>
          <span className="font-display text-lg font-semibold tracking-tight">
            FaultLens
          </span>
        </div>
        <nav className="flex items-center gap-6 text-sm text-muted">
          <a href="/docs" className="transition-colors hover:text-foreground">
            API
          </a>
          <Link
            href="/dashboard"
            className="rounded-md bg-primary-500 px-3.5 py-1.5 font-medium text-white transition-colors hover:bg-primary-600"
          >
            Open app
          </Link>
        </nav>
      </header>

      <section className="relative z-10 mx-auto max-w-6xl px-6 pt-16 pb-24">
        <span className="inline-flex items-center gap-2 rounded-full border border-border-strong bg-surface px-3 py-1 text-xs font-medium text-muted">
          <span className="h-1.5 w-1.5 rounded-full bg-accent-500" />
          Industrial AI · 3D Seismic Interpretation
        </span>

        <h1 className="font-display mt-6 max-w-3xl text-5xl font-bold leading-[1.05] tracking-tight sm:text-6xl">
          See geological faults
          <span className="text-fault-500"> clearly</span>, in seconds.
        </h1>

        <p className="mt-6 max-w-2xl text-lg leading-relaxed text-muted">
          FaultLens runs a 3D U-Net (FaultSeg3D) over any seismic volume and
          returns an interactive 3D fault model — turning a multi-week manual
          interpretation into a reproducible, seconds-long task.
        </p>

        <div className="mt-9 flex flex-wrap gap-3">
          <Link
            href="/dashboard"
            className="rounded-lg bg-primary-500 px-5 py-2.5 font-medium text-white shadow-[var(--shadow-glow)] transition-colors hover:bg-primary-600"
          >
            Launch a detection
          </Link>
          <a
            href="/docs"
            className="rounded-lg border border-border-strong bg-surface px-5 py-2.5 font-medium text-foreground transition-colors hover:bg-elevated"
          >
            Explore the API
          </a>
        </div>

        <dl className="mt-16 grid grid-cols-2 gap-4 sm:grid-cols-4">
          {STATS.map((s) => (
            <div
              key={s.label}
              className="rounded-xl border border-border bg-surface p-5 shadow-[var(--shadow-panel)]"
            >
              <dd className="font-mono text-3xl font-semibold text-foreground">
                {s.value}
              </dd>
              <dt className="mt-2 text-sm font-medium text-foreground">{s.label}</dt>
              <p className="mt-0.5 text-xs text-faint">{s.note}</p>
            </div>
          ))}
        </dl>
      </section>

      <footer className="relative z-10 mx-auto max-w-6xl px-6 py-8 text-xs text-faint">
        FaultLens · built on the FaultSeg3D reproduction · for assistive
        interpretation, not authoritative decisions.
      </footer>
    </main>
  );
}
