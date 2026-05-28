"""Jira export column normalization and upload diagnostics."""

import re

import pandas as pd


COLUMN_ALIASES = {
    "Ticket ID": ["Issue Key", "Issue ID", "Key", "Ticket ID", "Ticket Key"],
    "Ticket Title": ["Summary", "Issue Summary", "Title", "Subject", "Ticket Title"],
    "Developer Name": [
        "Developer", "Assignee", "Assigned To", "Owner", "Engineer", "Resource",
        "Name", "Employee", "Employee Name",
    ],
    "Manager Name": ["Manager", "Manager Name", "Team Lead", "Lead", "Reporter"],
    "Team": ["Team", "Squad", "Department", "Group", "Team Name"],
    "Project Name": ["Project", "Project Name", "Jira Project", "Application", "Module", "Project Key", "ProjectName"],
    "Epic": ["Epic", "Epic Name", "Parent Epic", "Feature", "Epic Link", "Parent", "Parent Summary"],
    "Story Points": ["Story Points", "Story Point", "SP", "Points", "Estimate", "Effort", "Story Point Estimate"],
    "Status": ["Status", "Ticket Status", "Issue Status", "Current Status", "State"],
    "Priority": ["Priority", "Issue Priority", "Severity", "Importance"],
    "Sprint": ["Sprint", "Sprint Name", "Sprint Period", "Iteration", "Sprint/Iteration", "Sprint Date"],
    "Assigned Tasks": ["Assigned", "Assigned Tasks", "Total Tasks", "Task Count", "Total Tickets", "Issues", "Tasks Assigned"],
    "Completed Tasks": ["Completed", "Done", "Closed", "Resolved", "Completed Tasks", "Done Tasks", "Tasks Completed"],
    "Utilization %": ["Utilization", "Utilization %", "Util %", "Performance %", "Completion %", "Utilization Rate", "Performance"],
    "Created Date": ["Created", "Created Date", "Creation Date", "Date Created"],
    "Due Date": ["Due Date", "Due", "Target Date", "Deadline"],
    "Resolved Date": ["Resolved", "Resolution Date", "Completed Date", "Resolved Date"],
}


def normalize_column_name(value):
    """Normalize headers and aliases by removing spaces, underscores, and punctuation."""
    return re.sub(r"[^a-z0-9]+", "", str(value).strip().lower())


def map_columns(df: pd.DataFrame):
    """Return a standardized DataFrame and standard-to-input column mapping."""
    originals = {}
    for column in df.columns:
        normalized = normalize_column_name(column)
        if normalized and normalized not in originals:
            originals[normalized] = column
    rename_map = {}
    mapped_fields = {}

    for field, aliases in COLUMN_ALIASES.items():
        for alias in [field] + aliases:
            original = originals.get(normalize_column_name(alias))
            if original is not None and original not in rename_map:
                rename_map[original] = field
                mapped_fields[field] = str(original)
                break

    mapped = df.rename(columns=rename_map).copy()
    for field in COLUMN_ALIASES:
        if field not in mapped.columns:
            mapped[field] = None
    return mapped, mapped_fields


def missing_column_warnings(mapped_fields):
    """Return readable non-blocking warnings for absent report dimensions."""
    warnings = []
    if "Status" not in mapped_fields:
        warnings.append("Status column not found. All tickets will be categorized as Pending.")
    if "Team" not in mapped_fields:
        if "Manager Name" in mapped_fields:
            warnings.append("Team column not found. Team-wise Summary is using Manager Name as the fallback team.")
        else:
            warnings.append("Team column not found. Team-wise Summary will show Unassigned Team.")
    return warnings


def column_mapping_summary(mapped_fields):
    """Return concise detected-column lines for the upload panel."""
    fields = [
        ("Developer", "Developer Name", "Unassigned"),
        ("Status", "Status", "Pending fallback"),
        ("Project", "Project Name", "No Project"),
        ("Epic", "Epic", "No Epic"),
        ("Story Points", "Story Points", "0"),
        ("Assigned Count", "Assigned Tasks", "row count fallback"),
        ("Completed Count", "Completed Tasks", "status fallback"),
        ("Sprint", "Sprint", "Overall"),
        ("Utilization", "Utilization %", "calculated"),
    ]
    summary = []
    for label, key, fallback in fields:
        detected = mapped_fields.get(key)
        summary.append({
            "label": label,
            "field": key,
            "detected": detected or fallback,
            "mapped": bool(detected),
        })
    return summary
