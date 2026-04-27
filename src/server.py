from mcp.server.fastmcp import FastMCP
from src.kantata_client import KantataClient
from typing import Optional

mcp = FastMCP("kantata-mcp")
client = KantataClient()


# ── Projects ───────────────────────────────────────────────────────────────────

@mcp.tool()
def list_projects(page: int = 1, per_page: int = 20) -> dict:
    """List all Kantata projects (workspaces)."""
    data = client.list_projects(page=page, per_page=per_page)
    workspaces = data.get("workspaces", {})
    return {
        "projects": [
            {
                "id": pid,
                "title": ws.get("title"),
                "status": ws.get("status"),
                "created_at": ws.get("created_at"),
            }
            for pid, ws in workspaces.items()
        ]
    }


@mcp.tool()
def get_project(project_id: str) -> dict:
    """Get details for a specific Kantata project by ID."""
    data = client.get_project(project_id)
    workspaces = data.get("workspaces", {})
    ws = workspaces.get(project_id, {})
    return {"id": project_id, **ws}


# ── Tasks ──────────────────────────────────────────────────────────────────────

@mcp.tool()
def list_tasks(project_id: str) -> dict:
    """List all tasks in a Kantata project."""
    data = client.list_tasks(project_id)
    stories = data.get("stories", {})
    return {
        "tasks": [
            {
                "id": sid,
                "title": s.get("title"),
                "description": s.get("description"),
                "status": s.get("status"),
                "due_date": s.get("due_date"),
                "assignee_id": s.get("assignee_id"),
            }
            for sid, s in stories.items()
        ]
    }


@mcp.tool()
def create_task(
    project_id: str,
    title: str,
    description: Optional[str] = None,
    due_date: Optional[str] = None,
    assignee_name: Optional[str] = None,
) -> dict:
    """
    Create a task in a Kantata project.

    Args:
        project_id:     Kantata workspace/project ID.
        title:          Task title.
        description:    Optional task description or body text.
        due_date:       Optional due date in YYYY-MM-DD format.
        assignee_name:  Optional name of the person to assign (e.g. "David").
                        The tool will fuzzy-match against project members.
    """
    assignee_id = None
    if assignee_name:
        user = client.find_user_by_name(assignee_name, project_id)
        if not user:
            return {"error": f"No user found matching '{assignee_name}' in project {project_id}"}
        assignee_id = user["id"]

    result = client.create_task(
        project_id=project_id,
        title=title,
        description=description,
        due_date=due_date,
        assignee_id=assignee_id,
    )

    stories = result.get("stories", {})
    if stories:
        task_id = list(stories.keys())[0]
        task = stories[task_id]
        return {
            "success": True,
            "task_id": task_id,
            "title": task.get("title"),
            "assignee_id": assignee_id,
            "due_date": task.get("due_date"),
        }
    return {"success": False, "raw": result}


@mcp.tool()
def update_task(
    task_id: str,
    title: Optional[str] = None,
    description: Optional[str] = None,
    due_date: Optional[str] = None,
    status: Optional[str] = None,
    budgeted_hours: Optional[float] = None,
    story_points: Optional[int] = None,
    priority: Optional[str] = None,
) -> dict:
    """
    Update an existing Kantata task.

    Args:
        task_id:         ID of the task to update.
        title:           New title (optional).
        description:     New description (optional).
        due_date:        New due date in YYYY-MM-DD format (optional).
        status:          New status: 'not_started', 'in_progress', 'complete' (optional).
        budgeted_hours:  Budgeted hours for the task (optional).
        story_points:    Story point estimate (optional).
        priority:        Priority level: 'low', 'medium', 'high', 'critical' (optional).
    """
    updates = {}
    if title:
        updates["title"] = title
    if description:
        updates["description"] = description
    if due_date:
        updates["due_date"] = due_date
    if status:
        updates["status"] = status
    if budgeted_hours is not None:
        updates["budgeted_minutes"] = int(budgeted_hours * 60)
    if story_points is not None:
        updates["story_points"] = story_points
    if priority:
        updates["priority"] = priority

    if not updates:
        return {"error": "No updates provided."}

    result = client.update_task(task_id, updates)
    return {"success": True, "task_id": task_id, "updated_fields": list(updates.keys())}


@mcp.tool()
def update_task_custom_fields(task_id: str, custom_fields: dict) -> dict:
    """
    Update custom field values on a Kantata task.

    Args:
        task_id:        ID of the task.
        custom_fields:  Dict of custom field name → value pairs,
                        e.g. {"Phase": "Design", "Region": "Northeast"}.
    """
    result = client.update_task_custom_fields(task_id, custom_fields)
    return {"success": True, "task_id": task_id, "updated_fields": custom_fields}


# ── Time Entries ───────────────────────────────────────────────────────────────

