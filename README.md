# Team Project Planner

A REST API-based team project planner built with **Django** and **JSON file persistence**.

---

## Thought Process & Design Decisions

### 1. Framework — Django
Django was chosen as required by the problem statement. Since there's no relational data model needed (file-based persistence), Django ORM and migrations are entirely disabled. Only Django's request/response cycle and URL routing are used, keeping the setup lean.

### 2. Persistence — JSON Files
Each entity type is stored in a dedicated JSON file inside the `db/` directory:

| File | Contents |
|------|----------|
| `db/users.json` | All users keyed by UUID |
| `db/teams.json` | All teams keyed by UUID (members list embedded) |
| `db/boards.json` | All boards keyed by UUID |
| `db/tasks.json` | All tasks keyed by UUID |

**Why JSON?** Human-readable, no extra dependencies, trivially inspectable during development. A `FileStore` abstraction class wraps all reads/writes with per-file `threading.Lock` and atomic file replacement (write-to-tmp then `os.replace`) to prevent corruption under concurrent requests.

### 3. ID Generation — UUID4
UUIDs are universally unique and require no coordination between processes, making them ideal for file-based storage.

### 4. Architecture — Three-Layer

```
HTTP Request
    │
    ▼
planner/views.py         ← Django views (HTTP ↔ JSON string bridge)
    │
    ▼
planner/{user,team,board}_impl.py  ← Business logic, extends base classes
    │
    ▼
planner/storage.py       ← FileStore (JSON file I/O, thread safety)
    │
    ▼
db/*.json                ← Persistent data files
```

### 5. Assumptions

- **Admin is always a team member.** The `list_team_users` endpoint includes the admin alongside `members`. The 50-member cap counts the admin.
- **`get_user_teams` includes teams where the user is admin.** The problem says "teams a user belongs to" — being admin counts as belonging.
- **Task `board_id` is passed in the `add_task` request.** The base class docstring omits it, but a task must be associated with a board. This is a necessary extension.
- **Board name uniqueness is scoped to the team.** Two different teams can have boards with the same name.
- **`update_user` allows updating `description`.** The base class only mentions `display_name`, but the describe endpoint returns a `description` field, so it's updatable.
- **`remove_users_from_team` prevents removing the admin.** Removing an admin would leave the team in an invalid state.

---

## Project Structure

```
factwise-python/
├── manage.py                    ← Django entry point
├── requirements.txt
├── README.md
├── ProblemStatement.md
├── user_base.py                 ← Provided abstract base
├── team_base.py                 ← Provided abstract base
├── project_board_base.py        ← Provided abstract base
├── planner_project/
│   ├── settings.py              ← Django settings (no DB, file paths)
│   ├── urls.py                  ← Root URL config
│   └── wsgi.py
├── planner/
│   ├── storage.py               ← Thread-safe JSON FileStore
│   ├── user_impl.py             ← UserBase implementation
│   ├── team_impl.py             ← TeamBase implementation
│   ├── board_impl.py            ← ProjectBoardBase implementation
│   ├── views.py                 ← Django HTTP views
│   └── urls.py                  ← API URL routing
├── db/                          ← Auto-created; JSON data files (excluded from zip)
└── out/                         ← Board export .txt files
```

---

## Setup & Running

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Run the development server
python manage.py runserver
```

The API will be available at `http://127.0.0.1:8000/api/`.

---

## API Reference

### Users — `/api/users/`

| Method | Endpoint | Body |
|--------|----------|------|
| POST | `/api/users/create/` | `{"name": "alice", "display_name": "Alice"}` |
| GET | `/api/users/list/` | — |
| POST | `/api/users/describe/` | `{"id": "<user_id>"}` |
| POST | `/api/users/update/` | `{"id": "<user_id>", "user": {"display_name": "Alice B."}}` |
| POST | `/api/users/teams/` | `{"id": "<user_id>"}` |

### Teams — `/api/teams/`

| Method | Endpoint | Body |
|--------|----------|------|
| POST | `/api/teams/create/` | `{"name": "Alpha", "description": "...", "admin": "<user_id>"}` |
| GET | `/api/teams/list/` | — |
| POST | `/api/teams/describe/` | `{"id": "<team_id>"}` |
| POST | `/api/teams/update/` | `{"id": "<team_id>", "team": {"name": "Beta"}}` |
| POST | `/api/teams/add_users/` | `{"id": "<team_id>", "users": ["<uid1>", "<uid2>"]}` |
| POST | `/api/teams/remove_users/` | `{"id": "<team_id>", "users": ["<uid1>"]}` |
| POST | `/api/teams/users/` | `{"id": "<team_id>"}` |

### Boards & Tasks — `/api/boards/`

| Method | Endpoint | Body |
|--------|----------|------|
| POST | `/api/boards/create/` | `{"name": "Sprint 1", "description": "...", "team_id": "<team_id>"}` |
| POST | `/api/boards/close/` | `{"id": "<board_id>"}` |
| POST | `/api/boards/add_task/` | `{"title": "Fix bug", "description": "...", "user_id": "<uid>", "board_id": "<bid>"}` |
| POST | `/api/boards/update_task/` | `{"id": "<task_id>", "status": "IN_PROGRESS"}` |
| POST | `/api/boards/list/` | `{"id": "<team_id>"}` |
| POST | `/api/boards/export/` | `{"id": "<board_id>"}` |

### Error Responses
All errors return HTTP 400:
```json
{"error": "Human-readable error message"}
```
