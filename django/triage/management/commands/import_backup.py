"""Importa una copia JSON de Listriaje (triaje-copia.json) a la base de datos."""

import json
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError

from triage import state as state_service


class Command(BaseCommand):
    help = "Importa una copia de Listriaje (triaje-copia.json) a SQLite."

    def add_arguments(self, parser):
        parser.add_argument("path", help="Ruta del archivo triaje-copia.json")

    def handle(self, *args, **options):
        path = Path(options["path"])
        if not path.exists():
            raise CommandError(f"No existe el archivo: {path}")
        try:
            raw = json.loads(path.read_text(encoding="utf-8"))
        except (ValueError, UnicodeDecodeError) as exc:
            raise CommandError(f"JSON inválido: {exc}")

        payload = raw.get("state") if isinstance(raw, dict) and isinstance(raw.get("state"), dict) else raw
        if not isinstance(payload, dict) or not isinstance(payload.get("cards"), list):
            raise CommandError("El archivo no tiene el formato de copia de Listriaje.")

        try:
            saved = state_service.save_state(state_service.normalize_backup(payload))
        except state_service.StateError as exc:
            raise CommandError(f"No se pudo importar: {exc}")

        self.stdout.write(self.style.SUCCESS(
            "Importado: {cards} tarjetas, {points} puntos de grammar, {errors} errores.".format(
                cards=len(saved["cards"]),
                points=len(saved["grammar"]["points"]),
                errors=len(saved["grammar"]["errors"]),
            )
        ))
