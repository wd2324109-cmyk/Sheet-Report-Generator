"""
Builds a professional PDF report from a DataFrame: cover section, key metric
summary, a group-by breakdown table, a bar chart, and the full data table.
"""
import io
import os
import tempfile
from datetime import datetime

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import pandas as pd

from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib import colors
from reportlab.lib.units import cm
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image,
    PageBreak, HRFlowable,
)
from reportlab.lib.enums import TA_LEFT, TA_CENTER

NAVY = colors.HexColor("#1F3864")
GOLD = colors.HexColor("#C9A227")
LIGHT_BLUE = colors.HexColor("#DCE6F1")
GREY = colors.HexColor("#595959")
ROW_BAND = colors.HexColor("#F2F5FA")


def _styles():
    ss = getSampleStyleSheet()
    ss.add(ParagraphStyle(name="ReportTitle", fontName="Helvetica-Bold", fontSize=26,
                           textColor=NAVY, spaceAfter=4, leading=30))
    ss.add(ParagraphStyle(name="ReportSubtitle", fontName="Helvetica-Oblique", fontSize=10,
                           textColor=GREY, spaceAfter=14))
    ss.add(ParagraphStyle(name="SectionHeading", fontName="Helvetica-Bold", fontSize=14,
                           textColor=NAVY, spaceBefore=18, spaceAfter=8))
    ss.add(ParagraphStyle(name="CardLabel", fontName="Helvetica-Bold", fontSize=8.5,
                           textColor=colors.white, alignment=TA_CENTER))
    ss.add(ParagraphStyle(name="CardValue", fontName="Helvetica-Bold", fontSize=17,
                           textColor=NAVY, alignment=TA_CENTER))
    ss.add(ParagraphStyle(name="FooterNote", fontName="Helvetica-Oblique", fontSize=8,
                           textColor=GREY))
    return ss


def _metric_cards(styles, cards, avail_width):
    """cards: list of (label, value_str) -> a Table styled as KPI cards."""
    label_row = [Paragraph(label, styles["CardLabel"]) for label, _ in cards]
    value_row = [Paragraph(value, styles["CardValue"]) for _, value in cards]
    n = len(cards)
    col_width = avail_width / max(n, 1)
    t = Table([label_row, value_row], colWidths=[col_width] * n, rowHeights=[20, 34])
    style = [
        ("BACKGROUND", (0, 0), (-1, 0), NAVY),
        ("BACKGROUND", (0, 1), (-1, 1), LIGHT_BLUE),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("ALIGN", (0, 0), (-1, -1), "CENTER"),
        ("BOX", (0, 0), (-1, -1), 0.5, colors.HexColor("#B7C3D0")),
        ("INNERGRID", (0, 0), (-1, -1), 0.5, colors.white),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]
    t.setStyle(TableStyle(style))
    return t


def _make_bar_chart_image(labels, values, title, x_label, y_label):
    fig, ax = plt.subplots(figsize=(7.2, 3.6), dpi=200)
    bars = ax.bar(labels, values, color="#1F3864", width=0.6, zorder=3)
    # highlight the top bar in gold
    if bars:
        top_idx = max(range(len(values)), key=lambda i: values[i])
        bars[top_idx].set_color("#C9A227")

    ax.set_title(title, fontsize=12, fontweight="bold", color="#1F3864", pad=10)
    ax.set_xlabel(x_label, fontsize=9, color="#595959")
    ax.set_ylabel(y_label, fontsize=9, color="#595959")
    ax.yaxis.set_major_locator(mticker.MaxNLocator(integer=True))
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.grid(axis="y", color="#E3E7EC", zorder=0)
    plt.xticks(rotation=35, ha="right", fontsize=8)
    plt.yticks(fontsize=8)
    plt.tight_layout()

    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=200)
    plt.close(fig)
    buf.seek(0)
    return buf


def _estimate_col_width(df, col, min_w=1.35 * cm, max_w=3.3 * cm):
    """Rough content-based width estimate, clamped to a sane range so no
    column can ever collapse to (or below) zero after padding."""
    try:
        sample = df[col].astype(str).values[:200]
        max_len = max([len(str(col))] + [len(v) for v in sample])
    except Exception:
        max_len = len(str(col))
    est = max_len * 5.0 + 12  # ~5pt/char at ~7.5pt font, plus cell padding
    return min(max(est, min_w), max_w)


def _chunk_columns(df, avail_width, anchor_cols=1):
    """Split a wide DataFrame's columns into groups that each fit within
    avail_width, repeating the first `anchor_cols` columns (e.g. an ID or
    name column) in every group so each printed block stays readable on
    its own. Returns (anchor_column_names, [group_column_names, ...], widths_dict)."""
    cols = list(df.columns)
    anchor = cols[:anchor_cols]
    rest = cols[anchor_cols:]
    widths = {c: _estimate_col_width(df, c) for c in cols}
    anchor_width = sum(widths[c] for c in anchor)

    # Guarantee at least one non-anchor column per chunk even if it alone
    # would exceed avail_width (better an overflowing table than an
    # infinite loop / an empty chunk).
    chunks, current, current_width = [], [], anchor_width
    for c in rest:
        w = widths[c]
        if current and current_width + w > avail_width:
            chunks.append(current)
            current, current_width = [], anchor_width
        current.append(c)
        current_width += w
    if current:
        chunks.append(current)
    if not chunks and rest:
        chunks = [rest]
    return anchor, chunks, widths


