<<<<<<< HEAD
# Sheetline — Spreadsheet Report Generator

Upload an XLSX/CSV of school or student data (or any tabular data), pick how it
should be grouped and which numbers to highlight, and download a polished,
formatted report as a styled Excel workbook and/or a PDF.

- **Backend:** Python + Flask. Reads the sheet with pandas, auto-detects
  categorical columns (District, Block, Category, Gender, ...) and numeric
  columns (Boys, Girls, Total Students, ...), and builds:
  - a **styled XLSX** report (openpyxl) with a summary sheet, KPI cards,
    a group-by breakdown table driven by live `COUNTIFS`/`SUMIFS` formulas
    (so it recalculates if you edit the data), an embedded bar chart, and a
    formatted data table.
  - a **PDF** report (reportlab + matplotlib) with a cover section, KPI
    cards, a breakdown table, a chart, and the full data table.
- **Frontend:** React + Vite + Tailwind. A 4-step flow — Upload → Preview →
  Configure → Generate/Download — with a navy-and-gold design that mirrors
  the look of the generated reports.

Everything runs locally. Your data is only ever written to
`backend/uploads/` and `backend/outputs/` on your own machine.

## 1. Run the backend

```bash
cd backend
python3 -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
python3 app.py
```

This starts the API at `http://localhost:5000`.

## 2. Run the frontend

In a second terminal:

```bash
cd frontend
npm install
npm run dev
```

This starts the app at `http://localhost:5173` (Vite will pick the next free
port if that one's taken — check the terminal output). Open it in your
browser.

If your backend runs somewhere other than `http://localhost:5000`, set
`VITE_API_BASE` before starting the frontend, e.g.:

```bash
VITE_API_BASE=http://localhost:5000 npm run dev
```

## 3. Use it

1. **Upload** an `.xlsx`, `.xls`, or `.csv` file.
2. **Preview** the detected columns and first few rows. If the workbook has
   multiple sheets, switch between them.
3. **Configure** the report: give it a title, pick a column to group by
   (e.g. District), and pick up to 3 numeric columns to total (e.g. Total
   Students, Boys, Girls).
4. **Generate** — download the styled Excel file and/or the PDF.

## Project structure

```
backend/
  app.py            Flask API (upload, sheet switch, generate, download)
  analyzer.py        Column-type detection + group-by/metric suggestions
  report_xlsx.py     Styled XLSX report builder (openpyxl, formulas, chart)
  report_pdf.py      PDF report builder (reportlab, matplotlib chart)
  requirements.txt
frontend/
  src/
    App.jsx
    api.js
    components/
      Header.jsx
      StepRail.jsx
      UploadPanel.jsx
      PreviewPanel.jsx
      ConfigPanel.jsx
      GeneratePanel.jsx
```

## Notes / next steps you might want

- **Google Sheets input:** right now the app takes an uploaded `.xlsx`/`.csv`
  file. To pull directly from a Google Sheet, the cleanest route is a "File →
  Download → Microsoft Excel" from Sheets, or I can wire up the Google Sheets
  API (OAuth) so you paste a Sheet URL instead of uploading a file — say the
  word and I'll add that.
- **Deployment:** this is set up for local use. If you want it accessible
  over the network (e.g. for other staff to use), the backend needs a
  production server (gunicorn) and the frontend needs `npm run build` served
  as static files — I can set that up too.
- **More formats/columns:** metrics are currently capped at 3 to keep the
  report readable; group-by is a single column. Both are easy to extend if
  you need multi-level grouping (e.g. District → Block).
