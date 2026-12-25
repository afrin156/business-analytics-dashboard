"""Clean the data, run SQL analysis, flag anomalies and build an Excel dashboard."""
import re
import sqlite3
from pathlib import Path

import numpy as np
import pandas as pd
from openpyxl import Workbook
from openpyxl.chart import BarChart, LineChart, Reference
from openpyxl.styles import Font, PatternFill

OUT = Path("output")
OUT.mkdir(exist_ok=True)


def clean(raw):
    issues = []

    def log(rows, issue, action):
        issues.extend({"order_id": o, "issue": issue, "action": action} for o in rows.order_id)

    dup = raw.duplicated()
    log(raw[dup], "Duplicate row", "Removed")
    df = raw[~dup].copy()

    bad = df.units <= 0
    log(df[bad], "Invalid quantity", "Removed")
    df = df[~bad].copy()

    missing = df.region.isna()
    log(df[missing], "Missing region", "Set to Unknown")
    df["region"] = df.region.fillna("Unknown")
    wrong_case = df.region != df.region.str.title()
    log(df[wrong_case], "Inconsistent region text", "Standardised")
    df["region"] = df.region.str.title()

    no_cost = df.unit_cost.isna()
    log(df[no_cost], "Missing unit cost", "Estimated from category cost ratio")
    ratio = (df.unit_cost / df.unit_price).groupby(df.category).transform("median")
    df["unit_cost"] = df.unit_cost.fillna((df.unit_price * ratio).round(2))

    df["revenue"] = (df.units * df.unit_price * (1 - df.discount_pct / 100)).round(2)
    df["profit"] = (df.revenue - df.units * df.unit_cost).round(2)
    return df, pd.DataFrame(issues)


def find_anomalies(df):
    """Robust z-score (median and MAD) within each category, plus loss-making orders."""
    group = df.groupby("category").revenue
    median = group.transform("median")
    mad = (df.revenue - median).abs().groupby(df.category).transform("median")
    z = 0.6745 * (df.revenue - median) / mad.replace(0, np.nan)
    high, loss = z > 3.5, df.profit < 0
    reason = np.select([high & loss, high, loss],
                       ["High revenue and loss", "Unusually high revenue", "Loss-making order"], "")
    flagged = df.assign(robust_z=z.round(2), reason=reason)
    return flagged[flagged.reason != ""].sort_values("revenue", ascending=False)


def run_sql(df):
    text = Path("sql/queries.sql").read_text()
    parts = re.split(r"-- name: (\w+)\n", text)[1:]
    con = sqlite3.connect(":memory:")
    df.assign(order_date=df.order_date.dt.strftime("%Y-%m-%d")).to_sql("sales", con, index=False)
    results = {name: pd.read_sql(q, con) for name, q in zip(parts[::2], parts[1::2])}
    con.close()
    return results


def add_sheet(wb, title, frame):
    ws = wb.create_sheet(title)
    ws.append(list(frame.columns))
    for row in frame.itertuples(index=False):
        ws.append([None if pd.isna(v) else v for v in row])
    for cell in ws[1]:
        cell.font = Font(name="Arial", bold=True, color="FFFFFF")
        cell.fill = PatternFill("solid", fgColor="1F4E78")
        ws.column_dimensions[cell.column_letter].width = 20
    ws.freeze_panes = "A2"
    return ws


def add_chart(dash, ws, chart, title, column, anchor):
    chart.title = title
    chart.add_data(Reference(ws, min_col=column, min_row=1, max_row=ws.max_row), titles_from_data=True)
    chart.set_categories(Reference(ws, min_col=1, min_row=2, max_row=ws.max_row))
    chart.legend = None
    chart.roundedCorners = False
    chart.title.overlay = False
    chart.x_axis.delete = False
    chart.y_axis.delete = False
    chart.width, chart.height = 16, 7.5
    dash.add_chart(chart, anchor)


def build_excel(df, anomalies, issues, tables):
    wb = Workbook()
    dash = wb.active
    dash.title = "Dashboard"
    data = add_sheet(wb, "Data", df)
    for cell in data["B"][1:]:
        cell.number_format = "yyyy-mm-dd"

    n = len(df) + 1
    col = {name: f"Data!{data.cell(1, i + 1).column_letter}2:{data.cell(1, i + 1).column_letter}{n}"
           for i, name in enumerate(df.columns)}
    add_sheet(wb, "Anomalies", anomalies)
    kpis = [
        ("Total revenue", f"=SUM({col['revenue']})", "#,##0"),
        ("Total profit", f"=SUM({col['profit']})", "#,##0"),
        ("Profit margin", "=IFERROR(B4/B3,0)", "0.0%"),
        ("Orders", f"=COUNTA({col['order_id']})", "#,##0"),
        ("Average order value", "=IFERROR(B3/B6,0)", "#,##0"),
        ("Units sold", f"=SUM({col['units']})", "#,##0"),
        ("Flagged records", f"=COUNTA(Anomalies!A2:A{len(anomalies) + 1})", "#,##0"),
    ]
    dash["A1"] = "Business Performance Dashboard (synthetic data, INR)"
    dash["A1"].font = Font(name="Arial", size=16, bold=True)
    for row, (label, formula, fmt) in enumerate(kpis, start=3):
        dash.cell(row, 1, label).font = Font(name="Arial", bold=True)
        dash.cell(row, 2, formula).number_format = fmt
    dash.column_dimensions["A"].width = 24
    dash.column_dimensions["B"].width = 18

    sheets = {name: add_sheet(wb, name, t) for name, t in tables.items()}
    add_sheet(wb, "Data_Issues", issues)
    add_chart(dash, sheets["monthly_trend"], LineChart(), "Monthly revenue", 3, "D3")
    add_chart(dash, sheets["region_performance"], BarChart(), "Revenue by region", 3, "D19")
    add_chart(dash, sheets["category_performance"], BarChart(), "Profit by category", 4, "D35")
    wb.save(OUT / "dashboard.xlsx")


def main():
    raw = pd.read_csv("data/sales_raw.csv", parse_dates=["order_date"])
    df, issues = clean(raw)
    anomalies = find_anomalies(df)
    tables = run_sql(df)

    df.to_csv(OUT / "sales_clean.csv", index=False, date_format="%Y-%m-%d")
    anomalies.to_csv(OUT / "anomalies.csv", index=False, date_format="%Y-%m-%d")
    issues.to_csv(OUT / "data_issues.csv", index=False)
    build_excel(df, anomalies, issues, tables)

    print(f"Raw rows: {len(raw)} | Clean rows: {len(df)}")
    print(f"Data issues: {len(issues)} | Flagged records: {len(anomalies)}")
    print(tables["region_performance"].to_string(index=False))
    print("Done -> output/dashboard.xlsx")


if __name__ == "__main__":
    main()
