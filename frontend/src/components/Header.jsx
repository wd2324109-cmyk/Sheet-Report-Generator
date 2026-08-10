export default function Header() {
  return (
    <header className="border-b border-navy-200/60 bg-white">
      <div className="mx-auto flex max-w-6xl items-center justify-between px-6 py-5 sm:px-10">
        <div className="flex items-baseline gap-3">
          <span className="font-display text-2xl font-semibold tracking-tight text-navy-700">
            Sheetline
          </span>
          <span className="hidden h-1.5 w-1.5 rounded-full bg-gold-500 sm:block" aria-hidden="true" />
          <span className="hidden font-sans text-sm text-slate-450 sm:block">
            Report generator
          </span>
        </div>
        <p className="max-w-xs text-right font-sans text-xs leading-snug text-slate-450 sm:max-w-sm sm:text-sm">
          Upload a spreadsheet, choose what to highlight, download a formatted report.
        </p>
      </div>
      <div className="h-[3px] w-full bg-gradient-to-r from-navy-700 via-gold-500 to-navy-700" />
    </header>
  );
}
