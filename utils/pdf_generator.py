"""PDF report generation for Sprint Reporter dashboard metrics."""

from datetime import datetime
from xml.sax.saxutils import escape

from reportlab.graphics.shapes import Circle, Drawing, Line, Rect, String
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import (
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)


BLACK = colors.HexColor("#111111")
TEXT = colors.HexColor("#333333")
MUTED = colors.HexColor("#666666")
BORDER = colors.HexColor("#D9D9D9")
BOX = colors.HexColor("#F2F2F2")
HEADER = colors.HexColor("#E7E7E7")
ASSIGNED = colors.HexColor("#9ED3F7")
COMPLETED = colors.HexColor("#F5A142")
UTILIZATION = colors.HexColor("#B13CCB")
THRESHOLD = colors.HexColor("#D62728")
GREEN = colors.HexColor("#2E7D32")
RED = colors.HexColor("#C62828")


def safe_text(value, max_len=800):
    text = str(value) if value is not None else ""
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    if len(text) > max_len:
        text = text[:max_len] + "..."
    return escape(text).replace("\n", "<br/>")


def _plain_text(value, max_len=80):
    text = str(value) if value is not None else ""
    text = text.replace("\r", " ").replace("\n", " ")
    return text[:max_len] + "..." if len(text) > max_len else text


def _pct(value):
    return "{}%".format(value)


def _num(value):
    if isinstance(value, float) and value.is_integer():
        return int(value)
    return value


def _section(text, styles):
    return Paragraph(safe_text(text.upper()), styles["section"])


def _footer(canvas, doc):
    canvas.saveState()
    canvas.setStrokeColor(BORDER)
    canvas.line(1.4 * cm, 1.05 * cm, A4[0] - 1.4 * cm, 1.05 * cm)
    canvas.setFillColor(MUTED)
    canvas.setFont("Helvetica", 8)
    canvas.drawCentredString(A4[0] / 2, 0.65 * cm, "Sprint Reporter | Performance Analysis | Page {}".format(doc.page))
    canvas.restoreState()


def _table(rows, widths, header=True, font_size=8):
    cell_style = ParagraphStyle("TableCell", fontName="Helvetica", fontSize=font_size, leading=font_size + 2, textColor=TEXT)
    wrapped_rows = [
        [cell if isinstance(cell, Paragraph) else Paragraph(safe_text(cell, max_len=220), cell_style)
         for cell in row]
        for row in rows
    ]
    table = Table(wrapped_rows, colWidths=widths, repeatRows=1 if header else 0)
    style = [
        ("GRID", (0, 0), (-1, -1), 0.5, BORDER),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("FONTNAME", (0, 0), (-1, -1), "Helvetica"),
        ("FONTSIZE", (0, 0), (-1, -1), font_size),
        ("TEXTCOLOR", (0, 0), (-1, -1), TEXT),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
    ]
    if header:
        style.extend([
            ("BACKGROUND", (0, 0), (-1, 0), HEADER),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("TEXTCOLOR", (0, 0), (-1, 0), BLACK),
        ])
    table.setStyle(TableStyle(style))
    return table


def _summary_card(rows, widths):
    cell_style = ParagraphStyle("SummaryCell", fontName="Helvetica", fontSize=8, leading=10, textColor=TEXT)
    wrapped_rows = [
        [cell if isinstance(cell, Paragraph) else Paragraph(safe_text(cell, max_len=260), cell_style)
         for cell in row]
        for row in rows
    ]
    table = Table(wrapped_rows, colWidths=widths)
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), BOX),
        ("BOX", (0, 0), (-1, -1), 0.7, BORDER),
        ("INNERGRID", (0, 0), (-1, -1), 0.3, colors.white),
        ("FONTNAME", (0, 0), (-1, -1), "Helvetica"),
        ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
        ("FONTNAME", (2, 0), (2, -1), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 8),
        ("TEXTCOLOR", (0, 0), (-1, -1), TEXT),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
    ]))
    return table


