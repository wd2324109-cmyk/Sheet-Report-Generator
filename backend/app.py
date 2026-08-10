"""
Report Generator API
Flask backend that accepts an uploaded XLSX (Tamil Nadu school/student data
style, but works with any tabular sheet), analyzes it, and generates a
polished downloadable report as XLSX and/or PDF.
"""
import os
import uuid
import traceback

import pandas as pd
from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS

from analyzer import analyze_dataframe
from report_xlsx import build_xlsx_report, build_xlsx_report_multi
from report_pdf import build_pdf_report, build_pdf_report_multi

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
UPLOAD_DIR = os.path.join(BASE_DIR, "uploads")
OUTPUT_DIR = os.path.join(BASE_DIR, "outputs")
os.makedirs(UPLOAD_DIR, exist_ok=True)
os.makedirs(OUTPUT_DIR, exist_ok=True)

app = Flask(__name__)

# In production, set FRONTEND_ORIGIN to your Vercel URL (e.g.
# https://sheetline.vercel.app) so only that origin can call the API.
# Falls back to "*" for local development.
FRONTEND_ORIGIN = os.environ.get("FRONTEND_ORIGIN", "*")
CORS(app, resources={r"/api/*": {"origins": FRONTEND_ORIGIN}})
app.config["MAX_CONTENT_LENGTH"] = 25 * 1024 * 1024  # 25 MB

# in-memory session store: session_id -> {"path": filepath, "filename": name}
SESSIONS = {}


def _read_any_sheet(filepath):
    """Read an xlsx/xls/csv file. Returns dict of sheet_name -> DataFrame."""
    ext = os.path.splitext(filepath)[1].lower()
    if ext == ".csv":
        return {"Sheet1": pd.read_csv(filepath)}
    xls = pd.ExcelFile(filepath)
    return {name: xls.parse(name) for name in xls.sheet_names}


@app.route("/api/health", methods=["GET"])
def health():
    return jsonify({"status": "ok"})


@app.route("/api/upload", methods=["POST"])
def upload():
    """Accept a file upload, store it, return sheet names + analysis of the
    first sheet so the frontend can render a preview and config options."""
    try:
        if "file" not in request.files:
            return jsonify({"error": "No file provided"}), 400
        f = request.files["file"]
        if f.filename == "":
            return jsonify({"error": "Empty filename"}), 400

        session_id = str(uuid.uuid4())
        ext = os.path.splitext(f.filename)[1].lower()
        if ext not in (".xlsx", ".xls", ".csv"):
            return jsonify({"error": "Please upload a .xlsx, .xls, or .csv file"}), 400

        stored_path = os.path.join(UPLOAD_DIR, f"{session_id}{ext}")
        f.save(stored_path)

        sheets = _read_any_sheet(stored_path)
        sheet_names = list(sheets.keys())
        first_df = sheets[sheet_names[0]]

        analysis = analyze_dataframe(first_df)

        SESSIONS[session_id] = {
            "path": stored_path,
            "filename": f.filename,
            "sheet_names": sheet_names,
        }

        return jsonify({
            "session_id": session_id,
            "filename": f.filename,
            "sheet_names": sheet_names,
            "active_sheet": sheet_names[0],
            "row_count": int(len(first_df)),
            "columns": analysis["columns"],
            "preview": analysis["preview"],
            "suggested_group_by": analysis["suggested_group_by"],
            "suggested_metrics": analysis["suggested_metrics"],
        })
    except Exception as e:
        traceback.print_exc()
        return jsonify({"error": str(e)}), 500


