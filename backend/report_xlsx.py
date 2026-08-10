"""
Builds a professional, formula-driven XLSX report from a DataFrame:
  - Summary sheet: title, meta info, key totals, group-by breakdown table
    (COUNTIFS/SUMIFS formulas) and a bar chart
  - Data sheet: the raw data, styled as a table with header, borders,
    banding, autofilter and frozen header row
"""
import re
from datetime import datetime

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter
from openpyxl.chart import BarChart, Reference
from openpyxl.worksheet.table import Table, TableStyleInfo

NAVY = "1F3864"
GOLD = "C9A227"
LIGHT_BLUE = "DCE6F1"
WHITE = "FFFFFF"
GREY_TEXT = "595959"
BORDER_COLOR = "B7C3D0"

FONT_NAME = "Arial"

thin_border = Border(
    left=Side(style="thin", color=BORDER_COLOR),
    right=Side(style="thin", color=BORDER_COLOR),
    top=Side(style="thin", color=BORDER_COLOR),
    bottom=Side(style="thin", color=BORDER_COLOR),
)


def _safe_col_letter(idx):
    return get_column_letter(idx)


def _clean_headers(df):
    df = df.copy()
    df.columns = [str(c).strip() for c in df.columns]
    return df


def build_xlsx_report(df, output_path, title="Data Report", group_by=None, metrics=None):
    df = _clean_headers(df)
    metrics = [m for m in (metrics or []) if m in df.columns]
    if group_by not in df.columns:
        group_by = None

    wb = Workbook()

    # ---------------- Data sheet ----------------
    data_ws = wb.active
    data_ws.title = "Data"
    _write_data_sheet(data_ws, df)

    # ---------------- Summary sheet ----------------
    summary_ws = wb.create_sheet("Summary", 0)
    _write_summary_sheet(summary_ws, df, title=title, group_by=group_by, metrics=metrics,
                          data_sheet_name="Data")

    wb.save(output_path)


def _safe_sheet_title(name, suffix="", used=None):
    """Excel sheet names must be <=31 chars and can't contain []:*?/\\.
    Sanitize, truncate, and de-dupe against `used` (a set the caller
    maintains across calls)."""
    base = re.sub(r'[\[\]:\*\?/\\]', "_", str(name)).strip() or "Sheet"
    max_base_len = max(31 - len(suffix), 1)
    title = f"{base[:max_base_len]}{suffix}"[:31]
    if used is not None:
        original, i = title, 2
        while title in used:
            tag = f"_{i}"
            title = f"{original[: max(31 - len(tag), 1)]}{tag}"
            i += 1
        used.add(title)
    return title


def build_xlsx_report_multi(sheets, output_path, title="Data Report", sheet_configs=None):
    """Build a workbook-wide report that studies every tab in `sheets`
    ({sheet_name: DataFrame}), not just the first one.

    sheet_configs: optional {sheet_name: {"group_by": ..., "metrics": [...]}}.
    Produces one "Overview" tab plus a Data + Summary sheet pair per tab.
    """
    sheet_configs = sheet_configs or {}
    wb = Workbook()
    wb.remove(wb.active)
    used_titles = {"Overview"}

    overview_ws = wb.create_sheet("Overview", 0)
    _write_overview_sheet(overview_ws, sheets, title=title)

    for name, raw_df in sheets.items():
        df = _clean_headers(raw_df)
        cfg = sheet_configs.get(name) or {}
        group_by = cfg.get("group_by")
        metrics = [m for m in (cfg.get("metrics") or []) if m in df.columns]
        if group_by not in df.columns:
            group_by = None

        data_title = _safe_sheet_title(name, suffix=" (Data)", used=used_titles)
        summary_title = _safe_sheet_title(name, suffix=" (Summary)", used=used_titles)

        data_ws = wb.create_sheet(data_title)
        _write_data_sheet(data_ws, df)

        summary_ws = wb.create_sheet(summary_title)
        _write_summary_sheet(summary_ws, df, title=str(name), group_by=group_by,
                              metrics=metrics, data_sheet_name=data_title)

    wb.save(output_path)