def _chart_axes(drawing, x, y, width, height, max_left, max_right=None):
    drawing.add(Line(x, y, x, y + height, strokeColor=BORDER, strokeWidth=0.7))
    drawing.add(Line(x, y, x + width, y, strokeColor=BORDER, strokeWidth=0.7))
    for step in range(1, 5):
        gy = y + height * step / 4
        drawing.add(Line(x, gy, x + width, gy, strokeColor=colors.HexColor("#EEEEEE"), strokeWidth=0.5))
        label = int(max_left * step / 4)
        drawing.add(String(x - 18, gy - 3, str(label), fontSize=6, fillColor=MUTED))
    if max_right:
        for step in range(0, 5):
            gy = y + height * step / 4
            drawing.add(String(x + width + 4, gy - 3, "{}%".format(int(max_right * step / 4)), fontSize=6, fillColor=MUTED))


def employee_chart(employee, threshold, width=17.2 * cm, height=5.6 * cm):
    threshold = float(threshold)
    history = employee.get("sprint_history") or [{"sprint": "Overall", "assigned": 0, "completed": 0, "utilization": 0}]
    drawing = Drawing(width, height)
    drawing.add(String(width / 2, height - 12, "{} - Performance Trend".format(_plain_text(employee.get("developer"), 60)), textAnchor="middle",
                       fontName="Helvetica-Bold", fontSize=8, fillColor=BLACK))

    x, y = 30, 25
    chart_w, chart_h = width - 58, height - 48
    max_tasks = max([item["assigned"] for item in history] + [item["completed"] for item in history] + [1])
    _chart_axes(drawing, x, y, chart_w, chart_h, max_tasks, 100)

    group_w = chart_w / max(len(history), 1)
    bar_w = min(9, group_w / 4)
    points = []
    threshold_y = y + chart_h * threshold / 100
    drawing.add(Line(x, threshold_y, x + chart_w, threshold_y, strokeColor=THRESHOLD, strokeWidth=1, strokeDashArray=[4, 3]))
    drawing.add(String(x + chart_w - 30, threshold_y + 3, "{}% target".format(threshold), fontSize=6, fillColor=THRESHOLD))

    for index, item in enumerate(history):
        cx = x + group_w * index + group_w / 2
        assigned_h = chart_h * item["assigned"] / max_tasks if max_tasks else 0
        completed_h = chart_h * item["completed"] / max_tasks if max_tasks else 0
        drawing.add(Rect(cx - bar_w - 1, y, bar_w, assigned_h, fillColor=ASSIGNED, strokeColor=ASSIGNED))
        drawing.add(Rect(cx + 1, y, bar_w, completed_h, fillColor=COMPLETED, strokeColor=COMPLETED))
        uy = y + chart_h * max(0, min(100, item["utilization"])) / 100
        points.append((cx, uy))
        label = _plain_text(item.get("sprint"), 10)
        drawing.add(String(cx, 9, label, textAnchor="middle", fontSize=5.5, fillColor=MUTED))
    for first, second in zip(points, points[1:]):
        drawing.add(Line(first[0], first[1], second[0], second[1], strokeColor=UTILIZATION, strokeWidth=1.5))
    for px, py in points:
        drawing.add(Circle(px, py, 2, fillColor=UTILIZATION, strokeColor=UTILIZATION))

    legend_y = height - 25
    drawing.add(Rect(x, legend_y, 7, 5, fillColor=ASSIGNED, strokeColor=ASSIGNED))
    drawing.add(String(x + 10, legend_y - 1, "Assigned", fontSize=6, fillColor=MUTED))
    drawing.add(Rect(x + 58, legend_y, 7, 5, fillColor=COMPLETED, strokeColor=COMPLETED))
    drawing.add(String(x + 68, legend_y - 1, "Completed", fontSize=6, fillColor=MUTED))
    drawing.add(Line(x + 126, legend_y + 2, x + 141, legend_y + 2, strokeColor=UTILIZATION, strokeWidth=1.5))
    drawing.add(String(x + 144, legend_y - 1, "Utilization", fontSize=6, fillColor=MUTED))
    return drawing


