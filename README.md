# AI-Powered Jira Sprint Performance Automation

A Flask-based web application for automated Jira sprint reporting.

## Quick Start

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Start the app
python run.py

# 3. Open browser
http://127.0.0.1:5000
```

## How to Use

1. **Upload File** — Upload any Jira Excel/CSV export
2. **Generate Dashboard** — Instantly see KPI cards, charts, and tables
3. **Download PDF** — Get a professional multi-page PDF report
4. **Download Excel** — Get a colour-coded multi-sheet Excel workbook

## Supported Column Names

The app auto-maps these Jira column formats:

| Standard Field    | Accepted Column Names                                      |
|-------------------|------------------------------------------------------------|
| Ticket ID         | Issue Key, Issue ID, Key                                   |
| Ticket Title      | Summary, Issue Summary, Title                              |
| Developer Name    | Assignee, Assigned To, Owner                               |
| Team              | Team, Squad, Department, Group, Team Name                  |
| Epic              | Epic, Epic Link, Parent, Parent Summary                    |
| Story Points      | Story Points, Story Point Estimate, Estimate, Points       |
| Status            | Status, Issue Status, State                                |
| Sprint            | Sprint, Sprint Name, Iteration                             |
| Project Name      | Project, Project Name, Project Key                         |
| Created Date      | Created, Created Date                                      |
| Due Date          | Due Date, Due                                              |
| Resolved Date     | Resolved, Resolution Date, Completed Date                  |

## Output Files

Files are saved to the project folder: `outputs\`

- `sprint_performance_report.xlsx` — Multi-sheet Excel with charts
- `sprint_performance_report.pdf` — Professional PDF report

## Dashboard Features

- KPI cards (total, completed, in-progress, pending, story points, utilization)
- Ticket status distribution (doughnut chart)
- Priority breakdown (bar chart)
- Developer utilization bar chart with 60% threshold line
- Epic completion stacked bar chart
- Sprint velocity trend (line chart)
- Epic-wise summary table
- Team-wise summary table with completion percentages
- Project-wise summary table with completion percentages
- Developer performance table with utilization scores
- Employees needing attention grid
- Team, employee, project, epic, and status filters

## Jira API Future Setup

The current dashboard remains export-driven and read-only. A future Jira API
service boundary is available in `jira_service.py`.

1. Copy `.env.example` to `.env`.
2. Replace the placeholder Jira URL, email, API token, project key, and application secret.
3. Keep `.env` local; it is excluded through `.gitignore`.

`jira_service.py` exposes `fetch_jira_issues()` and
`convert_jira_to_dataframe()` for later read-only Jira Cloud integration.

## PDF Report Sections

1. Executive Summary
2. Key Performance Indicators
3. Epic-Wise Analysis (with bar chart)
4. Developer Performance Analysis (with utilization chart)
5. Sprint Performance Trend
6. Top Performers
7. Employees Needing Attention
8. Final Summary

## Notes

- Read-only: never modifies Jira data
- Jira API integration planned for future release
- Works with Jira Cloud and Jira Server CSV/Excel exports
