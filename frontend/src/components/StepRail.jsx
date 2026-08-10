const STEPS = [
  { n: "01", label: "Upload" },
  { n: "02", label: "Preview" },
  { n: "03", label: "Configure" },
  { n: "04", label: "Generate" },
];

export default function StepRail({ activeIndex }) {
  return (
    <ol className="flex gap-6 overflow-x-auto pb-1 sm:flex-col sm:gap-1 sm:overflow-visible">
      {STEPS.map((step, i) => {
        const state = i < activeIndex ? "done" : i === activeIndex ? "active" : "upcoming";
        return (
          <li key={step.n} className="flex shrink-0 items-center gap-3 sm:items-start sm:py-2.5">
            <span
              className={[
                "font-mono text-xs tabular-nums transition-colors",
                state === "active" ? "text-gold-600 font-semibold" : "",
                state === "done" ? "text-navy-700" : "",
                state === "upcoming" ? "text-slate-450/60" : "",
              ].join(" ")}
            >
              {step.n}
            </span>
            <span
              className={[
                "text-sm transition-colors",
                state === "active" ? "font-semibold text-navy-800" : "",
                state === "done" ? "text-navy-700" : "",
                state === "upcoming" ? "text-slate-450/60" : "",
              ].join(" ")}
            >
              {step.label}
            </span>
          </li>
        );
      })}
    </ol>
  );
}