def team_comparison_chart(data, width=17.2 * cm, height=8.4 * cm):
    rows = sorted(data.get("dev_data", []), key=lambda item: item["utilization"])
    rows = rows[:18]
    drawing = Drawing(width, height)
    drawing.add(String(width / 2, height - 12, "Team Performance Comparison", textAnchor="middle",
                       fontName="Helvetica-Bold", fontSize=11, fillColor=BLACK))
    x, y = 110, 25
    chart_w, chart_h = width - 150, height - 50
    bar_gap = chart_h / max(len(rows), 1)
    threshold = float(data.get("threshold", 80))
    tx = x + chart_w * threshold / 100
    drawing.add(Line(tx, y, tx, y + chart_h, strokeColor=THRESHOLD, strokeWidth=1, strokeDashArray=[4, 3]))
    drawing.add(String(tx + 3, y + chart_h + 2, "{}% target".format(data.get("threshold", 80)), fontSize=7, fillColor=THRESHOLD))
    for index, row in enumerate(rows):
        by = y + bar_gap * index + 2
        bw = chart_w * min(100, row["utilization"]) / 100
        drawing.add(String(5, by + 3, _plain_text(row.get("developer"), 24), fontSize=7, fillColor=TEXT))
        drawing.add(Rect(x, by, bw, max(5, bar_gap - 5), fillColor=ASSIGNED, strokeColor=ASSIGNED))
        drawing.add(String(x + bw + 4, by + 3, _pct(row["utilization"]), fontSize=7, fillColor=TEXT))
    drawing.add(Line(x, y, x + chart_w, y, strokeColor=BORDER))
    return drawing


def sprint_team_chart(data, width=17.2 * cm, height=7.2 * cm):
    sprints = data.get("sprint_data", [])
    drawing = Drawing(width, height)
    drawing.add(String(width / 2, height - 12, "Sprint-wise Team Performance", textAnchor="middle",
                       fontName="Helvetica-Bold", fontSize=11, fillColor=BLACK))
    x, y = 35, 25
    chart_w, chart_h = width - 70, height - 52
    max_tasks = max([item["total"] for item in sprints] + [item["completed"] for item in sprints] + [1])
    _chart_axes(drawing, x, y, chart_w, chart_h, max_tasks, 100)
    group_w = chart_w / max(len(sprints), 1)
    bar_w = min(12, group_w / 4)
    points = []
    for index, item in enumerate(sprints):
        cx = x + group_w * index + group_w / 2
        drawing.add(Rect(cx - bar_w - 1, y, bar_w, chart_h * item["total"] / max_tasks, fillColor=ASSIGNED, strokeColor=ASSIGNED))
        drawing.add(Rect(cx + 1, y, bar_w, chart_h * item["completed"] / max_tasks, fillColor=COMPLETED, strokeColor=COMPLETED))
        points.append((cx, y + chart_h * min(100, item["completion_pct"]) / 100))
        drawing.add(String(cx, 9, _plain_text(item.get("sprint"), 12), textAnchor="middle", fontSize=6, fillColor=MUTED))
    for first, second in zip(points, points[1:]):
        drawing.add(Line(first[0], first[1], second[0], second[1], strokeColor=UTILIZATION, strokeWidth=1.5))
    for px, py in points:
        drawing.add(Circle(px, py, 2, fillColor=UTILIZATION, strokeColor=UTILIZATION))
    return drawing


