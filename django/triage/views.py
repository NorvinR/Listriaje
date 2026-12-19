"""Vistas de Listriaje: la página y la API de estado."""

import json

from django.http import JsonResponse
from django.shortcuts import render
from django.views.decorators.csrf import ensure_csrf_cookie
from django.views.decorators.http import require_GET, require_http_methods

from . import dictionary
from . import state as state_service


@ensure_csrf_cookie
def index(request):
    """Sirve la app (plantilla única). Deja la cookie csrftoken para el JS."""
    return render(request, "triage/index.html")


@require_http_methods(["GET", "POST"])
def state_view(request):
    """GET: devuelve el estado completo. POST: valida y guarda el estado completo."""
    if request.method == "GET":
        state_service.ensure_seeded()
        return JsonResponse(state_service.serialize_state())

    try:
        payload = json.loads(request.body.decode("utf-8") or "null")
    except (ValueError, UnicodeDecodeError):
        return JsonResponse({"error": "JSON inválido"}, status=400)

    try:
        saved = state_service.save_state(payload)
    except state_service.StaleState as exc:
        return JsonResponse({"error": "stale", "state": exc.state}, status=409)
    except state_service.StateError as exc:
        return JsonResponse({"error": str(exc)}, status=400)

    return JsonResponse(saved)


@require_GET
def lookup_view(request):
    """GET /api/lookup/?q=word → traducción, definición en inglés e IPA."""
    query = request.GET.get("q", "")
    if len(query) > 120:
        return JsonResponse({"error": "q: demasiado largo (máx. 120)"}, status=400)
    return JsonResponse(dictionary.lookup(query))