def _fit_widths(width_list, avail_width):
    """Scale a list of column widths down proportionally if their sum
    exceeds the available width, so a Table never receives colWidths that
    overflow the page."""
    total = sum(width_list)
    if total > avail_width and total > 0:
        scale = avail_width / total
        return [w * scale for w in width_list]
    return width_list


def _df_to_table(df, styles, max_rows=None, col_widths=None, font_size=7.5):
    display_df = df if max_rows is None else df.head(max_rows)
    header_style = ParagraphStyle(
        name="th", fontName="Helvetica-Bold", fontSize=font_size, textColor=colors.white,
        alignment=TA_CENTER, leading=font_size + 2)
    headers = [Paragraph(str(c), header_style) for c in display_df.columns]

    cell_style = ParagraphStyle(name="td", fontName="Helvetica", fontSize=font_size,
                                 textColor=colors.HexColor("#262626"), alignment=TA_CENTER,
                                 leading=font_size + 2)
    body = []
    for _, row in display_df.iterrows():
        body.append([Paragraph("" if pd_isna(v) else str(v), cell_style) for v in row])

    data = [headers] + body
    # col_widths must always be explicit and must always fit avail width --
    # letting reportlab auto-size a wide table is what causes a negative
    # available-width crash inside Paragraph.wrap().
    t = Table(data, colWidths=col_widths, repeatRows=1)
    style = [
        ("BACKGROUND", (0, 0), (-1, 0), NAVY),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#D5DCE5")),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 3),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
    ]
    for i in range(1, len(data)):
        if i % 2 == 0:
            style.append(("BACKGROUND", (0, i), (-1, i), ROW_BAND))
    t.setStyle(TableStyle(style))
    return t


def pd_isna(v):
    try:
        import pandas as pd
        return pd.isna(v) or v == ""
    except Exception:
        return v is None


def _build_dataset_section(df, styles, avail_width, tmp_files, group_by=None, metrics=None, heading=None):
    """Build the flowables (KPI cards, breakdown+chart, full data table) for
    one sheet's worth of data. Shared by both the single-sheet and the
    all-tabs report builders so every tab gets the same treatment."""
    df = df.copy()
    df.columns = [str(c).strip() for c in df.columns]
    metrics = [m for m in (metrics or []) if m in df.columns]
    if group_by not in df.columns:
        group_by = None

    story = []

    if heading:
        story.append(Paragraph(heading, styles["ReportTitle"]))
        story.append(HRFlowable(width="100%", thickness=2, color=GOLD, spaceAfter=14))

    # ---- KPI cards ----
    cards = [("TOTAL RECORDS", f"{len(df):,}")]
    for m in metrics[:3]:
        try:
            total = pd.to_numeric(df[m], errors="coerce").sum()
            cards.append((m.upper(), f"{total:,.0f}"))
        except Exception:
            pass
    story.append(_metric_cards(styles, cards[:4], avail_width))
    story.append(Spacer(1, 10))

    # ---- Group-by breakdown + chart ----
    if group_by:
        story.append(Paragraph(f"Breakdown by {group_by}", styles["SectionHeading"]))

        def _metric_header(m):
            return m if m.lower().startswith("total") else f"Total {m}"

        grouped = df.groupby(group_by, dropna=True)
        if metrics:
            summary = grouped.agg(Count=(group_by, "size"),
                                   **{_metric_header(m): (m, lambda s: pd.to_numeric(s, errors="coerce").sum())
                                      for m in metrics[:3]})
        else:
            summary = grouped.size().to_frame("Count")
        summary = summary.reset_index().sort_values(by=group_by)

        n_cols = len(summary.columns)
        col_width = avail_width / n_cols
        story.append(_df_to_table(summary, styles, col_widths=[col_width] * n_cols))
        story.append(Spacer(1, 14))

        chart_values_col = _metric_header(metrics[0]) if metrics else "Count"
        img_buf = _make_bar_chart_image(
            labels=summary[group_by].astype(str).tolist(),
            values=summary[chart_values_col].tolist(),
            title=f"{chart_values_col} by {group_by}",
            x_label=group_by,
            y_label=chart_values_col,
        )
        tmp_path = tempfile.mktemp(suffix=".png")
        with open(tmp_path, "wb") as fh:
            fh.write(img_buf.read())
        tmp_files.append(tmp_path)
        story.append(Image(tmp_path, width=avail_width, height=avail_width * 3.6 / 7.2))
        story.append(Spacer(1, 10))

    # ---- Full data table ----
    story.append(PageBreak())
    story.append(Paragraph("Detailed Data", styles["SectionHeading"]))
    max_preview = 500
    display_df = df.head(max_preview)
    if len(df) > max_preview:
        story.append(Paragraph(
            f"Showing first {max_preview:,} of {len(df):,} records.",
            styles["FooterNote"]))
        story.append(Spacer(1, 6))

    n_cols = len(display_df.columns)
    if n_cols == 0:
        pass
    elif n_cols <= 10:
        # Fits comfortably as a single table -- even split, always explicit.
        col_width = avail_width / n_cols
        story.append(_df_to_table(display_df, styles,
                                   col_widths=[col_width] * n_cols))
    else:
        # Too many columns for one table width: repeat the first column
        # (an ID/name column, usually) as an anchor and print the rest in
        # side-by-side-safe column groups, stacked one under another, each
        # sized to always fit within avail_width.
        font_size = 7.0 if n_cols <= 16 else 6.0
        anchor, chunks, widths = _chunk_columns(display_df, avail_width, anchor_cols=1)
        for i, chunk_cols in enumerate(chunks):
            cols_in_block = anchor + chunk_cols
            block_df = display_df[cols_in_block]
            block_widths = _fit_widths([widths[c] for c in cols_in_block], avail_width)
            if len(chunks) > 1:
                story.append(Paragraph(f"Columns — group {i + 1} of {len(chunks)}",
                                        styles["FooterNote"]))
                story.append(Spacer(1, 3))
            story.append(_df_to_table(block_df, styles, col_widths=block_widths,
                                       font_size=font_size))
            story.append(Spacer(1, 10))

    return story


