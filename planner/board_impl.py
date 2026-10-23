"""
ProjectBoardImpl — concrete implementation of ProjectBoardBase.

Persistence:
    db/boards.json  — stores board records
    db/tasks.json   — stores task records

Board schema:
    {
        "id":            "<uuid>",
        "name":          "<unique per team>",
        "description":   "<description>",
        "team_id":       "<team_id>",
        "status":        "OPEN | CLOSED",
        "creation_time": "<ISO-8601>",
        "end_time":      "<ISO-8601> | null"
    }

Task schema:
    {
        "id":            "<uuid>",
        "title":         "<unique per board>",
        "description":   "<description>",
        "user_id":       "<user_id>",
        "board_id":      "<board_id>",
        "status":        "OPEN | IN_PROGRESS | COMPLETE",
        "creation_time": "<ISO-8601>"
    }
"""
import json
import uuid
from datetime import datetime, timezone
from pathlib import Path

from django.conf import settings
from planner.storage import FileStore

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from project_board_base import ProjectBoardBase

_board_store = FileStore('boards.json')
_task_store = FileStore('tasks.json')
_team_store = FileStore('teams.json')
_user_store = FileStore('users.json')

BOARD_STATUS_OPEN = 'OPEN'
BOARD_STATUS_CLOSED = 'CLOSED'

TASK_STATUS_OPEN = 'OPEN'
TASK_STATUS_IN_PROGRESS = 'IN_PROGRESS'
TASK_STATUS_COMPLETE = 'COMPLETE'

VALID_TASK_STATUSES = {TASK_STATUS_OPEN, TASK_STATUS_IN_PROGRESS, TASK_STATUS_COMPLETE}


def _now() -> str:
    return datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')