def _write_overview_sheet(ws, sheets, title):
    ws.sheet_view.showGridLines = False
    for col, width in zip("ABCDE", [4, 34, 14, 14, 4]):
        ws.column_dimensions[col].width = width

    ws.merge_cells("B2:D2")
    title_cell = ws["B2"]
    title_cell.value = title
    title_cell.font = Font(name=FONT_NAME, size=22, bold=True, color=NAVY)
    title_cell.alignment = Alignment(horizontal="left", vertical="center")

    ws.merge_cells("B3:D3")
    sub_cell = ws["B3"]
    sub_cell.value = (
        f"Generated on {datetime.now().strftime('%d %b %Y, %I:%M %p')} — "
        f"{len(sheets)} tab{'s' if len(sheets) != 1 else ''} analyzed"
    )
    sub_cell.font = Font(name=FONT_NAME, size=10.5, italic=True, color=GREY_TEXT)

    gold_bar_row = 4
    for col_idx in range(2, 5):
        ws.cell(row=gold_bar_row, column=col_idx).fill = PatternFill(
            start_color=GOLD, end_color=GOLD, fill_type="solid"
        )
    ws.row_dimensions[gold_bar_row].height = 4

    header_row = 6
    headers = ["Tab", "Rows", "Columns"]
    for c_idx, h in enumerate(headers, start=2):
        cell = ws.cell(row=header_row, column=c_idx, value=h)
        cell.font = Font(name=FONT_NAME, size=10.5, bold=True, color=WHITE)
        cell.fill = PatternFill(start_color=NAVY, end_color=NAVY, fill_type="solid")
        cell.alignment = Alignment(horizontal="center", vertical="center")
        cell.border = thin_border

    for r_offset, (name, df) in enumerate(sheets.items(), start=1):
        r = header_row + r_offset
        for c_idx, value in enumerate([name, len(df), len(df.columns)], start=2):
            cell = ws.cell(row=r, column=c_idx, value=value)
            cell.font = Font(name=FONT_NAME, size=10.5)
            cell.border = thin_border
            cell.alignment = Alignment(horizontal="center", vertical="center")
            if r_offset % 2 == 0:
                cell.fill = PatternFill(start_color="F2F5FA", end_color="F2F5FA", fill_type="solid")

    footer_row = header_row + len(sheets) + 3
    ws.merge_cells(f"B{footer_row}:D{footer_row}")
    note = ws.cell(
        row=footer_row, column=2,
        value="Every tab in the workbook has its own Summary and Data sheet below, "
              "generated from that tab's own data.",
    )
    note.font = Font(name=FONT_NAME, size=9, italic=True, color=GREY_TEXT)


def _write_data_sheet(ws, df):
    n_rows, n_cols = df.shape
    headers = list(df.columns)

    header_fill = PatternFill(start_color=NAVY, end_color=NAVY, fill_type="solid")
    header_font = Font(name=FONT_NAME, size=11, bold=True, color=WHITE)
    body_font = Font(name=FONT_NAME, size=10.5, color="262626")
    band_fill = PatternFill(start_color="F2F5FA", end_color="F2F5FA", fill_type="solid")

    for c_idx, header in enumerate(headers, start=1):
        cell = ws.cell(row=1, column=c_idx, value=header)
        cell.font = header_font
        cell.fill = header_fill
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = thin_border

    for r_idx, row in enumerate(df.itertuples(index=False), start=2):
        for c_idx, value in enumerate(row, start=1):
            if value is None or (isinstance(value, float) and value != value):
                value = ""
            cell = ws.cell(row=r_idx, column=c_idx, value=value)
            cell.font = body_font
            cell.border = thin_border
            cell.alignment = Alignment(horizontal="center", vertical="center")
            if r_idx % 2 == 0:
                cell.fill = band_fill

    # Column widths
    for c_idx, header in enumerate(headers, start=1):
        try:
            max_len = max(
                [len(str(header))] + [len(str(v)) for v in df.iloc[:, c_idx - 1].astype(str).values[:200]]
            )
        except Exception:
            max_len = len(str(header))
        ws.column_dimensions[_safe_col_letter(c_idx)].width = min(max(12, max_len + 2), 40)

    ws.freeze_panes = "A2"
    ws.row_dimensions[1].height = 24

    if n_rows > 0 and n_cols > 0:
        last_col = _safe_col_letter(n_cols)
        table_ref = f"A1:{last_col}{n_rows + 1}"
        # Table names must be unique across the whole workbook, so derive
        # one from the sheet title (sanitized to word chars) rather than
        # hardcoding "DataTable" -- otherwise a second Data sheet in a
        # multi-tab report collides with the first.
        safe_name = re.sub(r"\W+", "_", ws.title).strip("_") or "Sheet"
        table_name = f"Tbl_{safe_name}"[:255]
        table = Table(displayName=table_name, ref=table_ref)
        table.tableStyleInfo = TableStyleInfo(
            name="TableStyleMedium2", showRowStripes=False, showFirstColumn=False
        )
        ws.add_table(table)