def distribution_chart(data, width=17.2 * cm, height=6.8 * cm):
    values = [row["utilization"] for row in data.get("dev_data", [])]
    bins = [(0, 20), (20, 40), (40, 60), (60, 80), (80, 100)]
    counts = [sum(1 for value in values if low <= value < high or (high == 100 and value == 100)) for low, high in bins]
    drawing = Drawing(width, height)
    drawing.add(String(width / 2, height - 12, "Utilization Rate Distribution", textAnchor="middle",
                       fontName="Helvetica-Bold", fontSize=11, fillColor=BLACK))
    x, y = 40, 25
    chart_w, chart_h = width - 80, height - 52
    max_count = max(counts + [1])
    _chart_axes(drawing, x, y, chart_w, chart_h, max_count)
    group_w = chart_w / len(bins)
    for index, count in enumerate(counts):
        bx = x + group_w * index + group_w * 0.18
        bh = chart_h * count / max_count
        drawing.add(Rect(bx, y, group_w * 0.64, bh, fillColor=ASSIGNED, strokeColor=ASSIGNED))
        drawing.add(String(bx + group_w * 0.32, y + bh + 4, str(count), textAnchor="middle", fontSize=7, fillColor=TEXT))
        drawing.add(String(bx + group_w * 0.32, 9, "{}-{}%".format(*bins[index]), textAnchor="middle", fontSize=7, fillColor=MUTED))
    threshold = float(data.get("threshold", 80))
    tx = x + chart_w * threshold / 100
    drawing.add(Line(tx, y, tx, y + chart_h, strokeColor=THRESHOLD, strokeWidth=1, strokeDashArray=[4, 3]))
    return drawing


def _append_employee_block(story, employee, threshold, styles):
    best = employee["best_performance"]
    status_color = "#2E7D32" if employee["status"] == "Above Threshold" else "#C62828"
    status = Paragraph('<font color="{}"><b>{}</b></font>'.format(status_color, safe_text(employee["status"])), styles["small"])
    summary = _summary_card([
        ["Average Utilization", _pct(employee["average_utilization"]), "Avg Tasks Completed / Sprint", _num(employee["avg_tasks_completed"])],
        ["Best Performance", "{} ({})".format(_pct(best["utilization"]), _plain_text(best["sprint"], max_len=80)), "Total Sprints", employee["total_sprints"]],
        ["Status", status, "", ""],
    ], [4.0 * cm, 4.0 * cm, 5.4 * cm, 3.6 * cm])
    story.append(Paragraph(safe_text(_plain_text(employee.get("developer"), 120).upper()), styles["employee"]))
    story.append(summary)
    story.append(Spacer(1, 0.12 * cm))
    try:
        story.append(employee_chart(employee, threshold))
    except Exception as exc:
        story.append(Paragraph("Chart unavailable for this employee: {}".format(safe_text(exc, max_len=160)), styles["small"]))
    story.append(Spacer(1, 0.45 * cm))


def _append_chart(story, chart_func, styles, *args):
    try:
        story.append(chart_func(*args))
    except Exception as exc:
        story.append(Paragraph("Chart unavailable: {}".format(safe_text(exc, max_len=160)), styles["small"]))


def _styles():
    base = getSampleStyleSheet()
    return {
        "title": ParagraphStyle("ReportTitle", parent=base["Title"], textColor=BLACK, fontName="Helvetica-Bold",
                                fontSize=22, leading=28, alignment=1),
        "meta": ParagraphStyle("Meta", parent=base["BodyText"], textColor=MUTED, fontSize=9, leading=13, alignment=1),
        "section": ParagraphStyle("Section", parent=base["Heading2"], textColor=BLACK, fontName="Helvetica-Bold",
                                  fontSize=12, leading=15, spaceBefore=12, spaceAfter=7),
        "body": ParagraphStyle("Body", parent=base["BodyText"], textColor=TEXT, fontSize=9, leading=13),
        "small": ParagraphStyle("Small", parent=base["BodyText"], textColor=TEXT, fontSize=8, leading=11),
        "employee": ParagraphStyle("Employee", parent=base["Heading3"], textColor=BLACK, fontName="Helvetica-Bold",
                                   fontSize=10, leading=12, spaceBefore=5, spaceAfter=4),
    }


