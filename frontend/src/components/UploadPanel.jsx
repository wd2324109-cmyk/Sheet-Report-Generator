import { useCallback, useRef, useState } from "react";
import { UploadCloud, FileSpreadsheet, Loader2 } from "lucide-react";

export default function UploadPanel({ onFile, loading, error, uploadedName }) {
  const [dragOver, setDragOver] = useState(false);
  const inputRef = useRef(null);

  const handleFiles = useCallback(
    (files) => {
      const file = files?.[0];
      if (file) onFile(file);
    },
    [onFile]
  );

  return (
    <div className="rounded-xl border border-navy-200/70 bg-white p-6 shadow-card sm:p-8">
      <h2 className="font-display text-xl font-semibold text-navy-800">
        Upload your data
      </h2>
      <p className="mt-1 text-sm text-slate-450">
        .xlsx, .xls, or .csv — school lists, enrollment sheets, EMIS exports, or any tabular data.
      </p>

      <div
        role="button"
        tabIndex={0}
        onClick={() => inputRef.current?.click()}
        onKeyDown={(e) => e.key === "Enter" && inputRef.current?.click()}
        onDragOver={(e) => {
          e.preventDefault();
          setDragOver(true);
        }}
        onDragLeave={() => setDragOver(false)}
        onDrop={(e) => {
          e.preventDefault();
          setDragOver(false);
          handleFiles(e.dataTransfer.files);
        }}
        className={[
          "focus-ring mt-5 flex cursor-pointer flex-col items-center justify-center rounded-lg border-2 border-dashed px-6 py-12 text-center transition-colors",
          dragOver ? "border-gold-500 bg-gold-400/5" : "border-navy-200 hover:border-navy-400",
        ].join(" ")}
      >
        <input
          ref={inputRef}
          type="file"
          accept=".xlsx,.xls,.csv"
          className="hidden"
          onChange={(e) => handleFiles(e.target.files)}
        />
        {loading ? (
          <>
            <Loader2 className="h-9 w-9 animate-spin text-navy-600" />
            <p className="mt-3 text-sm font-medium text-navy-700">Reading your file…</p>
          </>
        ) : uploadedName ? (
          <>
            <FileSpreadsheet className="h-9 w-9 text-navy-600" />
            <p className="mt-3 text-sm font-medium text-navy-800">{uploadedName}</p>
            <p className="mt-1 text-xs text-slate-450">Click or drop a new file to replace it</p>
          </>
        ) : (
          <>
            <UploadCloud className="h-9 w-9 text-navy-400" />
            <p className="mt-3 text-sm font-medium text-navy-800">
              Drag a file here, or click to browse
            </p>
            <p className="mt-1 text-xs text-slate-450">Max 25 MB</p>
          </>
        )}
      </div>

      {error && (
        <p className="mt-3 rounded-md bg-red-50 px-3 py-2 text-sm text-red-700">
          {error}
        </p>
      )}
    </div>
  );
}
