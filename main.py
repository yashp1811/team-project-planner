import json
import os

from user_impl import User
from team_impl import Team
from board_impl import ProjectBoard

DB_FILES = [
    os.path.join("db", "users.json"),
    os.path.join("db", "teams.json"),
    os.path.join("db", "boards.json"),
]

def reset_db():
    os.makedirs("db", exist_ok=True)
    for f in DB_FILES:
        with open(f, "w", encoding="utf-8") as fh:
            json.dump([], fh)

def pretty(title, result):
    print("\n=== " + title + " ===")
    print(result)

def safe_call(title, func, *args, **kwargs):
    try:
        res = func(*args, **kwargs)
        pretty(title, res)
    except Exception as e:
        pretty(title + " (ERROR)", str(e))

def main():
    reset_db()

    user_api = User()
    team_api = Team()
    board_api = ProjectBoard()

    # 1. Create Users (Alice, Bob)
    u1 = json.loads(user_api.create_user(json.dumps({"name": "alice", "display_name": "Alice Doe"})))
    u2 = json.loads(user_api.create_user(json.dumps({"name": "bob", "display_name": "Bob Smith"})))
    pretty("Users Created", [u1, u2])

    # Edge Case: Duplicate user
    safe_call("Duplicate User Creation",
              user_api.create_user, json.dumps({"name": "alice", "display_name": "Alice Clone"}))

    # 2. Create Team
    t1 = json.loads(team_api.create_team(json.dumps({
        "name": "TeamX",
        "description": "Main Project Team",
        "admin": u1["id"]
    })))
    pretty("Team Created", t1)

    # Edge Case: Duplicate team
    safe_call("Duplicate Team Creation",
              team_api.create_team, json.dumps({
                  "name": "TeamX",
                  "description": "Another project team",
                  "admin": u1["id"]
              }))

    # 3. Add Bob to Team
    team_api.add_users_to_team(json.dumps({"id": t1["id"], "users": [u2["id"]]}))

    # 4. Create Board1
    b1 = json.loads(board_api.create_board(json.dumps({
        "name": "Board1",
        "description": "Sprint 1 Board",
        "team_id": t1["id"],
        "creation_time": "2025-08-19T12:00:00"
    })))
    pretty("Board1 Created", b1)

    # Edge Case: Duplicate board name in same team
    safe_call("Duplicate Board Creation",
              board_api.create_board, json.dumps({
                  "name": "Board1",
                  "description": "Another board",
                  "team_id": t1["id"],
                  "creation_time": "2025-08-19T12:30:00"
              }))

    # 5. Add tasks
    task1 = json.loads(board_api.add_task(json.dumps({
        "board_id": b1["id"], "title": "Task1", "description": "Implement login", "user_id": u1["id"]
    })))
    task2 = json.loads(board_api.add_task(json.dumps({
        "board_id": b1["id"], "title": "Task2", "description": "Implement signup", "user_id": u2["id"]
    })))
    pretty("Tasks Added", [task1, task2])

    # Edge Case: Task assigned to user not in team
    outsider = json.loads(user_api.create_user(json.dumps({"name": "outsider", "display_name": "Hacker"})))
    safe_call("Task assigned to outsider",
              board_api.add_task, json.dumps({
                  "board_id": b1["id"], "title": "OutsiderTask", "description": "Should fail", "user_id": outsider["id"]
              }))

    # Edge Case: Duplicate Task Name
    safe_call("Duplicate Task Creation",
              board_api.add_task, json.dumps({
                  "board_id": b1["id"], "title": "Task1", "description": "Duplicate", "user_id": u1["id"]
              }))

    # 6. Try closing board before tasks complete (should fail)
    safe_call("Close Board with incomplete tasks",
              board_api.close_board, json.dumps({"id": b1["id"]}))

    # Complete tasks one by one
    board_api.update_task_status(json.dumps({"id": task1["id"], "status": "COMPLETE"}))
    safe_call("Close Board with 1 incomplete task",
              board_api.close_board, json.dumps({"id": b1["id"]}))
    board_api.update_task_status(json.dumps({"id": task2["id"], "status": "COMPLETE"}))
    pretty("Close Board Success", board_api.close_board(json.dumps({"id": b1["id"]})))

    # 7. Export Board1
    pretty("Export Board1", board_api.export_board(json.dumps({"id": b1["id"]})))

    # 8. Test max 50 users in a team
    new_users = []
    for i in range(3, 55):  # create 52 extra users
        uid = json.loads(user_api.create_user(json.dumps({"name": f"user{i}", "display_name": f"User {i}"})))
        new_users.append(uid["id"])

    # Add users one by one, stop at error
    for i, uid in enumerate(new_users):
        try:
            team_api.add_users_to_team(json.dumps({"id": t1["id"], "users": [uid]}))
            if i + 1 in (10, 25, 50):  # print checkpoints
                pretty(f"Users added so far ({i+1})",
                       team_api.list_team_users(json.dumps({"id": t1["id"]})))
        except Exception as e:
            pretty(f"Adding user{i+3} failed", str(e))
            break


if __name__ == "__main__":
    main()
