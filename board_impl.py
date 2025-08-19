
import os
import json
import uuid
from datetime import datetime
from typing import List, Dict, Any
from project_board_base import ProjectBoardBase

ISO = "%Y-%m-%dT%H:%M:%S"

def _now_iso() -> str:
    return datetime.now().strftime(ISO)

VALID_STATUSES = {"OPEN", "IN_PROGRESS", "COMPLETE"}

class ProjectBoard(ProjectBoardBase):
    def __init__(self, db_root: str = "db", out_root: str = "out"):
        self.db_root = db_root
        self.out_root = out_root
        os.makedirs(self.db_root, exist_ok=True)
        os.makedirs(self.out_root, exist_ok=True)
        self.boards_path = os.path.join(self.db_root, "boards.json")
        self.teams_path = os.path.join(self.db_root, "teams.json")
        self.users_path = os.path.join(self.db_root, "users.json")
        if not os.path.exists(self.boards_path):
            with open(self.boards_path, "w", encoding="utf-8") as f:
                json.dump([], f)
        for p in (self.teams_path, self.users_path):
            if not os.path.exists(p):
                with open(p, "w", encoding="utf-8") as f:
                    json.dump([], f)

    def _load_boards(self) -> List[Dict[str, Any]]:
        with open(self.boards_path, "r", encoding="utf-8") as f:
            return json.load(f)

    def _save_boards(self, boards: List[Dict[str, Any]]):
        with open(self.boards_path, "w", encoding="utf-8") as f:
            json.dump(boards, f, ensure_ascii=False, indent=2)

    def _team_exists(self, team_id: str) -> bool:
        with open(self.teams_path, "r", encoding="utf-8") as f:
            teams = json.load(f)
        return any(t["id"] == team_id for t in teams)

    def _user_in_team(self, user_id: str, team_id: str) -> bool:
        with open(self.teams_path, "r", encoding="utf-8") as f:
            teams = json.load(f)
        t = next((x for x in teams if x["id"] == team_id), None)
        if not t:
            return False
        return user_id == t.get("admin") or user_id in t.get("users", [])

    def _user_exists(self, user_id: str) -> bool:
        with open(self.users_path, "r", encoding="utf-8") as f:
            users = json.load(f)
        return any(u["id"] == user_id for u in users)

    def create_board(self, request: str):
        data = json.loads(request)
        name = data.get("name")
        desc = data.get("description", "")
        team_id = data.get("team_id")
        creation_time = data.get("creation_time") or _now_iso()

        if not name or not isinstance(name, str):
            raise ValueError("Missing or invalid 'name'")
        if len(name) > 64:
            raise ValueError("Constraint violation: board name can be max 64 characters")
        if not isinstance(desc, str):
            raise ValueError("Invalid 'description'")
        if len(desc) > 128:
            raise ValueError("Constraint violation: description can be max 128 characters")
        if not team_id or not isinstance(team_id, str):
            raise ValueError("Missing or invalid 'team_id'")
        if not self._team_exists(team_id):
            raise ValueError("Team does not exist")

        boards = self._load_boards()
        # name unique within a team
        if any(b["team_id"] == team_id and b["name"].lower() == name.lower() for b in boards):
            raise ValueError("Constraint violation: board name must be unique for a team")

        board = {
            "id": str(uuid.uuid4()),
            "name": name,
            "description": desc,
            "team_id": team_id,
            "creation_time": creation_time,
            "status": "OPEN",
            "end_time": None,
            "tasks": []  # tasks embedded in board
        }
        boards.append(board)
        self._save_boards(boards)
        return json.dumps({"id": board["id"]})

    def close_board(self, request: str) -> str:
        rid = json.loads(request).get("id")
        if not rid:
            raise ValueError("Missing 'id'")
        boards = self._load_boards()
        b = next((x for x in boards if x["id"] == rid), None)
        if not b:
            raise ValueError("Board not found")
        # Ensure all tasks COMPLETE
        if any(t["status"] != "COMPLETE" for t in b.get("tasks", [])):
            raise ValueError("Constraint violation: You can only close boards with all tasks marked as COMPLETE")
        b["status"] = "CLOSED"
        b["end_time"] = _now_iso()
        self._save_boards(boards)
        return json.dumps({"id": rid, "closed": True})

    def add_task(self, request: str) -> str:
        data = json.loads(request)
        # Assumption: request must include 'board_id' (not present in base doc). Documented in README.
        board_id = data.get("board_id")
        title = data.get("title")
        desc = data.get("description", "")
        user_id = data.get("user_id")
        creation_time = data.get("creation_time") or _now_iso()

        if not board_id:
            raise ValueError("Missing 'board_id'")
        if not title or not isinstance(title, str):
            raise ValueError("Missing or invalid 'title'")
        if len(title) > 64:
            raise ValueError("Constraint violation: title can be max 64 characters")
        if not isinstance(desc, str):
            raise ValueError("Invalid 'description'")
        if len(desc) > 128:
            raise ValueError("Constraint violation: description can be max 128 characters")
        if not user_id or not isinstance(user_id, str):
            raise ValueError("Missing or invalid 'user_id'")
        if not self._user_exists(user_id):
            raise ValueError("User does not exist")

        boards = self._load_boards()
        b = next((x for x in boards if x["id"] == board_id), None)
        if not b:
            raise ValueError("Board not found")
        if b["status"] != "OPEN":
            raise ValueError("Constraint violation: Can only add task to an OPEN board")
        # user must belong to the board's team
        if not self._user_in_team(user_id, b["team_id"]):
            raise ValueError("User is not a member/admin of the board's team")
        # title unique within board
        if any(t["title"].lower() == title.lower() for t in b.get("tasks", [])):
            raise ValueError("Constraint violation: task title must be unique for a board")

        task = {
            "id": str(uuid.uuid4()),
            "title": title,
            "description": desc,
            "user_id": user_id,
            "creation_time": creation_time,
            "status": "OPEN"
        }
        b["tasks"].append(task)
        self._save_boards(boards)
        return json.dumps({"id": task["id"]})

    def update_task_status(self, request: str):
        data = json.loads(request)
        tid = data.get("id")
        status = data.get("status")
        if not tid:
            raise ValueError("Missing 'id'")
        if status not in VALID_STATUSES:
            raise ValueError("Invalid status. Allowed: OPEN | IN_PROGRESS | COMPLETE")
        boards = self._load_boards()
        for b in boards:
            for t in b.get("tasks", []):
                if t["id"] == tid:
                    t["status"] = status
                    self._save_boards(boards)
                    return json.dumps({"id": tid, "status": status})
        raise ValueError("Task not found")

    def list_boards(self, request: str) -> str:
        team_id = json.loads(request).get("id")
        if not team_id:
            raise ValueError("Missing 'id' (team_id)")
        boards = self._load_boards()
        out = [
            {"id": b["id"], "name": b["name"]}
            for b in boards
            if b["team_id"] == team_id and b.get("status") == "OPEN"
        ]
        return json.dumps(out)

    def export_board(self, request: str) -> str:
        rid = json.loads(request).get("id")
        if not rid:
            raise ValueError("Missing 'id'")
        boards = self._load_boards()
        b = next((x for x in boards if x["id"] == rid), None)
        if not b:
            raise ValueError("Board not found")

        # Create presentable text output
        lines = []
        lines.append(f"Board: {b['name']} ({b['id']})")
        lines.append(f"Team ID: {b['team_id']}")
        lines.append(f"Status: {b['status']}")
        lines.append(f"Created: {b['creation_time']}")
        lines.append(f"Closed: {b.get('end_time') or '-'}")
        lines.append("")
        lines.append("Tasks:")
        # Group tasks by status
        status_groups = {"OPEN": [], "IN_PROGRESS": [], "COMPLETE": []}
        for t in b.get("tasks", []):
            status_groups.setdefault(t["status"], []).append(t)
        for s in ("OPEN", "IN_PROGRESS", "COMPLETE"):
            lines.append(f"  [{s}]")
            tasks = status_groups.get(s, [])
            if not tasks:
                lines.append("    - (none)")
            for t in tasks:
                lines.append(f"    - {t['title']} ({t['id']})")
                if t.get('description'):
                    lines.append(f"        desc: {t['description']}")
                lines.append(f"        assignee: {t['user_id']}")
                lines.append(f"        created: {t['creation_time']}")

        out_name = f"board_{b['id']}.txt"
        out_path = os.path.join(self.out_root, out_name)
        with open(out_path, "w", encoding="utf-8") as f:
            f.write("\n".join(lines))
        return json.dumps({"out_file": out_name})