def generate_pdf_report(data, output_path):
    document = SimpleDocTemplate(
        output_path,
        pagesize=A4,
        leftMargin=1.4 * cm,
        rightMargin=1.4 * cm,
        topMargin=1.4 * cm,
        bottomMargin=1.3 * cm,
        title="Sprint Performance Report",
    )
    styles = _styles()
    threshold = data.get("threshold", 80)
    generated = datetime.now().strftime("%Y-%m-%d %H:%M")
    employees = data.get("employee_performance", [])
    below = data.get("needs_attention", [])

    story = [
        Paragraph(safe_text("Sprint Performance Report"), styles["title"]),
        Paragraph(safe_text("Analysis Period: {} to {}".format(data.get("analysis_start", "Overall"), data.get("analysis_end", "Overall"))), styles["meta"]),
        Paragraph(safe_text("Generated: {}".format(generated)), styles["meta"]),
        Spacer(1, 0.5 * cm),
        _section("Executive Summary", styles),
        _summary_card([
            ["Team Composition", "{} employees | {} sprint periods".format(data.get("employee_count", 0), data.get("sprint_period_count", 0))],
            ["Overall Performance", "{} average team utilization".format(_pct(data.get("team_avg_utilization", 0)))],
            ["Threshold Compliance", "{} of team meeting target threshold".format(_pct(data.get("threshold_compliance", 0)))],
        ], [5.2 * cm, 11.8 * cm]),
        _section("Key Performance Indicators", styles),
        _table([
            ["Productivity Metrics", "Value", "Utilization Analysis", "Value"],
            ["Total Tasks Assigned", data.get("total", 0), "Team Average Utilization", _pct(data.get("team_avg_utilization", 0))],
            ["Total Tasks Completed", data.get("completed", 0), "Performance Threshold", _pct(threshold)],
            ["Task Completion Rate", _pct(data.get("completion_rate", 0)), "Employees Above Threshold", len(data.get("top_performers", []))],
            ["", "", "Employees Below Threshold", len(below)],
        ], [4.5 * cm, 3.2 * cm, 5.0 * cm, 4.3 * cm]),
        _section("Performance Analysis", styles),
        _table([
            ["Metric", "Value"],
            ["Threshold Compliance Status", "On Track" if not below else "Attention Required"],
            ["Employees Requiring Performance Attention", len(below)],
            ["Target Achievement Rate", _pct(data.get("target_achievement_rate", 0))],
        ], [8.5 * cm, 8.5 * cm]),
        Spacer(1, 0.25 * cm),
        Paragraph(safe_text("Employees Below 80% Threshold"), styles["employee"]),
        _table(
            [["Employee", "Utilization %"]] + [[row["developer"], _pct(row["utilization"])] for row in below] if below else [["Employee", "Utilization %"], ["None", "All employees meet or exceed target"]],
            [10.5 * cm, 6.5 * cm],
        ),
        Spacer(1, 0.35 * cm),
        Paragraph(
            safe_text("This report provides comprehensive analysis of sprint performance data including individual employee metrics, team comparisons, and trend analysis."),
            styles["body"],
        ),
        PageBreak(),
    ]

    if employees:
        story.append(_section("Individual Performance Analysis", styles))
    for index, employee in enumerate(employees, 1):
        _append_employee_block(story, employee, threshold, styles)
        if index % 2 == 0 and index < len(employees):
            story.append(PageBreak())
            story.append(_section("Individual Performance Analysis", styles))
    if employees:
        story.append(PageBreak())

    story.append(_section("Team Overview Analysis", styles))
    _append_chart(story, team_comparison_chart, styles, data)
    story.append(Spacer(1, 0.35 * cm))
    _append_chart(story, sprint_team_chart, styles, data)
    story.append(PageBreak())
    story.append(_section("Comparative Performance Metrics", styles))
    _append_chart(story, distribution_chart, styles, data)
    story.append(Spacer(1, 0.4 * cm))
    story.append(_table(
        [["Employee", "Average Utilization", "Assigned", "Completed", "Status"]] +
        [[row["developer"], _pct(row["utilization"]), row["total"], row["completed"],
          "Above Threshold" if row["utilization"] >= float(threshold) else "Below Threshold"]
         for row in sorted(data.get("dev_data", []), key=lambda item: item["utilization"])],
        [5.8 * cm, 3.2 * cm, 2.5 * cm, 2.5 * cm, 3.0 * cm],
        font_size=7.5,
    ))

    document.build(story, onFirstPage=_footer, onLaterPages=_footer)
