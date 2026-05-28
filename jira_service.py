"""Read-only Jira Cloud service functions for a future live-data workflow."""

import os

import pandas as pd
import requests
from dotenv import load_dotenv


load_dotenv()


def _jira_config():
    config = {
        "base_url": os.getenv("JIRA_BASE_URL", "").rstrip("/"),
        "email": os.getenv("JIRA_EMAIL", ""),
        "api_token": os.getenv("JIRA_API_TOKEN", ""),
        "project_key": os.getenv("JIRA_PROJECT_KEY", ""),
    }
    missing = [name for name, value in config.items() if not value]
    placeholders = ("dummy_", "replace_", "your-domain", "your-email")
    if missing or any(marker in str(value) for value in config.values() for marker in placeholders):
        raise ValueError("Jira API is not configured. Replace placeholder values in .env first.")
    return config


def fetch_jira_issues(jql=None, max_results=100):
    """Fetch Jira issues with basic authentication when live credentials exist."""
    config = _jira_config()
    query = jql or "project = {} ORDER BY updated DESC".format(config["project_key"])
    response = requests.get(
        config["base_url"] + "/rest/api/3/search/jql",
        params={
            "jql": query,
            "maxResults": max_results,
            "fields": "key,summary,assignee,status,priority,customfield_10016,parent,project",
        },
        auth=(config["email"], config["api_token"]),
        headers={"Accept": "application/json"},
        timeout=30,
    )
    response.raise_for_status()
    return response.json().get("issues", [])


def convert_jira_to_dataframe(issues):
    """Convert Jira REST issue objects into export-compatible dashboard columns."""
    rows = []
    for issue in issues:
        fields = issue.get("fields") or {}
        assignee = fields.get("assignee") or {}
        priority = fields.get("priority") or {}
        status = fields.get("status") or {}
        project = fields.get("project") or {}
        parent = fields.get("parent") or {}
        rows.append({
            "Issue Key": issue.get("key", ""),
            "Summary": fields.get("summary", ""),
            "Assignee": assignee.get("displayName", "Unassigned"),
            "Status": status.get("name", ""),
            "Priority": priority.get("name", ""),
            "Story Points": fields.get("customfield_10016", 0),
            "Epic Link": parent.get("key", "No Epic"),
            "Project": project.get("name") or project.get("key", ""),
        })
    return pd.DataFrame(rows)
