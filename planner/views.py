"""
Django views for the Team Project Planner API.

All endpoints accept JSON body (POST) and return JSON responses.
On success:  HTTP 200 with the impl's return value.
On error:    HTTP 400 with {"error": "<message>"}.

Endpoints:
  Users
    POST /api/users/create/
    GET  /api/users/list/
    POST /api/users/describe/
    POST /api/users/update/
    POST /api/users/teams/

  Teams
    POST /api/teams/create/
    GET  /api/teams/list/
    POST /api/teams/describe/
    POST /api/teams/update/
    POST /api/teams/add_users/
    POST /api/teams/remove_users/
    POST /api/teams/users/

  Boards / Tasks
    POST /api/boards/create/
    POST /api/boards/close/
    POST /api/boards/add_task/
    POST /api/boards/update_task/
    POST /api/boards/list/
    POST /api/boards/export/
"""
import json
import os

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'planner_project.settings')

from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods

from planner.user_impl import UserImpl
from planner.team_impl import TeamImpl
from planner.board_impl import ProjectBoardImpl

_user_api = UserImpl()
_team_api = TeamImpl()
_board_api = ProjectBoardImpl()


def _ok(raw: str) -> JsonResponse:
    """Wrap a JSON string in a JsonResponse."""
    return JsonResponse(json.loads(raw), safe=False)


def _err(exc: Exception, status: int = 400) -> JsonResponse:
    return JsonResponse({'error': str(exc)}, status=status)


def _body(request) -> str:
    """Return request body as a JSON string (pass-through)."""
    return request.body.decode('utf-8') or '{}'


# ══════════════════════════════════════════════════════════════
# User views
# ══════════════════════════════════════════════════════════════

@csrf_exempt
@require_http_methods(['POST'])
def create_user(request):
    try:
        return _ok(_user_api.create_user(_body(request)))
    except (ValueError, KeyError) as e:
        return _err(e)


@csrf_exempt
@require_http_methods(['GET'])
def list_users(request):
    try:
        return _ok(_user_api.list_users())
    except Exception as e:
        return _err(e)


@csrf_exempt
@require_http_methods(['POST'])
def describe_user(request):
    try:
        return _ok(_user_api.describe_user(_body(request)))
    except (ValueError, KeyError) as e:
        return _err(e)


@csrf_exempt
@require_http_methods(['POST'])
def update_user(request):
    try:
        return _ok(_user_api.update_user(_body(request)))
    except (ValueError, KeyError) as e:
        return _err(e)


@csrf_exempt
@require_http_methods(['POST'])
def get_user_teams(request):
    try:
        return _ok(_user_api.get_user_teams(_body(request)))
    except (ValueError, KeyError) as e:
        return _err(e)


# ══════════════════════════════════════════════════════════════
# Team views
# ══════════════════════════════════════════════════════════════

@csrf_exempt
@require_http_methods(['POST'])
def create_team(request):
    try:
        return _ok(_team_api.create_team(_body(request)))
    except (ValueError, KeyError) as e:
        return _err(e)


@csrf_exempt
@require_http_methods(['GET'])
def list_teams(request):
    try:
        return _ok(_team_api.list_teams())
    except Exception as e:
        return _err(e)


@csrf_exempt
@require_http_methods(['POST'])
def describe_team(request):
    try:
        return _ok(_team_api.describe_team(_body(request)))
    except (ValueError, KeyError) as e:
        return _err(e)


@csrf_exempt
@require_http_methods(['POST'])
def update_team(request):
    try:
        return _ok(_team_api.update_team(_body(request)))
    except (ValueError, KeyError) as e:
        return _err(e)


@csrf_exempt
@require_http_methods(['POST'])
def add_users_to_team(request):
    try:
        return _ok(_team_api.add_users_to_team(_body(request)))
    except (ValueError, KeyError) as e:
        return _err(e)


@csrf_exempt
@require_http_methods(['POST'])
def remove_users_from_team(request):
    try:
        return _ok(_team_api.remove_users_from_team(_body(request)))
    except (ValueError, KeyError) as e:
        return _err(e)


@csrf_exempt
@require_http_methods(['POST'])
def list_team_users(request):
    try:
        return _ok(_team_api.list_team_users(_body(request)))
    except (ValueError, KeyError) as e:
        return _err(e)


# ══════════════════════════════════════════════════════════════
# Board / Task views
# ══════════════════════════════════════════════════════════════

@csrf_exempt
@require_http_methods(['POST'])
def create_board(request):
    try:
        return _ok(_board_api.create_board(_body(request)))
    except (ValueError, KeyError) as e:
        return _err(e)


@csrf_exempt
@require_http_methods(['POST'])
def close_board(request):
    try:
        return _ok(_board_api.close_board(_body(request)))
    except (ValueError, KeyError) as e:
        return _err(e)


@csrf_exempt
@require_http_methods(['POST'])
def add_task(request):
    try:
        return _ok(_board_api.add_task(_body(request)))
    except (ValueError, KeyError) as e:
        return _err(e)


@csrf_exempt
@require_http_methods(['POST'])
def update_task_status(request):
    try:
        return _ok(_board_api.update_task_status(_body(request)))
    except (ValueError, KeyError) as e:
        return _err(e)


@csrf_exempt
@require_http_methods(['POST'])
def list_boards(request):
    try:
        return _ok(_board_api.list_boards(_body(request)))
    except (ValueError, KeyError) as e:
        return _err(e)


@csrf_exempt
@require_http_methods(['POST'])
def export_board(request):
    try:
        return _ok(_board_api.export_board(_body(request)))
    except (ValueError, KeyError) as e:
        return _err(e)
