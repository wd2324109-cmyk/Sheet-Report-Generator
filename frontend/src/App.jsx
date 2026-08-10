import { useMemo, useState } from "react";
import Header from "./components/Header";
import StepRail from "./components/StepRail";
import UploadPanel from "./components/UploadPanel";
import PreviewPanel from "./components/PreviewPanel";
import ConfigPanel from "./components/ConfigPanel";
import GeneratePanel from "./components/GeneratePanel";
import { uploadFile, switchSheet, generateReport } from "./api";

export default function App() {
  const [session, setSession] = useState(null); // { session_id, filename, sheet_names }
  const [previewData, setPreviewData] = useState(null); // columns, preview, row_count, suggestions
  const [activeSheet, setActiveSheet] = useState(null);

  const [uploadLoading, setUploadLoading] = useState(false);
  const [uploadError, setUploadError] = useState(null);

  const [config, setConfig] = useState({
    title: "",
    group_by: null,
    metrics: [],
    formats: ["xlsx", "pdf"],
    all_sheets: false,
  });

  const [genLoading, setGenLoading] = useState(false);
  const [genError, setGenError] = useState(null);
  const [results, setResults] = useState(null);

  const activeIndex = useMemo(() => {
    if (results) return 3;
    if (previewData) return 2;
    if (session) return 1;
    return 0;
  }, [session, previewData, results]);

  async function handleFile(file) {
    setUploadLoading(true);
    setUploadError(null);
    setResults(null);
    try {
      const res = await uploadFile(file);
      setSession({
        session_id: res.session_id,
        filename: res.filename,
        sheet_names: res.sheet_names,
      });
      setActiveSheet(res.active_sheet);
      setPreviewData({
        columns: res.columns,
        preview: res.preview,
        row_count: res.row_count,
        suggested_group_by: res.suggested_group_by,
        suggested_metrics: res.suggested_metrics,
      });
      const niceTitle = file.name.replace(/\.[^/.]+$/, "").replace(/[_-]/g, " ");
      setConfig({
        title: niceTitle.charAt(0).toUpperCase() + niceTitle.slice(1) + " Report",
        group_by: res.suggested_group_by?.[0] || null,
        metrics: res.suggested_metrics?.slice(0, 3) || [],
        formats: ["xlsx", "pdf"],
        // Default to studying every tab when the workbook has more than one.
        all_sheets: (res.sheet_names?.length || 0) > 1,
      });
    } catch (e) {
      setUploadError(e.message || "Could not read that file. Please try another.");
    } finally {
      setUploadLoading(false);
    }
  }

  async function handleSheetChange(sheetName) {
    if (!session) return;
    try {
      const res = await switchSheet(session.session_id, sheetName);
      setActiveSheet(sheetName);
      setPreviewData({
        columns: res.columns,
        preview: res.preview,
        row_count: res.row_count,
        suggested_group_by: res.suggested_group_by,
        suggested_metrics: res.suggested_metrics,
      });
      setConfig((prev) => ({
        ...prev,
        group_by: res.suggested_group_by?.[0] || null,
        metrics: res.suggested_metrics?.slice(0, 3) || [],
      }));
      setResults(null);
    } catch (e) {
      setUploadError(e.message);
    }
  }

  async function handleGenerate() {
    if (!session) return;
    setGenLoading(true);
    setGenError(null);
    setResults(null);
    try {
      const res = await generateReport({
        session_id: session.session_id,
        sheet_name: activeSheet,
        title: config.title,
        group_by: config.group_by,
        metrics: config.metrics,
        formats: config.formats,
        all_sheets: config.all_sheets,
      });
      setResults(res);
    } catch (e) {
      setGenError(e.message || "Something went wrong while generating the report.");
    } finally {
      setGenLoading(false);
    }
  }

  const canGenerate = Boolean(session && config.title.trim() && config.formats.length > 0);

  return (
    <div className="min-h-screen bg-paper">
      <Header />
      <main className="mx-auto max-w-6xl px-6 py-10 sm:px-10">
        <div className="grid gap-8 lg:grid-cols-[160px_minmax(0,1fr)]">
          <div className="lg:sticky lg:top-10 lg:self-start">
            <StepRail activeIndex={activeIndex} />
          </div>

          <div className="flex flex-col gap-6">
            <UploadPanel
              onFile={handleFile}
              loading={uploadLoading}
              error={uploadError}
              uploadedName={session?.filename}
            />

            {previewData && (
              <PreviewPanel
                data={previewData}
                sheetNames={session?.sheet_names}
                activeSheet={activeSheet}
                onSheetChange={handleSheetChange}
              />
            )}

            {previewData && (
              <ConfigPanel
                data={previewData}
                config={config}
                setConfig={setConfig}
                sheetCount={session?.sheet_names?.length || 1}
                activeSheet={activeSheet}
              />
            )}

            {previewData && (
              <GeneratePanel
                config={config}
                canGenerate={canGenerate}
                loading={genLoading}
                error={genError}
                results={results}
                onGenerate={handleGenerate}
              />
            )}
          </div>
        </div>
      </main>
      <footer className="border-t border-navy-200/60 py-6 text-center text-xs text-slate-450">
        Sheetline — runs locally, your data never leaves your machine.
      </footer>
    </div>
  );
}
