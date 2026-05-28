"""Analytics for dashboard, filters, and generated reports."""

import re

import pandas as pd


DONE_STATUSES = {
    "done", "completed", "complete", "closed", "resolved", "accepted", "finished",
    "fixed", "released", "deployed", "verified",
}
IN_PROGRESS_STATUSES = {
    "in progress", "progress", "development", "testing", "review", "in review",
    "qa", "under review", "in development", "code review", "implementing",
    "dev in progress", "in testing", "in qa", "uat", "staging",
}
PENDING_STATUSES = {
    "to do", "todo", "open", "pending", "backlog", "new", "not started",
}
UTILIZATION_THRESHOLD = 80


def classify_status(value):
    status = "" if pd.isna(value) else str(value).strip().lower()
    status = re.sub(r"[^a-z0-9]+", " ", status).strip()
    if status in DONE_STATUSES:
        return "Completed"
    if status in IN_PROGRESS_STATUSES:
        return "In Progress"
    if status in PENDING_STATUSES:
        return "Pending"
    return "Pending"


def prepare_dataframe(df):
    """Normalize values after columns have been mapped."""
    prepared = df.copy()
    has_assigned_input = (
        bool(prepared["_has_assigned_input"].iloc[0]) if "_has_assigned_input" in prepared.columns and len(prepared)
        else "Assigned Tasks" in prepared.columns and prepared["Assigned Tasks"].notna().any()
    )
    has_completed_input = (
        bool(prepared["_has_completed_input"].iloc[0]) if "_has_completed_input" in prepared.columns and len(prepared)
        else "Completed Tasks" in prepared.columns and prepared["Completed Tasks"].notna().any()
    )
    has_utilization_input = (
        bool(prepared["_has_utilization_input"].iloc[0]) if "_has_utilization_input" in prepared.columns and len(prepared)
        else "Utilization %" in prepared.columns and prepared["Utilization %"].notna().any()
    )
    text_defaults = {
        "Status": "Unknown",
        "Developer Name": "Unassigned",
        "Manager Name": "Unassigned Manager",
        "Team": "",
        "Project Name": "No Project",
        "Epic": "No Epic",
        "Sprint": "Overall",
        "Priority": "None",
    }
    for column, default in text_defaults.items():
        prepared[column] = prepared[column].fillna(default).astype(str).str.strip()
        prepared[column] = prepared[column].replace({"": default, "nan": default, "None": default})

    team_missing = prepared["Team"].eq("")
    manager_available = ~prepared["Manager Name"].isin(["", "Unassigned Manager"])
    prepared.loc[team_missing & manager_available, "Team"] = prepared.loc[
        team_missing & manager_available, "Manager Name"
    ]
    prepared.loc[prepared["Team"].eq(""), "Team"] = "Unassigned Team"
    prepared["Story Points"] = pd.to_numeric(prepared["Story Points"], errors="coerce").fillna(0.0)
    prepared["Assigned Tasks"] = pd.to_numeric(prepared["Assigned Tasks"], errors="coerce").fillna(0.0)
    prepared["Completed Tasks"] = pd.to_numeric(prepared["Completed Tasks"], errors="coerce").fillna(0.0)
    prepared["Utilization %"] = pd.to_numeric(
        prepared["Utilization %"].astype(str).str.replace("%", "", regex=False), errors="coerce"
    )
    prepared["_has_assigned_input"] = bool(has_assigned_input)
    prepared["_has_completed_input"] = bool(has_completed_input)
    prepared["_has_utilization_input"] = bool(has_utilization_input)
    prepared["_status_class"] = prepared["Status"].apply(classify_status)
    return prepared


def _group_summary(df, column, output_key, include_story_points=False):
    rows = []
    for name, group in df.groupby(column, dropna=False):
        total = len(group)
        completed = int((group["_status_class"] == "Completed").sum())
        in_progress = int((group["_status_class"] == "In Progress").sum())
        row = {
            output_key: str(name),
            "total": total,
            "completed": completed,
            "in_progress": in_progress,
            "pending": total - completed - in_progress,
            "completion_pct": round(completed / total * 100, 1) if total else 0.0,
        }
        if include_story_points:
            row["story_points"] = round(float(group["Story Points"].sum()), 1)
        rows.append(row)
    rows.sort(key=lambda item: (-item["total"], item[output_key]))
    return rows