class ProjectBoardImpl(ProjectBoardBase):
    """Concrete implementation of ProjectBoardBase using JSON file storage."""

    # ------------------------------------------------------------------
    # create_board
    # ------------------------------------------------------------------
    def create_board(self, request: str):
        """
        Create a project board for a team.
        Input:  {"name": ..., "description": ..., "team_id": ..., "creation_time": ...}
        Output: {"id": "<board_id>"}
        Constraint: board name unique per team.
        """
        req = json.loads(request)
        name = req.get('name', '').strip()
        description = req.get('description', '').strip()
        team_id = req.get('team_id', '').strip()
        creation_time = req.get('creation_time', _now())

        if not name:
            raise ValueError("Board name is required.")
        if len(name) > 64:
            raise ValueError("Board name must be at most 64 characters.")
        if len(description) > 128:
            raise ValueError("Description must be at most 128 characters.")
        if not team_id:
            raise ValueError("team_id is required.")
        if _team_store.get(team_id) is None:
            raise ValueError(f"Team with id '{team_id}' not found.")

        # Uniqueness: board name must be unique within the same team
        for board in _board_store.get_all().values():
            if board['team_id'] == team_id and board['name'] == name:
                raise ValueError(
                    f"Board name '{name}' already exists for this team."
                )

        board_id = str(uuid.uuid4())
        board = {
            'id': board_id,
            'name': name,
            'description': description,
            'team_id': team_id,
            'status': BOARD_STATUS_OPEN,
            'creation_time': creation_time,
            'end_time': None,
        }
        _board_store.put(board_id, board)
        return json.dumps({'id': board_id})

    # ------------------------------------------------------------------
    # close_board
    # ------------------------------------------------------------------
    def close_board(self, request: str) -> str:
        """
        Close a board. All tasks must be COMPLETE first.
        Input:  {"id": "<board_id>"}
        """
        req = json.loads(request)
        board_id = req.get('id', '').strip()

        board = _board_store.get(board_id)
        if board is None:
            raise ValueError(f"Board with id '{board_id}' not found.")
        if board['status'] == BOARD_STATUS_CLOSED:
            raise ValueError("Board is already closed.")

        # Check all tasks are complete
        tasks = [t for t in _task_store.get_all().values()
                 if t['board_id'] == board_id]
        incomplete = [t for t in tasks if t['status'] != TASK_STATUS_COMPLETE]
        if incomplete:
            raise ValueError(
                f"Cannot close board: {len(incomplete)} task(s) are not COMPLETE."
            )

        board['status'] = BOARD_STATUS_CLOSED
        board['end_time'] = _now()
        _board_store.put(board_id, board)
        return json.dumps({})

    # ------------------------------------------------------------------
    # add_task
    # ------------------------------------------------------------------
    def add_task(self, request: str) -> str:
        """
        Add a task to a board.
        Input:  {"title": ..., "description": ..., "user_id": ..., "creation_time": ...}
              + "board_id": ... (required)
        Output: {"id": "<task_id>"}
        Constraint: only OPEN boards, unique title per board.
        """
        req = json.loads(request)
        title = req.get('title', '').strip()
        description = req.get('description', '').strip()
        user_id = req.get('user_id', '').strip()
        board_id = req.get('board_id', '').strip()
        creation_time = req.get('creation_time', _now())

        if not title:
            raise ValueError("Task title is required.")
        if len(title) > 64:
            raise ValueError("Task title must be at most 64 characters.")
        if len(description) > 128:
            raise ValueError("Description must be at most 128 characters.")
        if not board_id:
            raise ValueError("board_id is required.")
        if not user_id:
            raise ValueError("user_id is required.")

        board = _board_store.get(board_id)
        if board is None:
            raise ValueError(f"Board with id '{board_id}' not found.")
        if board['status'] != BOARD_STATUS_OPEN:
            raise ValueError("Tasks can only be added to OPEN boards.")
        if _user_store.get(user_id) is None:
            raise ValueError(f"User with id '{user_id}' not found.")

        # Unique title per board
        for task in _task_store.get_all().values():
            if task['board_id'] == board_id and task['title'] == title:
                raise ValueError(
                    f"Task title '{title}' already exists on this board."
                )

        task_id = str(uuid.uuid4())
        task = {
            'id': task_id,
            'title': title,
            'description': description,
            'user_id': user_id,
            'board_id': board_id,
            'status': TASK_STATUS_OPEN,
            'creation_time': creation_time,
        }
        _task_store.put(task_id, task)
        return json.dumps({'id': task_id})

    # ------------------------------------------------------------------
    # update_task_status
    # ------------------------------------------------------------------
    def update_task_status(self, request: str):
        """
        Update the status of a task.
        Input:  {"id": "<task_id>", "status": "OPEN | IN_PROGRESS | COMPLETE"}
        """
        req = json.loads(request)
        task_id = req.get('id', '').strip()
        new_status = req.get('status', '').strip().upper()

        if new_status not in VALID_TASK_STATUSES:
            raise ValueError(
                f"Invalid status '{new_status}'. Must be one of {VALID_TASK_STATUSES}."
            )

        task = _task_store.get(task_id)
        if task is None:
            raise ValueError(f"Task with id '{task_id}' not found.")

        task['status'] = new_status
        _task_store.put(task_id, task)
        return json.dumps({})

    # ------------------------------------------------------------------
    # list_boards
    # ------------------------------------------------------------------
    def list_boards(self, request: str) -> str:
        """
        List all OPEN boards for a team.
        Input:  {"id": "<team_id>"}
        Output: [{"id": ..., "name": ...}, ...]
        """
        req = json.loads(request)
        team_id = req.get('id', '').strip()

        if _team_store.get(team_id) is None:
            raise ValueError(f"Team with id '{team_id}' not found.")

        boards = [
            b for b in _board_store.get_all().values()
            if b['team_id'] == team_id and b['status'] == BOARD_STATUS_OPEN
        ]
        result = [{'id': b['id'], 'name': b['name']} for b in boards]
        return json.dumps(result)

    # ------------------------------------------------------------------
    # export_board
    # ------------------------------------------------------------------
    def export_board(self, request: str) -> str:
        """
        Export a board as a formatted .txt file in the out/ directory.
        Input:  {"id": "<board_id>"}
        Output: {"out_file": "<filename>"}
        """
        req = json.loads(request)
        board_id = req.get('id', '').strip()

        board = _board_store.get(board_id)
        if board is None:
            raise ValueError(f"Board with id '{board_id}' not found.")

        tasks = sorted(
            [t for t in _task_store.get_all().values() if t['board_id'] == board_id],
            key=lambda x: x['creation_time'],
        )

        team = _team_store.get(board['team_id']) or {}

        # ── Build a visually rich plaintext report ──────────────────────
        lines = []
        width = 70
        SEP = '=' * width
        THIN = '-' * width

        def center(text: str) -> str:
            return text.center(width)

        def section(label: str) -> str:
            return f"  >> {label}"

        lines.append(SEP)
        lines.append(center('*** PROJECT BOARD REPORT ***'))
        lines.append(SEP)
        lines.append('')
        lines.append(section(f"Board   : {board['name']}"))
        lines.append(section(f"Team    : {team.get('name', 'N/A')}"))
        lines.append(section(f"Status  : {board['status']}"))
        lines.append(section(f"Created : {board['creation_time']}"))
        if board.get('end_time'):
            lines.append(section(f"Closed  : {board['end_time']}"))
        lines.append(section(f"Desc    : {board.get('description', '')}"))
        lines.append('')

        # Task summary
        total = len(tasks)
        done = sum(1 for t in tasks if t['status'] == TASK_STATUS_COMPLETE)
        in_prog = sum(1 for t in tasks if t['status'] == TASK_STATUS_IN_PROGRESS)
        open_t = sum(1 for t in tasks if t['status'] == TASK_STATUS_OPEN)

        lines.append(THIN)
        lines.append(center(f'TASK SUMMARY  ({total} total)'))
        lines.append(THIN)
        bar_done = int((done / total * 40) if total else 0)
        progress_bar = '#' * bar_done + '.' * (40 - bar_done)
        pct = int(done / total * 100) if total else 0
        lines.append(f"  Progress  [{progress_bar}] {pct}%")
        lines.append(f"  [DONE] Complete   : {done}")
        lines.append(f"  [WIP]  In Progress: {in_prog}")
        lines.append(f"  [TODO] Open       : {open_t}")
        lines.append('')

        # Task details
        if tasks:
            lines.append(THIN)
            lines.append(center('TASKS'))
            lines.append(THIN)
            status_icon = {
                TASK_STATUS_COMPLETE:    '[DONE]',
                TASK_STATUS_IN_PROGRESS: '[WIP] ',
                TASK_STATUS_OPEN:        '[TODO]',
            }
            for i, task in enumerate(tasks, 1):
                icon = status_icon.get(task['status'], '      ')
                user = _user_store.get(task['user_id']) or {}
                lines.append(
                    f"  {i:>2}. {icon} [{task['status']:<11}] {task['title']}"
                )
                lines.append(
                    f"       Assigned : {user.get('display_name', user.get('name', task['user_id']))}"
                )
                lines.append(f"       Created  : {task['creation_time']}")
                if task.get('description'):
                    lines.append(f"       Desc     : {task['description']}")
                lines.append('')
        else:
            lines.append('  (No tasks on this board)')
            lines.append('')

        lines.append(SEP)
        lines.append(center(f"Generated at {_now()}"))
        lines.append(SEP)

        content = '\n'.join(lines)

        # Safe filename: replace spaces/special chars
        safe_name = board['name'].replace(' ', '_').replace('/', '-')
        filename = f"board_{safe_name}_{board_id[:8]}.txt"
        out_path = settings.OUT_DIR / filename
        with open(out_path, 'w', encoding='utf-8') as f:
            f.write(content)

        return json.dumps({'out_file': filename})
