
import os
import json
import uuid
from datetime import datetime
from typing import List, Dict, Any
from user_base import UserBase

ISO = "%Y-%m-%dT%H:%M:%S"

def _now_iso() -> str:
    return datetime.now().strftime(ISO)

class User(UserBase):
    def __init__(self, db_root: str = "db"):
        self.db_root = db_root
        os.makedirs(self.db_root, exist_ok=True)
        self.users_path = os.path.join(self.db_root, "users.json")
        # bootstrap file
        if not os.path.exists(self.users_path):
            with open(self.users_path, "w", encoding="utf-8") as f:
                json.dump([], f)

    # internal helpers
    def _load_users(self) -> List[Dict[str, Any]]:
        with open(self.users_path, "r", encoding="utf-8") as f:
            return json.load(f)

    def _save_users(self, users: List[Dict[str, Any]]):
        with open(self.users_path, "w", encoding="utf-8") as f:
            json.dump(users, f, ensure_ascii=False, indent=2)

    def create_user(self, request: str) -> str:
        data = json.loads(request)
        name = data.get("name")
        display_name = data.get("display_name")
        if not name or not isinstance(name, str):
            raise ValueError("Missing or invalid 'name'")
        if not display_name or not isinstance(display_name, str):
            raise ValueError("Missing or invalid 'display_name'")
        if len(name) > 64:
            raise ValueError("Constraint violation: name can be max 64 characters")
        if len(display_name) > 64:
            raise ValueError("Constraint violation: display name can be max 64 characters")
        users = self._load_users()
        if any(u["name"].lower() == name.lower() for u in users):
            raise ValueError("Constraint violation: user name must be unique")
        new_user = {
            "id": str(uuid.uuid4()),
            "name": name,
            "display_name": display_name,
            "creation_time": _now_iso()
        }
        users.append(new_user)
        self._save_users(users)
        return json.dumps({"id": new_user["id"]})

    def list_users(self) -> str:
        users = self._load_users()
        out = [
            {
                "name": u["name"],
                "display_name": u["display_name"],
                "creation_time": u["creation_time"]
            }
            for u in users
        ]
        return json.dumps(out)

    def describe_user(self, request: str) -> str:
        rid = json.loads(request).get("id")
        if not rid:
            raise ValueError("Missing 'id'")
        users = self._load_users()
        user = next((u for u in users if u["id"] == rid), None)
        if not user:
            raise ValueError("User not found")
        out = {
            "name": user["name"],
            "description": user.get("description", ""),
            "creation_time": user["creation_time"]
        }
        return json.dumps(out)

    def update_user(self, request: str) -> str:
        data = json.loads(request)
        rid = data.get("id")
        upd = data.get("user") or {}
        if not rid:
            raise ValueError("Missing 'id'")
        if "name" in upd and upd["name"] is not None:
            # per constraint: user name cannot be updated
            raise ValueError("Constraint violation: user name cannot be updated")
        display_name = upd.get("display_name")
        if display_name is None:
            raise ValueError("Missing 'display_name' to update")
        if not isinstance(display_name, str):
            raise ValueError("Invalid 'display_name'")
        if len(display_name) > 128:
            raise ValueError("Constraint violation: display name can be max 128 characters")
        users = self._load_users()
        hit = next((u for u in users if u["id"] == rid), None)
        if not hit:
            raise ValueError("User not found")
        hit["display_name"] = display_name
        self._save_users(users)
        return json.dumps({"id": rid, "updated": True})

    def get_user_teams(self, request: str) -> str:
        rid = json.loads(request).get("id")
        if not rid:
            raise ValueError("Missing 'id'")
        # Load teams
        teams_path = os.path.join(self.db_root, "teams.json")
        if not os.path.exists(teams_path):
            return json.dumps([])
        with open(teams_path, "r", encoding="utf-8") as f:
            teams = json.load(f)
        result = []
        for t in teams:
            users = set(t.get("users", []))
            if rid == t.get("admin") or rid in users:
                result.append({
                    "name": t["name"],
                    "description": t["description"],
                    "creation_time": t["creation_time"]
                })
        return json.dumps(result)
