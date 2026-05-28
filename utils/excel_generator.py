"""Excel report generation for Sprint Reporter dashboard metrics."""

from datetime import datetime

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter


DARK = "090909"
PANEL = "151515"
ALT = "202020"
HEADER = "292929"
WHITE = "FFFFFF"
LIGHT = "ECECEC"
GREY = "969696"
GREEN = "10B981"
AMBER = "F59E0B"
RED = "EF4444"


def _border():
    side = Side(style="thin", color="333333")
    return Border(left=side, right=side, top=side, bottom=side)


def _header(ws, headers):
    for index, value in enumerate(headers, 1):
        cell = ws.cell(row=1, column=index, value=value)
        cell.font = Font(name="Calibri", bold=True, color=WHITE, size=10)
        cell.fill = PatternFill("solid", fgColor=HEADER)
        cell.alignment = Alignment(horizontal="center", vertical="center")
        cell.border = _border()
    ws.row_dimensions[1].height = 25


def _rows(ws, values, percent_column=None):
    for row_number, row in enumerate(values, 2):
        fill = PatternFill("solid", fgColor=PANEL if row_number % 2 == 0 else ALT)
        for column_number, value in enumerate(row, 1):
            cell = ws.cell(row=row_number, column=column_number, value=value)
            cell.fill = fill
            cell.font = Font(name="Calibri", color=LIGHT, size=10)
            cell.border = _border()
            if column_number > 1:
                cell.alignment = Alignment(horizontal="center")
        if percent_column:
            percent = float(row[percent_column - 1])
            ws.cell(row=row_number, column=percent_column).font = Font(
                name="Calibri", bold=True, color=GREEN if percent >= 80 else AMBER if percent >= 50 else RED
            )


def _widths(ws, widths):
    for index, width in enumerate(widths, 1):
        ws.column_dimensions[get_column_letter(index)].width = width
    ws.freeze_panes = "A2"


def generate_excel_report(data, output_path):
    workbook = Workbook()
    summary = workbook.active
    summary.title = "Summary"
    summary.sheet_view.showGridLines = False
    summary["A1"] = "AI-POWERED JIRA SPRINT PERFORMANCE AUTOMATION"
    summary["A1"].font = Font(name="Calibri", bold=True, color=WHITE, size=18)
    summary["A1"].fill = PatternFill("solid", fgColor=DARK)
    summary.merge_cells("A1:F1")
    summary.row_dimensions[1].height = 36
    summary["A2"] = "Generated: " + datetime.now().strftime("%d %B %Y %H:%M")
    summary["A2"].font = Font(name="Calibri", color=GREY)
    metrics = [
        ("Total Tickets", data["total"]),
        ("Completed", data["completed"]),
        ("In Progress", data["in_progress"]),
        ("Pending", data["pending"]),
        ("Completion Rate", str(data["completion_rate"]) + "%"),
        ("Story Points", data["total_story_points"]),
        ("Delivered Story Points", data["completed_story_points"]),
        ("Average Utilization", str(data["team_avg_utilization"]) + "%"),
    ]
    summary["A4"] = "Metric"
    summary["B4"] = "Value"
    for cell in summary[4][:2]:
        cell.font = Font(name="Calibri", bold=True, color=WHITE)
        cell.fill = PatternFill("solid", fgColor=HEADER)
        cell.border = _border()
    for index, (name, value) in enumerate(metrics, 5):
        summary.cell(index, 1, name)
        summary.cell(index, 2, value)
        for column in range(1, 3):
            summary.cell(index, column).fill = PatternFill("solid", fgColor=PANEL if index % 2 else ALT)
            summary.cell(index, column).font = Font(name="Calibri", color=LIGHT, bold=column == 2)
            summary.cell(index, column).border = _border()
    summary.column_dimensions["A"].width = 28
    summary.column_dimensions["B"].width = 20

    sheets = [
        ("Team Summary",
         ["Team", "Total Tickets", "Completed", "In Progress", "Pending", "Story Points", "Completion %"],
         [[r["team"], r["total"], r["completed"], r["in_progress"], r["pending"], r["story_points"], r["completion_pct"]]
          for r in data["team_data"]],
         [28, 15, 13, 14, 12, 14, 15], 7),
        ("Project Summary",
         ["Project Name", "Total Tickets", "Completed", "In Progress", "Pending", "Completion %"],
         [[r["project"], r["total"], r["completed"], r["in_progress"], r["pending"], r["completion_pct"]]
          for r in data["project_data"]],
         [32, 15, 13, 14, 12, 15], 6),
        ("Epic Analysis",
         ["Epic", "Total", "Completed", "In Progress", "Pending", "Completion %"],
         [[r["epic"], r["total"], r["completed"], r["in_progress"], r["pending"], r["completion_pct"]]
          for r in data["epic_data"]],
         [34, 12, 13, 14, 12, 15], 6),
        ("Developer Performance",
         ["Developer", "Manager", "Total", "Completed", "In Progress", "Pending", "Story Points", "SP Done", "Utilization %"],
         [[r["developer"], r["manager"], r["total"], r["completed"], r["in_progress"], r["pending"],
           r["story_points"], r["sp_completed"], r["utilization"]] for r in data["dev_data"]],
         [25, 22, 10, 13, 14, 12, 14, 12, 15], 9),
    ]
    for title, headers, rows, widths, percent_column in sheets:
        sheet = workbook.create_sheet(title)
        sheet.sheet_view.showGridLines = False
        _header(sheet, headers)
        _rows(sheet, rows, percent_column)
        _widths(sheet, widths)

    workbook.save(output_path)
