import { Hash, Type } from "lucide-react";

export default function PreviewPanel({ data, sheetNames, activeSheet, onSheetChange }) {
  if (!data) return null;
  const { columns, preview, row_count } = data;

  return (
    <div className="rounded-xl border border-navy-200/70 bg-white p-6 shadow-card sm:p-8">
      <div className="flex flex-wrap items-baseline justify-between gap-2">
        <h2 className="font-display text-xl font-semibold text-navy-800">Preview</h2>
        <p className="text-sm text-slate-450">
          {row_count.toLocaleString()} rows · {columns.length} columns
        </p>
      </div>

      {sheetNames && sheetNames.length > 1 && (
        <div className="mt-4 flex flex-wrap gap-2">
          {sheetNames.map((name) => (
            <button
              key={name}
              onClick={() => onSheetChange(name)}
              className={[
                "focus-ring rounded-full border px-3 py-1 text-xs font-medium transition-colors",
                name === activeSheet
                  ? "border-navy-700 bg-navy-700 text-white"
                  : "border-navy-200 text-navy-700 hover:border-navy-400",
              ].join(" ")}
            >
              {name}
            </button>
          ))}
        </div>
      )}

      <div className="mt-4 flex flex-wrap gap-1.5">
        {columns.map((c) => (
          <span
            key={c.name}
            className="inline-flex items-center gap-1 rounded-md bg-navy-50 px-2 py-1 text-xs text-navy-700"
            title={`${c.unique_values} unique values`}
          >
            {c.numeric ? (
              <Hash className="h-3 w-3 text-gold-600" />
            ) : (
              <Type className="h-3 w-3 text-navy-400" />
            )}
            {c.name}
          </span>
        ))}
      </div>

      <div className="mt-5 overflow-x-auto rounded-lg border border-navy-100">
        <table className="w-full min-w-[600px] border-collapse text-left text-sm">
          <thead>
            <tr className="bg-navy-700 text-white">
              {columns.map((c) => (
                <th key={c.name} className="whitespace-nowrap px-3 py-2 font-medium">
                  {c.name}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {preview.map((row, i) => (
              <tr
                key={i}
                className={i % 2 === 1 ? "bg-navy-50/60" : "bg-white"}
              >
                {columns.map((c) => (
                  <td key={c.name} className="whitespace-nowrap px-3 py-2 text-ink/80">
                    {row[c.name] || <span className="text-slate-450/50">—</span>}
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <p className="mt-2 text-xs text-slate-450">
        Showing the first {preview.length} rows of {row_count.toLocaleString()}.
      </p>
    </div>
  );
}
