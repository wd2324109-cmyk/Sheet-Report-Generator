"""
Lightweight analysis of an uploaded sheet: detect column types, suggest
sensible group-by (categorical) columns and metric (numeric) columns, and
build a small JSON-safe preview for the frontend.
"""
import math
import pandas as pd

# Column-name hints commonly seen in Tamil Nadu school/student administrative
# sheets. Used only to bias suggestions to the top of the list -- everything
# still works generically if none of these are present.
GROUP_HINTS = [
    "district", "block", "school", "category", "management", "gender",
    "community", "class", "std", "grade", "taluk", "region", "zone",
    "status", "type",
]
ID_HINTS = ["emis", "id", "code", "number", "no.", "roll"]


def _is_probably_id(col_name: str) -> bool:
    name = col_name.lower()
    return any(h in name for h in ID_HINTS)


def analyze_dataframe(df: pd.DataFrame, preview_rows: int = 8):
    df = df.copy()
    df.columns = [str(c).strip() for c in df.columns]

    columns = []
    numeric_cols = []
    categorical_cols = []

    n = len(df)
    for col in df.columns:
        series = df[col]
        dtype = str(series.dtype)
        is_numeric = pd.api.types.is_numeric_dtype(series) and not _is_probably_id(col)
        nunique = int(series.nunique(dropna=True))

        col_info = {
            "name": col,
            "dtype": dtype,
            "numeric": bool(is_numeric),
            "unique_values": nunique,
        }
        columns.append(col_info)

        if is_numeric:
            numeric_cols.append(col)
        elif nunique >= 1 and nunique <= max(50, n):
            # candidate categorical / group-by column
            if not _is_probably_id(col):
                categorical_cols.append((col, nunique))

    # Rank categorical columns: name-hint match first, then low-to-moderate
    # cardinality (good for grouping), excluding near-unique columns (likely
    # free text / names) unless nothing else is available.
    def group_score(item):
        col, nunique = item
        name = col.lower()
        hint_bonus = 0
        for i, hint in enumerate(GROUP_HINTS):
            if hint in name:
                hint_bonus = len(GROUP_HINTS) - i
                break
        # prefer moderate cardinality (2-40 groups)
        cardinality_penalty = 0 if 2 <= nunique <= 40 else 5
        return (-hint_bonus, cardinality_penalty, nunique)

    categorical_cols_sorted = sorted(categorical_cols, key=group_score)
    suggested_group_by = [c for c, _ in categorical_cols_sorted][:8]

    def metric_score(col):
        name = col.lower()
        # Prefer count/total columns first
        for i, hint in enumerate(["total", "count", "students", "boys", "girls", "strength", "number"]):
            if hint in name:
                return (i, name)
        return (99, name)

    suggested_metrics = sorted(numeric_cols, key=metric_score)[:10]

    # Build a JSON-safe preview
    preview_df = df.head(preview_rows)
    preview = []
    for _, row in preview_df.iterrows():
        record = {}
        for col in df.columns:
            val = row[col]
            if pd.isna(val):
                record[col] = ""
            elif isinstance(val, float) and math.isnan(val):
                record[col] = ""
            else:
                record[col] = str(val)
        preview.append(record)

    return {
        "columns": columns,
        "preview": preview,
        "suggested_group_by": suggested_group_by,
        "suggested_metrics": suggested_metrics,
    }


def analyze_workbook(sheets: dict, preview_rows: int = 8) -> dict:
    """Run analyze_dataframe over every tab in a workbook.

    `sheets` is {sheet_name: DataFrame}. Returns {sheet_name: analysis}
    so callers can build a report (or config UI) that reflects every tab,
    not just the first one.
    """
    return {name: analyze_dataframe(df, preview_rows=preview_rows) for name, df in sheets.items()}