@app.route("/api/sheet", methods=["POST"])
def switch_sheet():
    """Re-analyze a different sheet in an already-uploaded workbook."""
    try:
        data = request.get_json(force=True)
        session_id = data.get("session_id")
        sheet_name = data.get("sheet_name")
        session = SESSIONS.get(session_id)
        if not session:
            return jsonify({"error": "Session not found, please re-upload"}), 404

        sheets = _read_any_sheet(session["path"])
        if sheet_name not in sheets:
            return jsonify({"error": "Sheet not found"}), 404
        df = sheets[sheet_name]
        analysis = analyze_dataframe(df)

        return jsonify({
            "active_sheet": sheet_name,
            "row_count": int(len(df)),
            "columns": analysis["columns"],
            "preview": analysis["preview"],
            "suggested_group_by": analysis["suggested_group_by"],
            "suggested_metrics": analysis["suggested_metrics"],
        })
    except Exception as e:
        traceback.print_exc()
        return jsonify({"error": str(e)}), 500


@app.route("/api/generate", methods=["POST"])
def generate():
    """Generate the report(s). Body: {session_id, sheet_name, title, group_by,
    metrics: [...], formats: ["xlsx","pdf"], all_sheets: bool}

    When all_sheets is true (and the workbook has more than one tab), the
    report studies every tab instead of just the active one: each tab gets
    its own Summary/Data pair (xlsx) or section (pdf), plus a workbook-wide
    overview. The active sheet uses the group_by/metrics the user chose;
    the other tabs get sensible auto-suggested ones."""
    try:
        data = request.get_json(force=True)
        session_id = data.get("session_id")
        session = SESSIONS.get(session_id)
        if not session:
            return jsonify({"error": "Session not found, please re-upload"}), 404

        sheet_name = data.get("sheet_name") or session["sheet_names"][0]
        sheets = _read_any_sheet(session["path"])

        title = data.get("title") or "Data Report"
        group_by = data.get("group_by")
        metrics = data.get("metrics") or []
        formats = data.get("formats") or ["xlsx"]
        all_sheets = bool(data.get("all_sheets")) and len(sheets) > 1

        out_id = str(uuid.uuid4())[:8]
        result = {}

        if all_sheets:
            sheet_configs = {}
            for name, sdf in sheets.items():
                if name == sheet_name:
                    sheet_configs[name] = {"group_by": group_by, "metrics": metrics}
                else:
                    analysis = analyze_dataframe(sdf)
                    sheet_configs[name] = {
                        "group_by": (analysis["suggested_group_by"] or [None])[0],
                        "metrics": analysis["suggested_metrics"][:3],
                    }

            if "xlsx" in formats:
                xlsx_name = f"report_{out_id}.xlsx"
                xlsx_path = os.path.join(OUTPUT_DIR, xlsx_name)
                build_xlsx_report_multi(sheets, xlsx_path, title=title, sheet_configs=sheet_configs)
                result["xlsx"] = xlsx_name

            if "pdf" in formats:
                pdf_name = f"report_{out_id}.pdf"
                pdf_path = os.path.join(OUTPUT_DIR, pdf_name)
                build_pdf_report_multi(sheets, pdf_path, title=title, sheet_configs=sheet_configs)
                result["pdf"] = pdf_name
        else:
            df = sheets[sheet_name]

            if "xlsx" in formats:
                xlsx_name = f"report_{out_id}.xlsx"
                xlsx_path = os.path.join(OUTPUT_DIR, xlsx_name)
                build_xlsx_report(df, xlsx_path, title=title, group_by=group_by, metrics=metrics)
                result["xlsx"] = xlsx_name

            if "pdf" in formats:
                pdf_name = f"report_{out_id}.pdf"
                pdf_path = os.path.join(OUTPUT_DIR, pdf_name)
                build_pdf_report(df, pdf_path, title=title, group_by=group_by, metrics=metrics)
                result["pdf"] = pdf_name

        return jsonify(result)
    except Exception as e:
        traceback.print_exc()
        return jsonify({"error": str(e)}), 500


@app.route("/api/download/<filename>", methods=["GET"])
def download(filename):
    return send_from_directory(OUTPUT_DIR, filename, as_attachment=True)


if __name__ == "__main__":
    # Local dev only. In production (Railway) gunicorn runs `app:app` per
    # the Procfile, so this block never executes there.
    port = int(os.environ.get("PORT", 5000))
    app.run(debug=True, port=port)
