
import os
import json
import uuid
from datetime import datetime
from typing import List, Dict, Any
from team_base import TeamBase

ISO = "%Y-%m-%dT%H:%M:%S"

def _now_iso() -> str:
    return datetime.now().strftime(ISO)

class Team(TeamBase):
    def __init__(self, db_root: str = "db"):
        self.db_root = db_root
        os.makedirs(self.db_root, exist_ok=True)
        self.teams_path = os.path.join(self.db_root, "teams.json")
        self.users_path = os.path.join(self.db_root, "users.json")
        # bootstrap files
        if not os.path.exists(self.teams_path):
            with open(self.teams_path, "w", encoding="utf-8") as f:
                json.dump([], f)
        if not os.path.exists(self.users_path):
            with open(self.users_path, "w", encoding="utf-8") as f:
                json.dump([], f)

    def _load_teams(self) -> List[Dict[str, Any]]:
        with open(self.teams_path, "r", encoding="utf-8") as f:
            return json.load(f)

    def _save_teams(self, teams: List[Dict[str, Any]]):
        with open(self.teams_path, "w", encoding="utf-8") as f:
            json.dump(teams, f, ensure_ascii=False, indent=2)

    def _load_users(self) -> List[Dict[str, Any]]:
        with open(self.users_path, "r", encoding="utf-8") as f:
            return json.load(f)

    def _user_exists(self, user_id: str) -> bool:
        return any(u["id"] == user_id for u in self._load_users())

    def create_team(self, request: str) -> str:
        data = json.loads(request)
        name = data.get("name")
        desc = data.get("description", "")
        admin = data.get("admin")
        if not name or not isinstance(name, str):
            raise ValueError("Missing or invalid 'name'")
        if len(name) > 64:
            raise ValueError("Constraint violation: Name can be max 64 characters")
        if desc is None or not isinstance(desc, str):
            raise ValueError("Missing or invalid 'description'")
        if len(desc) > 128:
            raise ValueError("Constraint violation: Description can be max 128 characters")
        if not admin or not isinstance(admin, str):
            raise ValueError("Missing or invalid 'admin'")
        if not self._user_exists(admin):
            raise ValueError("Admin user does not exist")

        teams = self._load_teams()
        if any(t["name"].lower() == name.lower() for t in teams):
            raise ValueError("Constraint violation: Team name must be unique")

        team = {
            "id": str(uuid.uuid4()),
            "name": name,
            "description": desc,
            "creation_time": _now_iso(),
            "admin": admin,
            "users": []  # members (excluding admin)
        }
        teams.append(team)
        self._save_teams(teams)
        return json.dumps({"id": team["id"]})

    def list_teams(self) -> str:
        teams = self._load_teams()
        out = [
            {
                "name": t["name"],
                "description": t["description"],
                "creation_time": t["creation_time"],
                "admin": t["admin"]
            }
            for t in teams
        ]
        return json.dumps(out)

    def describe_team(self, request: str) -> str:
        rid = json.loads(request).get("id")
        if not rid:
            raise ValueError("Missing 'id'")
        teams = self._load_teams()
        t = next((x for x in teams if x["id"] == rid), None)
        if not t:
            raise ValueError("Team not found")
        out = {
            "name": t["name"],
            "description": t["description"],
            "creation_time": t["creation_time"],
            "admin": t["admin"]
        }
        return json.dumps(out)

    def update_team(self, request: str) -> str:
        data = json.loads(request)
        rid = data.get("id")
        team_updates = data.get("team") or {}
        if not rid:
            raise ValueError("Missing 'id'")
        teams = self._load_teams()
        t = next((x for x in teams if x["id"] == rid), None)
        if not t:
            raise ValueError("Team not found")

        # Validate updates
        name = team_updates.get("name", t["name"])
        desc = team_updates.get("description", t["description"])
        admin = team_updates.get("admin", t["admin"])
        if name is None or not isinstance(name, str):
            raise ValueError("Invalid 'name'")
        if len(name) > 64:
            raise ValueError("Constraint violation: Name can be max 64 characters")
        if desc is None or not isinstance(desc, str):
            raise ValueError("Invalid 'description'")
        if len(desc) > 128:
            raise ValueError("Constraint violation: Description can be max 128 characters")
        if admin is None or not isinstance(admin, str):
            raise ValueError("Invalid 'admin'")
        if not self._user_exists(admin):
            raise ValueError("Admin user does not exist")
        if any(x["name"].lower() == name.lower() and x["id"] != rid for x in teams):
            raise ValueError("Constraint violation: Team name must be unique")

        # Apply
        t["name"] = name
        t["description"] = desc
        t["admin"] = admin
        self._save_teams(teams)
        return json.dumps({"id": rid, "updated": True})

    def add_users_to_team(self, request: str):
        data = json.loads(request)
        rid = data.get("id")
        users_to_add = data.get("users") or []
        if not rid:
            raise ValueError("Missing 'id'")
        if not isinstance(users_to_add, list):
            raise ValueError("'users' must be a list")
        teams = self._load_teams()
        t = next((x for x in teams if x["id"] == rid), None)
        if not t:
            raise ValueError("Team not found")
        current = set(t.get("users", []))
        # validate users exist
        for uid in users_to_add:
            if not self._user_exists(uid):
                raise ValueError(f"User does not exist: {uid}")
        # apply additions
        current.update(users_to_add)
        # cap at 50
        if len(current) > 50:
            raise ValueError("Constraint violation: Max 50 users in a team")
        t["users"] = list(current)
        self._save_teams(teams)
        return json.dumps({"id": rid, "users_count": len(t["users"])})

    def remove_users_from_team(self, request: str):
        data = json.loads(request)
        rid = data.get("id")
        users_to_remove = data.get("users") or []
        if not rid:
            raise ValueError("Missing 'id'")
        if not isinstance(users_to_remove, list):
            raise ValueError("'users' must be a list")
        teams = self._load_teams()
        t = next((x for x in teams if x["id"] == rid), None)
        if not t:
            raise ValueError("Team not found")
        current = set(t.get("users", []))
        for uid in users_to_remove:
            current.discard(uid)
        if len(current) > 50:
            raise ValueError("Constraint violation: Max 50 users in a team")
        t["users"] = list(current)
        self._save_teams(teams)
        return json.dumps({"id": rid, "users_count": len(t["users"])})

    def list_team_users(self, request: str):
        rid = json.loads(request).get("id")
        if not rid:
            raise ValueError("Missing 'id'")
        teams = self._load_teams()
        t = next((x for x in teams if x["id"] == rid), None)
        if not t:
            raise ValueError("Team not found")
        # Load users to map details
        users_path = self.users_path
        with open(users_path, "r", encoding="utf-8") as f:
            users = json.load(f)
        user_map = {u["id"]: u for u in users}
        out = []
        for uid in t.get("users", []):
            u = user_map.get(uid)
            if u:
                out.append({
                    "id": uid,
                    "name": u["name"],
                    "display_name": u["display_name"]
                })
        return json.dumps(out)
