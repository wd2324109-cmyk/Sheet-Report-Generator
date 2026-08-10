import { Loader2, Sparkles, Download, FileSpreadsheet, FileText, CheckCircle2 } from "lucide-react";
import { downloadUrl } from "../api";

export default function GeneratePanel({ config, canGenerate, loading, error, results, onGenerate }) {
  return (
    <div className="rounded-xl border border-navy-200/70 bg-white p-6 shadow-card sm:p-8">
      <h2 className="font-display text-xl font-semibold text-navy-800">Generate & download</h2>
      <p className="mt-1 text-sm text-slate-450">
        A live preview of your report cover, so you know what you're about to download.
      </p>

      <div className="mt-6 grid gap-6 lg:grid-cols-[minmax(0,1fr)_260px]">
        {/* Report cover mockup — the signature element */}
        <div className="order-2 lg:order-1">
          <div className="mx-auto max-w-sm overflow-hidden rounded-md border border-navy-200 bg-white shadow-card">
            <div className="p-5">
              <p className="font-display text-lg font-semibold leading-tight text-navy-800">
                {config.title || "Untitled Report"}
              </p>
              <p className="mt-1 text-[11px] text-slate-450">Generated just now</p>
              <div className="mt-3 h-[3px] w-16 bg-gold-500" />
              <div className="mt-4 grid grid-cols-2 gap-2">
                <div className="rounded bg-navy-50 p-2">
                  <p className="text-[9px] font-semibold uppercase tracking-wide text-navy-600">
                    Total Records
                  </p>
                  <p className="mt-1 font-mono text-sm font-semibold text-navy-800">—</p>
                </div>
                <div className="rounded bg-navy-50 p-2">
                  <p className="text-[9px] font-semibold uppercase tracking-wide text-navy-600">
                    {config.metrics[0] || "Metric"}
                  </p>
                  <p className="mt-1 font-mono text-sm font-semibold text-navy-800">—</p>
                </div>
              </div>
              {config.group_by && (
                <div className="mt-4">
                  <p className="text-[10px] font-semibold uppercase tracking-wide text-navy-600">
                    Breakdown by {config.group_by}
                  </p>
                  <div className="mt-2 flex items-end gap-1.5">
                    {[60, 85, 40, 70, 55].map((h, i) => (
                      <div
                        key={i}
                        style={{ height: `${h * 0.5}px` }}
                        className={`w-4 rounded-t ${i === 1 ? "bg-gold-500" : "bg-navy-700"}`}
                      />
                    ))}
                  </div>
                </div>
              )}
            </div>
          </div>
        </div>

        {/* Generate action + results */}
        <div className="order-1 flex flex-col gap-3 lg:order-2">
          <button
            type="button"
            disabled={!canGenerate || loading}
            onClick={onGenerate}
            className="focus-ring flex items-center justify-center gap-2 rounded-lg bg-navy-700 px-4 py-3 text-sm font-semibold text-white transition-colors hover:bg-navy-800 disabled:cursor-not-allowed disabled:bg-navy-200 disabled:text-navy-400"
          >
            {loading ? (
              <>
                <Loader2 className="h-4 w-4 animate-spin" /> Generating…
              </>
            ) : (
              <>
                <Sparkles className="h-4 w-4" /> Generate report
              </>
            )}
          </button>

          {error && (
            <p className="rounded-md bg-red-50 px-3 py-2 text-sm text-red-700">{error}</p>
          )}

          {results && (
            <div className="flex flex-col gap-2 rounded-lg border border-navy-100 bg-navy-50/50 p-3">
              <p className="flex items-center gap-1.5 text-xs font-medium text-navy-700">
                <CheckCircle2 className="h-3.5 w-3.5 text-emerald-600" /> Ready to download
              </p>
              {results.xlsx && (
                <a
                  href={downloadUrl(results.xlsx)}
                  className="focus-ring flex items-center justify-between rounded-md border border-navy-200 bg-white px-3 py-2 text-sm font-medium text-navy-800 transition-colors hover:border-navy-400"
                >
                  <span className="flex items-center gap-2">
                    <FileSpreadsheet className="h-4 w-4 text-navy-600" /> Excel report
                  </span>
                  <Download className="h-4 w-4 text-slate-450" />
                </a>
              )}
              {results.pdf && (
                <a
                  href={downloadUrl(results.pdf)}
                  className="focus-ring flex items-center justify-between rounded-md border border-navy-200 bg-white px-3 py-2 text-sm font-medium text-navy-800 transition-colors hover:border-navy-400"
                >
                  <span className="flex items-center gap-2">
                    <FileText className="h-4 w-4 text-navy-600" /> PDF report
                  </span>
                  <Download className="h-4 w-4 text-slate-450" />
                </a>
              )}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