def _safe_threshold(value):
    try:
        threshold = float(value)
    except (TypeError, ValueError):
        threshold = UTILIZATION_THRESHOLD
    return max(0.0, min(100.0, threshold))


def _display_threshold(value):
    threshold = _safe_threshold(value)
    return int(threshold) if threshold.is_integer() else round(threshold, 1)


def _task_counts(group):
    has_assigned = bool(group["_has_assigned_input"].iloc[0]) if "_has_assigned_input" in group and len(group) else False
    has_completed = bool(group["_has_completed_input"].iloc[0]) if "_has_completed_input" in group and len(group) else False
    assigned = float(group["Assigned Tasks"].sum()) if has_assigned else float(len(group))
    completed = float(group["Completed Tasks"].sum()) if has_completed else float((group["_status_class"] == "Completed").sum())
    return assigned, completed


def _utilization(group, assigned=None, completed=None):
    has_util = bool(group["_has_utilization_input"].iloc[0]) if "_has_utilization_input" in group and len(group) else False
    if has_util and group["Utilization %"].notna().any():
        return round(float(group["Utilization %"].dropna().mean()), 1)
    if assigned is None or completed is None:
        assigned, completed = _task_counts(group)
    return round(completed / assigned * 100, 1) if assigned else 0.0


def _period_bounds(data):
    sprint_values = [str(value).strip() for value in data["Sprint"].dropna().unique() if str(value).strip()]
    sprint_values = [value for value in sprint_values if value != "Overall"]
    parsed = pd.to_datetime(pd.Series(sprint_values), errors="coerce")
    parsed = parsed.dropna()
    if not parsed.empty:
        return parsed.min().strftime("%Y-%m-%d"), parsed.max().strftime("%Y-%m-%d")
    if sprint_values:
        ordered = sorted(sprint_values)
        return ordered[0], ordered[-1]
    today = pd.Timestamp.today().strftime("%Y-%m-%d")
    return today, today


def _employee_sprint_history(data, threshold):
    employees = []
    sprint_labels = sorted(str(value) for value in data["Sprint"].dropna().unique())
    for developer, group in data.groupby("Developer Name"):
        history = []
        for sprint, sprint_group in group.groupby("Sprint"):
            assigned, completed = _task_counts(sprint_group)
            utilization = _utilization(sprint_group, assigned, completed)
            history.append({
                "sprint": str(sprint),
                "assigned": round(assigned, 1),
                "completed": round(completed, 1),
                "utilization": utilization,
            })
        history.sort(key=lambda item: item["sprint"])
        assigned_total, completed_total = _task_counts(group)
        avg_utilization = _utilization(group, assigned_total, completed_total)
        best = max(history, key=lambda item: item["utilization"], default={
            "sprint": "Overall", "assigned": 0.0, "completed": 0.0, "utilization": 0.0
        })
        total_sprints = len(history) if history else 1
        employees.append({
            "developer": str(developer),
            "average_utilization": avg_utilization,
            "avg_tasks_completed": round(completed_total / total_sprints, 1) if total_sprints else 0.0,
            "best_performance": best,
            "total_sprints": total_sprints,
            "status": "Above Threshold" if avg_utilization >= threshold else "Below Threshold",
            "sprint_history": history,
        })
    employees.sort(key=lambda item: item["developer"].lower())
    return employees, sprint_labels