def _write_summary_sheet(ws, df, title, group_by, metrics, data_sheet_name):
    n_rows = len(df)
    n_cols = len(df.columns)

    ws.sheet_view.showGridLines = False
    for col, width in zip("ABCDEFGH", [4, 30, 18, 18, 18, 18, 4, 4]):
        ws.column_dimensions[col].width = width

    # Title band
    ws.merge_cells("B2:F2")
    title_cell = ws["B2"]
    title_cell.value = title
    title_cell.font = Font(name=FONT_NAME, size=22, bold=True, color=NAVY)
    title_cell.alignment = Alignment(horizontal="left", vertical="center")

    ws.merge_cells("B3:F3")
    sub_cell = ws["B3"]
    sub_cell.value = f"Generated on {datetime.now().strftime('%d %b %Y, %I:%M %p')}"
    sub_cell.font = Font(name=FONT_NAME, size=10.5, italic=True, color=GREY_TEXT)

    gold_bar_row = 4
    for col_idx in range(2, 7):
        c = ws.cell(row=gold_bar_row, column=col_idx)
        c.fill = PatternFill(start_color=GOLD, end_color=GOLD, fill_type="solid")
    ws.row_dimensions[gold_bar_row].height = 4

    # -------- Key metric cards (row 6-8) --------
    card_row = 6
    cards = []
    last_row = n_rows + 1
    cards.append(("Total Records", f"=COUNTA('{data_sheet_name}'!A2:A{last_row})"))
    for m in metrics[:3]:
        col_letter = _safe_col_letter(list(df.columns).index(m) + 1)
        cards.append((f"Total {m}", f"=SUM('{data_sheet_name}'!{col_letter}2:{col_letter}{last_row})"))

    card_col_starts = [2, 3, 4, 5][: len(cards)]
    # If more than 4 cards, wrap by only showing first 4 (summary stays clean)
    cards = cards[:4]

    for i, (label, formula) in enumerate(cards):
        col = 2 + i
        col_letter = _safe_col_letter(col)
        label_cell = ws.cell(row=card_row, column=col, value=label)
        label_cell.font = Font(name=FONT_NAME, size=9.5, bold=True, color=WHITE)
        label_cell.fill = PatternFill(start_color=NAVY, end_color=NAVY, fill_type="solid")
        label_cell.alignment = Alignment(horizontal="center", vertical="center")
        label_cell.border = thin_border
        ws.row_dimensions[card_row].height = 20

        value_cell = ws.cell(row=card_row + 1, column=col, value=formula)
        value_cell.font = Font(name=FONT_NAME, size=16, bold=True, color=NAVY)
        value_cell.fill = PatternFill(start_color=LIGHT_BLUE, end_color=LIGHT_BLUE, fill_type="solid")
        value_cell.alignment = Alignment(horizontal="center", vertical="center")
        value_cell.border = thin_border
        value_cell.number_format = "#,##0"
        ws.row_dimensions[card_row + 1].height = 30

    # -------- Group-by breakdown table --------
    table_start_row = card_row + 4  # row 10
    if group_by:
        groups = sorted([g for g in df[group_by].dropna().unique().tolist()], key=lambda x: str(x))
        group_col_letter = _safe_col_letter(list(df.columns).index(group_by) + 1)

        header_row = table_start_row
        ws.cell(row=header_row - 1, column=2, value=f"Breakdown by {group_by}").font = Font(
            name=FONT_NAME, size=13, bold=True, color=NAVY
        )

        def _metric_header(m):
            return m if m.lower().startswith("total") else f"Total {m}"

        headers = [group_by, "Count"] + [_metric_header(m) for m in metrics[:3]]
        for c_idx, h in enumerate(headers, start=2):
            cell = ws.cell(row=header_row, column=c_idx, value=h)
            cell.font = Font(name=FONT_NAME, size=10.5, bold=True, color=WHITE)
            cell.fill = PatternFill(start_color=NAVY, end_color=NAVY, fill_type="solid")
            cell.alignment = Alignment(horizontal="center", vertical="center")
            cell.border = thin_border

        for r_offset, group_val in enumerate(groups, start=1):
            r = header_row + r_offset
            safe_val = str(group_val).replace('"', '""')

            name_cell = ws.cell(row=r, column=2, value=group_val)
            name_cell.font = Font(name=FONT_NAME, size=10.5)
            name_cell.border = thin_border
            name_cell.alignment = Alignment(horizontal="center", vertical="center")

            count_formula = (
                f"=COUNTIFS('{data_sheet_name}'!{group_col_letter}2:{group_col_letter}{last_row},"
                f"\"{safe_val}\")"
            )
            count_cell = ws.cell(row=r, column=3, value=count_formula)
            count_cell.font = Font(name=FONT_NAME, size=10.5)
            count_cell.border = thin_border
            count_cell.alignment = Alignment(horizontal="center", vertical="center")
            count_cell.number_format = "#,##0"

            for m_idx, m in enumerate(metrics[:3]):
                m_col_letter = _safe_col_letter(list(df.columns).index(m) + 1)
                sum_formula = (
                    f"=SUMIFS('{data_sheet_name}'!{m_col_letter}2:{m_col_letter}{last_row},"
                    f"'{data_sheet_name}'!{group_col_letter}2:{group_col_letter}{last_row},\"{safe_val}\")"
                )
                cell = ws.cell(row=r, column=4 + m_idx, value=sum_formula)
                cell.font = Font(name=FONT_NAME, size=10.5)
                cell.border = thin_border
                cell.alignment = Alignment(horizontal="center", vertical="center")
                cell.number_format = "#,##0"

            if r_offset % 2 == 0:
                for c_idx in range(2, 2 + len(headers)):
                    ws.cell(row=r, column=c_idx).fill = PatternFill(
                        start_color="F2F5FA", end_color="F2F5FA", fill_type="solid"
                    )

        last_group_row = header_row + len(groups)

        # ---- Bar chart from the breakdown table ----
        if groups:
            chart = BarChart()
            chart.type = "col"
            chart.style = 10
            chart.title = f"{metrics[0] if metrics else 'Count'} by {group_by}"
            chart.y_axis.title = metrics[0] if metrics else "Count"
            chart.x_axis.title = group_by
            chart.height = 9
            chart.width = 20

            value_col = 4 if metrics else 3  # use first metric sum col, else count col
            data_ref = Reference(ws, min_col=value_col, min_row=header_row,
                                  max_row=last_group_row, max_col=value_col)
            cats_ref = Reference(ws, min_col=2, min_row=header_row + 1, max_row=last_group_row)
            chart.add_data(data_ref, titles_from_data=True)
            chart.set_categories(cats_ref)
            chart.legend = None

            anchor_col = 2 + len(headers) + 1
            anchor_cell = f"{_safe_col_letter(anchor_col)}{header_row}"
            ws.add_chart(chart, anchor_cell)

    # Footer note
    footer_row = table_start_row + (len(df[group_by].dropna().unique()) if group_by else 0) + 6
    ws.merge_cells(f"B{footer_row}:F{footer_row}")
    note = ws.cell(row=footer_row, column=2,
                    value="All figures are calculated live from the Data sheet. "
                          "Edit the Data sheet and totals will update automatically.")
    note.font = Font(name=FONT_NAME, size=9, italic=True, color=GREY_TEXT)