def build_pdf_report(df, output_path, title="Data Report", group_by=None, metrics=None):
    styles = _styles()
    n_total_cols = len(df.columns)
    page_size = landscape(A4) if n_total_cols > 8 else A4
    doc = SimpleDocTemplate(output_path, pagesize=page_size,
                             topMargin=1.6 * cm, bottomMargin=1.6 * cm,
                             leftMargin=1.6 * cm, rightMargin=1.6 * cm)
    avail_width = page_size[0] - doc.leftMargin - doc.rightMargin
    story = []

    # ---- Cover / header ----
    story.append(Paragraph(title, styles["ReportTitle"]))
    story.append(Paragraph(f"Generated on {datetime.now().strftime('%d %b %Y, %I:%M %p')}",
                            styles["ReportSubtitle"]))
    story.append(HRFlowable(width="100%", thickness=2, color=GOLD, spaceAfter=14))

    tmp_files = []
    story += _build_dataset_section(df, styles, avail_width, tmp_files, group_by=group_by, metrics=metrics)

    story.append(Spacer(1, 12))
    story.append(Paragraph(
        "This report was generated automatically from the uploaded dataset.",
        styles["FooterNote"]))

    doc.build(story)

    for p in tmp_files:
        try:
            os.remove(p)
        except OSError:
            pass


def build_pdf_report_multi(sheets, output_path, title="Data Report", sheet_configs=None):
    """Build one PDF that studies every tab in `sheets` ({sheet_name:
    DataFrame}): a cover page with a workbook overview table, followed by
    a full KPI/breakdown/data section per tab."""
    sheet_configs = sheet_configs or {}
    styles = _styles()
    max_cols = max((len(df.columns) for df in sheets.values()), default=0)
    page_size = landscape(A4) if max_cols > 8 else A4
    doc = SimpleDocTemplate(output_path, pagesize=page_size,
                             topMargin=1.6 * cm, bottomMargin=1.6 * cm,
                             leftMargin=1.6 * cm, rightMargin=1.6 * cm)
    avail_width = page_size[0] - doc.leftMargin - doc.rightMargin
    story = []
    tmp_files = []

    # ---- Cover / header ----
    story.append(Paragraph(title, styles["ReportTitle"]))
    n_tabs = len(sheets)
    story.append(Paragraph(
        f"Generated on {datetime.now().strftime('%d %b %Y, %I:%M %p')} — "
        f"{n_tabs} tab{'s' if n_tabs != 1 else ''} analyzed",
        styles["ReportSubtitle"]))
    story.append(HRFlowable(width="100%", thickness=2, color=GOLD, spaceAfter=14))

    # ---- Workbook overview table ----
    story.append(Paragraph("Workbook Overview", styles["SectionHeading"]))
    overview_df = pd.DataFrame({
        "Tab": list(sheets.keys()),
        "Rows": [len(d) for d in sheets.values()],
        "Columns": [len(d.columns) for d in sheets.values()],
    })
    n_cols = len(overview_df.columns)
    col_width = avail_width / n_cols
    story.append(_df_to_table(overview_df, styles, col_widths=[col_width] * n_cols))
    story.append(Spacer(1, 10))

    # ---- Per-tab sections ----
    for name, df in sheets.items():
        cfg = sheet_configs.get(name) or {}
        story.append(PageBreak())
        story += _build_dataset_section(
            df, styles, avail_width, tmp_files,
            group_by=cfg.get("group_by"), metrics=cfg.get("metrics"),
            heading=str(name),
        )

    story.append(Spacer(1, 12))
    story.append(Paragraph(
        "This report was generated automatically from every tab of the uploaded workbook.",
        styles["FooterNote"]))

    doc.build(story)

    for p in tmp_files:
        try:
            os.remove(p)
        except OSError:
            pass