@mcp.tool()
def log_time(
    project_id: str,
    hours: float,
    date: str,
    task_id: Optional[str] = None,
    user_name: Optional[str] = None,
    note: Optional[str] = None,
) -> dict:
    """
    Log time against a Kantata project or task.

    Args:
        project_id:  Kantata project (workspace) ID.
        hours:       Hours to log (e.g. 1.5 for 90 minutes).
        date:        Date of work in YYYY-MM-DD format.
        task_id:     Optional task (story) ID to log against.
        user_name:   Optional name of the user logging time. Defaults to the API token owner.
        note:        Optional note describing the work done.
    """
    user_id = None
    if user_name:
        user = client.find_user_by_name(user_name, project_id)
        if not user:
            return {"error": f"No user found matching '{user_name}'"}
        user_id = user["id"]

    result = client.log_time(
        project_id=project_id,
        hours=hours,
        date=date,
        task_id=task_id,
        user_id=user_id,
        note=note,
    )

    entries = result.get("time_entries", {})
    if entries:
        entry_id = list(entries.keys())[0]
        entry = entries[entry_id]
        return {
            "success": True,
            "entry_id": entry_id,
            "hours": hours,
            "date": date,
            "note": note,
        }
    return {"success": False, "raw": result}


@mcp.tool()
def list_time_entries(
    project_id: Optional[str] = None,
    user_name: Optional[str] = None,
    date_from: Optional[str] = None,
    date_to: Optional[str] = None,
    task_id: Optional[str] = None,
) -> dict:
    """
    Query time entries with optional filters.

    Args:
        project_id:  Filter by project.
        user_name:   Filter by team member name.
        date_from:   Start date in YYYY-MM-DD format.
        date_to:     End date in YYYY-MM-DD format.
        task_id:     Filter by specific task.
    """
    user_id = None
    if user_name:
        user = client.find_user_by_name(user_name, project_id)
        if not user:
            return {"error": f"No user found matching '{user_name}'"}
        user_id = user["id"]

    data = client.list_time_entries(
        project_id=project_id,
        user_id=user_id,
        date_from=date_from,
        date_to=date_to,
        task_id=task_id,
    )

    entries = data.get("time_entries", {})
    total_minutes = sum(e.get("time_in_minutes", 0) for e in entries.values())

    return {
        "total_hours": round(total_minutes / 60, 2),
        "entry_count": len(entries),
        "entries": [
            {
                "id": eid,
                "date": e.get("date_performed"),
                "hours": round(e.get("time_in_minutes", 0) / 60, 2),
                "note": e.get("notes"),
                "user_id": e.get("user_id"),
                "task_id": e.get("story_id"),
            }
            for eid, e in entries.items()
        ],
    }


@mcp.tool()
def update_time_entry(
    entry_id: str,
    hours: Optional[float] = None,
    date: Optional[str] = None,
    note: Optional[str] = None,
) -> dict:
    """
    Edit an existing time entry.

    Args:
        entry_id:  ID of the time entry to update.
        hours:     New hours value (optional).
        date:      New date in YYYY-MM-DD format (optional).
        note:      New note text (optional).
    """
    updates = {}
    if hours is not None:
        updates["hours"] = hours
    if date:
        updates["date_performed"] = date
    if note:
        updates["notes"] = note

    if not updates:
        return {"error": "No updates provided."}

    result = client.update_time_entry(entry_id, updates)
    return {"success": True, "entry_id": entry_id, "updated_fields": list(updates.keys())}


@mcp.tool()
def delete_time_entry(entry_id: str) -> dict:
    """
    Delete a time entry by ID.

    Args:
        entry_id: ID of the time entry to delete.
    """
    return client.delete_time_entry(entry_id)


@mcp.tool()
def assign_task(task_id: str, assignee_name: str, project_id: Optional[str] = None) -> dict:
    """
    Assign a Kantata task to a team member by name.

    Args:
        task_id:       ID of the task.
        assignee_name: Name of the person to assign (fuzzy matched).
        project_id:    Optional project ID to narrow user search.
    """
    user = client.find_user_by_name(assignee_name, project_id)
    if not user:
        return {"error": f"No user found matching '{assignee_name}'"}

    result = client.assign_task(task_id, user["id"])
    return {"success": True, "assignee_id": user["id"], "assignee_name": user.get("full_name")}


# ── Users ──────────────────────────────────────────────────────────────────────

@mcp.tool()
def list_users(project_id: Optional[str] = None) -> dict:
    """
    List users, optionally filtered to a specific project.

    Args:
        project_id: Optional project ID to list only members of that project.
    """
    data = client.list_users(project_id)
    users = data.get("users", {})
    return {
        "users": [
            {
                "id": uid,
                "full_name": u.get("full_name"),
                "email": u.get("email_address"),
            }
            for uid, u in users.items()
        ]
    }
