
# Team Project Planner Tool

## 📌 Overview
This project implements a **team project planner tool** with APIs for:
- **Users**: create, list, describe, update, get teams
- **Teams**: create, list, describe, update, add/remove users, list members
- **Boards & Tasks**: create/close boards, add/update tasks, list boards, export board

All data is persisted locally in **JSON files** under the `db/` directory.  
Boards can be exported as human-readable `.txt` files in the `out/` directory.

---

## 🛠 Design Choices
- **Persistence**: Used **JSON files** for simplicity (`users.json`, `teams.json`, `boards.json`).  
  - Easy to read & debug.  
  - No external dependencies required.
- **IDs**: All users, teams, boards, and tasks use **UUIDs** to guarantee uniqueness.
- **Input/Output**: Every API strictly accepts and returns **JSON strings**.
- **Constraints Enforced**:
  - Usernames unique, max 64 chars.  
  - Display names max 128 chars.  
  - Team names unique, max 64 chars; description max 128 chars.  
  - Board names unique per team, max 64 chars.  
  - Task titles unique per board, max 64 chars; description max 128 chars.  
  - A team can have **at most 50 users** (excluding admin).  
  - A board can only be closed when **all tasks are COMPLETE**.  
  - Tasks can only be assigned to users in the team (admin or member).  
- **Export**: Boards are exported to a `.txt` file grouped by task status (OPEN / IN_PROGRESS / COMPLETE).

---

## 📂 Folder Structure
```
project/
├── __init__.py
├── user_base.py
├── team_base.py
├── project_board_base.py
├── user_impl.py
├── team_impl.py
├── board_impl.py
├── main.py
├── db/              # JSON storage
│   ├── users.json
│   ├── teams.json
│   └── boards.json
└── out/             # exported boards
```

---

## ▶️ Running the Project

### 1. Install Python
Ensure Python **3.10+** is installed.

### 2. Run the main test script
```bash
python main.py
```

This will:
- Reset the `db/` to empty.
- Create users, teams, boards, and tasks.
- Run through **all APIs** and edge cases.
- Export a board file into `out/`.

---

## 🧪 Example Output

```
=== Users Created ===
[{'id': '...'}, {'id': '...'}]

=== Duplicate User Creation (ERROR) ===
Constraint violation: user name must be unique

=== Team Created ===
{'id': '...'}

=== Duplicate Team Creation (ERROR) ===
Constraint violation: Team name must be unique

=== Board1 Created ===
{'id': '...'}

=== Duplicate Board Creation (ERROR) ===
Constraint violation: board name must be unique for a team

=== Tasks Added ===
[{'id': '...'}, {'id': '...'}]

=== Task assigned to outsider (ERROR) ===
User is not a member/admin of the board's team

=== Close Board with incomplete tasks (ERROR) ===
Constraint violation: You can only close boards with all tasks marked as COMPLETE

=== Close Board Success ===
{"id": "...", "closed": true}

=== Export Board1 ===
{"out_file": "board_<id>.txt"}

=== Users added so far (50) ===
[ ... list of 50 users ... ]

=== Adding user51 failed ===
Constraint violation: Max 50 users in a team
```

---

## 📑 Exported Board Example
Example file (`out/board_<id>.txt`):

```
Board: Board1 (d3d84931-8c12-4bb3-b370-0b8f2757e544)
Team ID: 81769e6c-aee8-43db-abc9-1657fcd2387b
Status: CLOSED
Created: 2025-08-19T12:00:00
Closed: 2025-08-19T19:30:58

Tasks:
  [OPEN]
    - (none)
  [IN_PROGRESS]
    - (none)
  [COMPLETE]
    - Task1 (4321697c-f46a-4bdf-a1f5-d3b6d39118be)
        desc: Implement login feature
        assignee: a1e21375-2ca2-4bca-933a-f04a15858ef4
        created: 2025-08-19T19:30:58
```

---

## 🧠 Assumptions
- `add_task` requires a `board_id` field (the base class docstring omitted it).  
- Team admin is not auto-added to the `users` list but is always considered part of the team.  
- Board/task timestamps default to current time if not provided.  

---

## ✅ Evaluation Criteria
This project covers:
- Implementation of all required use cases.  
- Clean modular code with clear abstractions.  
- Local persistence using JSON.  
- Edge cases tested in `main.py`.  
- Export feature for readability.  
- README.md that documents design, usage, and assumptions.
