"""
UserImpl — concrete implementation of UserBase.

Persistence: db/users.json
Schema per user:
    {
        "id":            "<uuid>",
        "name":          "<unique username>",
        "display_name":  "<display name>",
        "description":   "<optional description>",
        "creation_time": "<ISO-8601 datetime>"
    }
"""
import json
import uuid
from datetime import datetime, timezone

from planner.storage import FileStore

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from user_base import UserBase

_store = FileStore('users.json')


def _now() -> str:
    return datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')


class UserImpl(UserBase):
    """Concrete implementation of the UserBase API using JSON file storage."""

    # ------------------------------------------------------------------
    # create_user
    # ------------------------------------------------------------------
    def create_user(self, request: str) -> str:
        """
        Create a new user.
        Input:  {"name": "<user_name>", "display_name": "<display name>"}
        Output: {"id": "<user_id>"}
        Raises ValueError for constraint violations.
        """
        req = json.loads(request)
        name = req.get('name', '').strip()
        display_name = req.get('display_name', '').strip()

        # Validate constraints
        if not name:
            raise ValueError("User name is required.")
        if len(name) > 64:
            raise ValueError("User name must be at most 64 characters.")
        if len(display_name) > 64:
            raise ValueError("Display name must be at most 64 characters.")
        if _store.exists_by_field('name', name):
            raise ValueError(f"User name '{name}' already exists.")

        user_id = str(uuid.uuid4())
        user = {
            'id': user_id,
            'name': name,
            'display_name': display_name,
            'description': '',
            'creation_time': _now(),
        }
        _store.put(user_id, user)
        return json.dumps({'id': user_id})

    # ------------------------------------------------------------------
    # list_users
    # ------------------------------------------------------------------
    def list_users(self) -> str:
        """
        List all users.
        Output: [{"name": ..., "display_name": ..., "creation_time": ...}, ...]
        """
        users = list(_store.get_all().values())
        result = [
            {
                'name': u['name'],
                'display_name': u['display_name'],
                'creation_time': u['creation_time'],
            }
            for u in sorted(users, key=lambda x: x['creation_time'])
        ]
        return json.dumps(result)

    # ------------------------------------------------------------------
    # describe_user
    # ------------------------------------------------------------------
    def describe_user(self, request: str) -> str:
        """
        Get detailed info about a user.
        Input:  {"id": "<user_id>"}
        Output: {"name": ..., "description": ..., "creation_time": ...}
        """
        req = json.loads(request)
        user_id = req.get('id', '').strip()
        user = _store.get(user_id)
        if user is None:
            raise ValueError(f"User with id '{user_id}' not found.")
        return json.dumps({
            'name': user['name'],
            'description': user.get('description', ''),
            'creation_time': user['creation_time'],
        })

    # ------------------------------------------------------------------
    # update_user
    # ------------------------------------------------------------------
    def update_user(self, request: str) -> str:
        """
        Update a user's display_name and/or description.
        Input:  {"id": "<user_id>", "user": {"display_name": ..., "description": ...}}
        Note:   'name' (username) cannot be updated.
        """
        req = json.loads(request)
        user_id = req.get('id', '').strip()
        updates = req.get('user', {})

        user = _store.get(user_id)
        if user is None:
            raise ValueError(f"User with id '{user_id}' not found.")

        if 'name' in updates:
            raise ValueError("User name cannot be updated.")

        display_name = updates.get('display_name', user['display_name'])
        description = updates.get('description', user.get('description', ''))

        if len(display_name) > 128:
            raise ValueError("Display name must be at most 128 characters.")

        user['display_name'] = display_name
        user['description'] = description
        _store.put(user_id, user)
        return json.dumps({})

    # ------------------------------------------------------------------
    # get_user_teams
    # ------------------------------------------------------------------
    def get_user_teams(self, request: str) -> str:
        """
        List all teams a user belongs to.
        Input:  {"id": "<user_id>"}
        Output: [{"name": ..., "description": ..., "creation_time": ...}, ...]
        """
        from planner.storage import FileStore as FS
        req = json.loads(request)
        user_id = req.get('id', '').strip()

        if _store.get(user_id) is None:
            raise ValueError(f"User with id '{user_id}' not found.")

        team_store = FS('teams.json')
        teams = team_store.get_all()

        result = []
        for team in teams.values():
            members = team.get('members', [])
            if user_id in members or team.get('admin') == user_id:
                result.append({
                    'name': team['name'],
                    'description': team.get('description', ''),
                    'creation_time': team['creation_time'],
                })
        return json.dumps(result)
