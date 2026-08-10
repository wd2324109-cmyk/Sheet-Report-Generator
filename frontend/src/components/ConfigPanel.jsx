import { FileSpreadsheet, FileText, Layers } from "lucide-react";

const MAX_METRICS = 3;

export default function ConfigPanel({ data, config, setConfig, sheetCount = 1, activeSheet }) {
  if (!data) return null;
  const { suggested_group_by, suggested_metrics, columns } = data;

  const numericColumns = columns.filter((c) => c.numeric).map((c) => c.name);
  const categoricalColumns = columns
    .filter((c) => !c.numeric)
    .map((c) => c.name);

  const groupOptions = Array.from(new Set([...suggested_group_by, ...categoricalColumns]));
  const metricOptions = Array.from(new Set([...suggested_metrics, ...numericColumns]));

  function toggleMetric(name) {
    setConfig((prev) => {
      const has = prev.metrics.includes(name);
      if (has) return { ...prev, metrics: prev.metrics.filter((m) => m !== name) };
      if (prev.metrics.length >= MAX_METRICS) return prev;
      return { ...prev, metrics: [...prev.metrics, name] };
    });
  }

  function toggleFormat(fmt) {
    setConfig((prev) => {
      const has = prev.formats.includes(fmt);
      if (has && prev.formats.length === 1) return prev; // keep at least one
      return {
        ...prev,
        formats: has ? prev.formats.filter((f) => f !== fmt) : [...prev.formats, fmt],
      };
    });
  }

  return (
    <div className="rounded-xl border border-navy-200/70 bg-white p-6 shadow-card sm:p-8">
      <h2 className="font-display text-xl font-semibold text-navy-800">Configure the report</h2>
      <p className="mt-1 text-sm text-slate-450">
        Pick how the data should be grouped and which numbers to feature.
      </p>

      {sheetCount > 1 && (
        <div className="mt-6 flex items-start gap-3 rounded-lg border border-navy-200/70 bg-navy-50/60 p-4">
          <input
            id="all-sheets-toggle"
            type="checkbox"
            checked={config.all_sheets}
            onChange={(e) => setConfig((prev) => ({ ...prev, all_sheets: e.target.checked }))}
            className="focus-ring mt-0.5 h-4 w-4 rounded border-navy-300"
          />
          <label htmlFor="all-sheets-toggle" className="flex-1 cursor-pointer text-sm">
            <span className="flex items-center gap-1.5 font-medium text-navy-800">
              <Layers className="h-4 w-4" />
              Study every tab ({sheetCount} tabs found)
            </span>
            <span className="mt-0.5 block text-xs text-slate-450">
              The report will include a Summary and Data section for each tab in the
              workbook, plus an overview — not just{" "}
              <span className="font-medium">{activeSheet || "the current tab"}</span>.
            </span>
          </label>
        </div>
      )}

      <div className="mt-6 grid gap-6 sm:grid-cols-2">
        <label className="block">
          <span className="text-sm font-medium text-navy-800">Report title</span>
          <input
            type="text"
            value={config.title}
            onChange={(e) => setConfig((prev) => ({ ...prev, title: e.target.value }))}
            placeholder="e.g. District School Enrollment Report"
            className="focus-ring mt-1.5 w-full rounded-md border border-navy-200 px-3 py-2 text-sm text-ink placeholder:text-slate-450/50"
          />
        </label>

        <label className="block">
          <span className="text-sm font-medium text-navy-800">
            Group by {config.all_sheets ? `(for ${activeSheet || "current tab"})` : ""}
          </span>
          <select
            value={config.group_by || ""}
            onChange={(e) => setConfig((prev) => ({ ...prev, group_by: e.target.value || null }))}
            className="focus-ring mt-1.5 w-full rounded-md border border-navy-200 bg-white px-3 py-2 text-sm text-ink"
          >
            <option value="">No grouping — data table only</option>
            {groupOptions.map((name) => (
              <option key={name} value={name}>
                {name}
              </option>
            ))}
          </select>
        </label>
      </div>

      <div className="mt-6">
        <span className="text-sm font-medium text-navy-800">
          Metrics to total {config.group_by ? `by ${config.group_by}` : ""}
        </span>
        <p className="text-xs text-slate-450">
          Choose up to {MAX_METRICS} numeric columns.
          {config.all_sheets
            ? " These apply to the current tab; other tabs get sensible metrics picked automatically."
            : ""}
        </p>
        <div className="mt-2 flex flex-wrap gap-2">
          {metricOptions.length === 0 && (
            <span className="text-sm text-slate-450">No numeric columns detected.</span>
          )}
          {metricOptions.map((name) => {
            const active = config.metrics.includes(name);
            return (
              <button
                key={name}
                type="button"
                onClick={() => toggleMetric(name)}
                className={[
                  "focus-ring rounded-full border px-3 py-1.5 text-xs font-medium transition-colors",
                  active
                    ? "border-gold-500 bg-gold-500/15 text-navy-800"
                    : "border-navy-200 text-navy-700 hover:border-navy-400",
                ].join(" ")}
              >
                {name}
              </button>
            );
          })}
        </div>
      </div>

      <div className="mt-6">
        <span className="text-sm font-medium text-navy-800">Output formats</span>
        <div className="mt-2 flex flex-wrap gap-3">
          <FormatToggle
            active={config.formats.includes("xlsx")}
            onClick={() => toggleFormat("xlsx")}
            icon={<FileSpreadsheet className="h-4 w-4" />}
            label="Styled Excel (.xlsx)"
          />
          <FormatToggle
            active={config.formats.includes("pdf")}
            onClick={() => toggleFormat("pdf")}
            icon={<FileText className="h-4 w-4" />}
            label="PDF report"
          />
        </div>
      </div>
    </div>
  );
}

function FormatToggle({ active, onClick, icon, label }) {
  return (
    <button
      type="button"
      onClick={onClick}
      className={[
        "focus-ring flex items-center gap-2 rounded-lg border px-4 py-2.5 text-sm font-medium transition-colors",
        active
          ? "border-navy-700 bg-navy-700 text-white"
          : "border-navy-200 text-navy-700 hover:border-navy-400",
      ].join(" ")}
    >
      {icon}
      {label}
    </button>
  );
}
