"""
TeamImpl — concrete implementation of TeamBase.

Persistence: db/teams.json
Schema per team:
    {
        "id":            "<uuid>",
        "name":          "<unique team name>",
        "description":   "<description>",
        "admin":         "<user_id>",
        "members":       ["<user_id>", ...],   # does NOT include admin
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
from team_base import TeamBase

_store = FileStore('teams.json')
_user_store = FileStore('users.json')

MAX_TEAM_MEMBERS = 50


def _now() -> str:
    return datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')


def _assert_user_exists(user_id: str) -> None:
    if _user_store.get(user_id) is None:
        raise ValueError(f"User with id '{user_id}' not found.")


class TeamImpl(TeamBase):
    """Concrete implementation of the TeamBase API using JSON file storage."""

    # ------------------------------------------------------------------
    # create_team
    # ------------------------------------------------------------------
    def create_team(self, request: str) -> str:
        """
        Create a new team.
        Input:  {"name": "<team_name>", "description": "<desc>", "admin": "<user_id>"}
        Output: {"id": "<team_id>"}
        """
        req = json.loads(request)
        name = req.get('name', '').strip()
        description = req.get('description', '').strip()
        admin = req.get('admin', '').strip()

        if not name:
            raise ValueError("Team name is required.")
        if len(name) > 64:
            raise ValueError("Team name must be at most 64 characters.")
        if len(description) > 128:
            raise ValueError("Description must be at most 128 characters.")
        if not admin:
            raise ValueError("Admin user id is required.")

        _assert_user_exists(admin)

        if _store.exists_by_field('name', name):
            raise ValueError(f"Team name '{name}' already exists.")

        team_id = str(uuid.uuid4())
        team = {
            'id': team_id,
            'name': name,
            'description': description,
            'admin': admin,
            'members': [],
            'creation_time': _now(),
        }
        _store.put(team_id, team)
        return json.dumps({'id': team_id})

    # ------------------------------------------------------------------
    # list_teams
    # ------------------------------------------------------------------
    def list_teams(self) -> str:
        """
        List all teams.
        Output: [{"name": ..., "description": ..., "creation_time": ..., "admin": ...}, ...]
        """
        teams = list(_store.get_all().values())
        result = [
            {
                'name': t['name'],
                'description': t.get('description', ''),
                'creation_time': t['creation_time'],
                'admin': t['admin'],
            }
            for t in sorted(teams, key=lambda x: x['creation_time'])
        ]
        return json.dumps(result)

    # ------------------------------------------------------------------
    # describe_team
    # ------------------------------------------------------------------
    def describe_team(self, request: str) -> str:
        """
        Get team details.
        Input:  {"id": "<team_id>"}
        Output: {"name": ..., "description": ..., "creation_time": ..., "admin": ...}
        """
        req = json.loads(request)
        team_id = req.get('id', '').strip()
        team = _store.get(team_id)
        if team is None:
            raise ValueError(f"Team with id '{team_id}' not found.")
        return json.dumps({
            'name': team['name'],
            'description': team.get('description', ''),
            'creation_time': team['creation_time'],
            'admin': team['admin'],
        })

    # ------------------------------------------------------------------
    # update_team
    # ------------------------------------------------------------------
    def update_team(self, request: str) -> str:
        """
        Update team fields.
        Input:  {"id": "<team_id>", "team": {"name": ..., "description": ..., "admin": ...}}
        """
        req = json.loads(request)
        team_id = req.get('id', '').strip()
        updates = req.get('team', {})

        team = _store.get(team_id)
        if team is None:
            raise ValueError(f"Team with id '{team_id}' not found.")

        new_name = updates.get('name', team['name']).strip()
        new_desc = updates.get('description', team.get('description', '')).strip()
        new_admin = updates.get('admin', team['admin']).strip()

        if len(new_name) > 64:
            raise ValueError("Team name must be at most 64 characters.")
        if len(new_desc) > 128:
            raise ValueError("Description must be at most 128 characters.")

        # Uniqueness check only when name is actually changing
        if new_name != team['name'] and _store.exists_by_field('name', new_name):
            raise ValueError(f"Team name '{new_name}' already exists.")

        if new_admin != team['admin']:
            _assert_user_exists(new_admin)

        team['name'] = new_name
        team['description'] = new_desc
        team['admin'] = new_admin
        _store.put(team_id, team)
        return json.dumps({})

    # ------------------------------------------------------------------
    # add_users_to_team
    # ------------------------------------------------------------------
    def add_users_to_team(self, request: str):
        """
        Add users to a team.
        Input:  {"id": "<team_id>", "users": ["user_id1", "user_id2"]}
        Constraint: total members (including admin) capped at 50.
        """
        req = json.loads(request)
        team_id = req.get('id', '').strip()
        user_ids = req.get('users', [])

        team = _store.get(team_id)
        if team is None:
            raise ValueError(f"Team with id '{team_id}' not found.")

        for uid in user_ids:
            _assert_user_exists(uid)

        members: list = team.get('members', [])
        # Combine existing members + admin for cap calculation
        all_current = set(members) | {team['admin']}
        new_users = [uid for uid in user_ids if uid not in all_current]

        if len(all_current) + len(new_users) > MAX_TEAM_MEMBERS:
            raise ValueError(
                f"Team cannot have more than {MAX_TEAM_MEMBERS} members (including admin)."
            )

        for uid in new_users:
            members.append(uid)

        team['members'] = members
        _store.put(team_id, team)
        return json.dumps({})

    # ------------------------------------------------------------------
    # remove_users_from_team
    # ------------------------------------------------------------------
    def remove_users_from_team(self, request: str):
        """
        Remove users from a team.
        Input:  {"id": "<team_id>", "users": ["user_id1", "user_id2"]}
        """
        req = json.loads(request)
        team_id = req.get('id', '').strip()
        user_ids = set(req.get('users', []))

        team = _store.get(team_id)
        if team is None:
            raise ValueError(f"Team with id '{team_id}' not found.")

        if team['admin'] in user_ids:
            raise ValueError("Cannot remove the team admin from the team.")

        members: list = team.get('members', [])
        team['members'] = [uid for uid in members if uid not in user_ids]
        _store.put(team_id, team)
        return json.dumps({})

    # ------------------------------------------------------------------
    # list_team_users
    # ------------------------------------------------------------------
    def list_team_users(self, request: str):
        """
        List all members of a team (including admin).
        Input:  {"id": "<team_id>"}
        Output: [{"id": ..., "name": ..., "display_name": ...}, ...]
        """
        req = json.loads(request)
        team_id = req.get('id', '').strip()
        team = _store.get(team_id)
        if team is None:
            raise ValueError(f"Team with id '{team_id}' not found.")

        all_member_ids = list({team['admin']} | set(team.get('members', [])))
        result = []
        for uid in all_member_ids:
            user = _user_store.get(uid)
            if user:
                result.append({
                    'id': user['id'],
                    'name': user['name'],
                    'display_name': user['display_name'],
                })
        return json.dumps(result)
