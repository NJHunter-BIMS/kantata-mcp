import os
import requests
from typing import Optional

KANTATA_BASE_URL = "https://api.mavenlink.com/api/v1"


class KantataClient:
    def __init__(self):
        self.api_key = os.environ["KANTATA_API_KEY"]
        self.session = requests.Session()
        self.session.headers.update(
            {
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
                "Accept": "application/json",
            }
        )

    def _get(self, endpoint: str, params: dict = None) -> dict:
        response = self.session.get(f"{KANTATA_BASE_URL}/{endpoint}", params=params)
        response.raise_for_status()
        return response.json()

    def _post(self, endpoint: str, payload: dict) -> dict:
        response = self.session.post(f"{KANTATA_BASE_URL}/{endpoint}", json=payload)
        response.raise_for_status()
        return response.json()

    def _put(self, endpoint: str, payload: dict) -> dict:
        response = self.session.put(f"{KANTATA_BASE_URL}/{endpoint}", json=payload)
        response.raise_for_status()
        return response.json()

    # ── Projects (Workspaces) ──────────────────────────────────────────────────

    def list_projects(self, page: int = 1, per_page: int = 20) -> dict:
        return self._get("workspaces", {"page": page, "per_page": per_page, "order": "created_at:desc"})

    def get_project(self, project_id: str) -> dict:
        return self._get(f"workspaces/{project_id}")

    # ── Tasks (Stories) ────────────────────────────────────────────────────────

    def list_tasks(self, project_id: str) -> dict:
        return self._get("stories", {"workspace_id": project_id, "story_type": "task"})

    def get_task(self, task_id: str) -> dict:
        return self._get(f"stories/{task_id}")

    def create_task(
        self,
        project_id: str,
        title: str,
        description: Optional[str] = None,
        due_date: Optional[str] = None,   # "YYYY-MM-DD"
        assignee_id: Optional[str] = None,
    ) -> dict:
        story = {
            "title": title,
            "story_type": "task",
            "workspace_id": project_id,
        }
        if description:
            story["description"] = description
        if due_date:
            story["due_date"] = due_date

        result = self._post("stories", {"story": story})

        # Assign immediately if assignee provided
        if assignee_id and result.get("stories"):
            task_id = list(result["stories"].keys())[0]
            self.assign_task(task_id, assignee_id)

        return result

    def update_task(self, task_id: str, updates: dict) -> dict:
        return self._put(f"stories/{task_id}", {"story": updates})

    def assign_task(self, task_id: str, user_id: str) -> dict:
        return self._post(
            "assignments",
            {"assignment": {"story_id": task_id, "assignee_id": user_id}},
        )

    def update_task_custom_fields(self, task_id: str, custom_fields: dict) -> dict:
        """Update custom field values on a task. custom_fields = {field_name: value}"""
        return self._put(f"stories/{task_id}", {"story": {"custom_field_values": custom_fields}})

    # ── Time Entries ───────────────────────────────────────────────────────────

    def list_time_entries(
        self,
        project_id: Optional[str] = None,
        user_id: Optional[str] = None,
        date_from: Optional[str] = None,   # "YYYY-MM-DD"
        date_to: Optional[str] = None,     # "YYYY-MM-DD"
        task_id: Optional[str] = None,
    ) -> dict:
        params = {}
        if project_id:
            params["workspace_id"] = project_id
        if user_id:
            params["user_id"] = user_id
        if date_from:
            params["date_performed_gte"] = date_from
        if date_to:
            params["date_performed_lte"] = date_to
        if task_id:
            params["story_id"] = task_id
        return self._get("time_entries", params)

    def log_time(
        self,
        project_id: str,
        hours: float,
        date: str,                          # "YYYY-MM-DD"
        task_id: Optional[str] = None,
        user_id: Optional[str] = None,
        note: Optional[str] = None,
    ) -> dict:
        entry = {
            "workspace_id": project_id,
            "time_in_minutes": int(hours * 60),
            "date_performed": date,
        }
        if task_id:
            entry["story_id"] = task_id
        if user_id:
            entry["user_id"] = user_id
        if note:
            entry["notes"] = note
        return self._post("time_entries", {"time_entry": entry})

    def update_time_entry(self, entry_id: str, updates: dict) -> dict:
        if "hours" in updates:
            updates["time_in_minutes"] = int(updates.pop("hours") * 60)
        return self._put(f"time_entries/{entry_id}", {"time_entry": updates})

    def delete_time_entry(self, entry_id: str) -> dict:
        response = self.session.delete(f"{KANTATA_BASE_URL}/time_entries/{entry_id}")
        response.raise_for_status()
        return {"deleted": True, "entry_id": entry_id}

    # ── Users ──────────────────────────────────────────────────────────────────

    def list_users(self, project_id: Optional[str] = None) -> dict:
        params = {}
        if project_id:
            params["workspace_id"] = project_id
        return self._get("users", params)

    def find_user_by_name(self, name: str, project_id: Optional[str] = None) -> Optional[dict]:
        users = self.list_users(project_id)
        name_lower = name.lower()
        for uid, user in users.get("users", {}).items():
            full_name = user.get("full_name", "").lower()
            if name_lower in full_name:
                return {"id": uid, **user}
        return None