def calculate_metrics(df, threshold=UTILIZATION_THRESHOLD):
    """Return JSON-ready dashboard metrics for a standardized DataFrame."""
    data = prepare_dataframe(df)
    threshold = _safe_threshold(threshold)
    total = len(data)
    assigned_total, completed_total = _task_counts(data)
    completed = int(round(completed_total))
    in_progress = int((data["_status_class"] == "In Progress").sum())
    pending = max(0, int(round(assigned_total)) - completed - in_progress)

    dev_data = []
    for developer, group in data.groupby("Developer Name"):
        dev_assigned, dev_completed_count = _task_counts(group)
        dev_total = int(round(dev_assigned))
        dev_completed = int(round(dev_completed_count))
        dev_in_progress = int((group["_status_class"] == "In Progress").sum())
        total_sp = round(float(group["Story Points"].sum()), 1)
        completed_sp = round(float(group.loc[group["_status_class"] == "Completed", "Story Points"].sum()), 1)
        dev_data.append({
            "developer": str(developer),
            "manager": str(group["Manager Name"].mode().iloc[0]) if not group.empty else "N/A",
            "total": dev_total,
            "completed": dev_completed,
            "in_progress": dev_in_progress,
            "pending": max(0, dev_total - dev_completed - dev_in_progress),
            "story_points": total_sp,
            "sp_completed": completed_sp,
            "utilization": _utilization(group, dev_assigned, dev_completed_count),
            "sp_utilization": round(completed_sp / total_sp * 100, 1) if total_sp else 0.0,
        })
    dev_data.sort(key=lambda item: (-item["utilization"], -item["total"], item["developer"]))

    sprint_data = []
    for sprint, group in data.groupby("Sprint"):
        sprint_assigned, sprint_completed_count = _task_counts(group)
        sprint_total = int(round(sprint_assigned))
        sprint_completed = int(round(sprint_completed_count))
        sprint_data.append({
            "sprint": str(sprint),
            "total": sprint_total,
            "completed": sprint_completed,
            "velocity": round(float(group.loc[group["_status_class"] == "Completed", "Story Points"].sum()), 1),
            "completion_pct": _utilization(group, sprint_assigned, sprint_completed_count),
        })

    total_sp = round(float(data["Story Points"].sum()), 1)
    completed_sp = round(float(data.loc[data["_status_class"] == "Completed", "Story Points"].sum()), 1)
    team_avg = round(sum(row["utilization"] for row in dev_data) / len(dev_data), 1) if dev_data else 0.0
    employees, sprint_labels = _employee_sprint_history(data, threshold)
    above = [row for row in dev_data if row["utilization"] >= threshold]
    below = [row for row in dev_data if row["utilization"] < threshold]
    start_date, end_date = _period_bounds(data)
    return {
        "total": int(round(assigned_total)) if assigned_total else total,
        "completed": completed,
        "in_progress": in_progress,
        "pending": pending,
        "total_story_points": total_sp,
        "completed_story_points": completed_sp,
        "completion_rate": round(completed / assigned_total * 100, 1) if assigned_total else 0.0,
        "team_avg_utilization": team_avg,
        "threshold": _display_threshold(threshold),
        "threshold_compliance": round(len(above) / len(dev_data) * 100, 1) if dev_data else 0.0,
        "target_achievement_rate": round(len(above) / len(dev_data) * 100, 1) if dev_data else 0.0,
        "employee_count": len(dev_data),
        "sprint_period_count": len(sprint_labels) if sprint_labels else 1,
        "analysis_start": start_date,
        "analysis_end": end_date,
        "team_data": _group_summary(data, "Team", "team", include_story_points=True),
        "project_data": _group_summary(data, "Project Name", "project"),
        "epic_data": _group_summary(data, "Epic", "epic"),
        "dev_data": dev_data,
        "employee_performance": employees,
        "sprint_data": sprint_data,
        "top_performers": above,
        "needs_attention": below,
        "status_dist": {str(k): int(v) for k, v in data["Status"].value_counts().items()},
        "priority_dist": {str(k): int(v) for k, v in data["Priority"].value_counts().items()},
    }


def build_filter_options(df):
    data = prepare_dataframe(df)

    def options(column):
        return sorted(str(value) for value in data[column].dropna().unique())

    return {
        "teams": options("Team"),
        "employees": options("Developer Name"),
        "projects": options("Project Name"),
        "epics": options("Epic"),
        "statuses": ["Completed", "In Progress", "Pending"],
    }


def filter_dataframe(df, filters):
    filtered = prepare_dataframe(df)
    dimensions = {
        "team": "Team",
        "employee": "Developer Name",
        "project": "Project Name",
        "epic": "Epic",
        "status": "_status_class",
    }
    for name, column in dimensions.items():
        value = filters.get(name)
        if value:
            filtered = filtered[filtered[column] == str(value)]
    return filtered
