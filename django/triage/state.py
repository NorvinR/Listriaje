"""Servicio de estado: serialización, validación y guardado (sync completo).

El frontend mantiene su `state` en memoria con la misma forma que la copia
`.json` de siempre. Aquí se traduce a/desde las tablas de SQLite.
"""

import secrets
from datetime import date, datetime, time, timedelta

from django.db import transaction
from django.utils import timezone

from .models import (
    Book,
    Card,
    GrammarError,
    GrammarPoint,
    GrammarStatus,
    Lesson,
    Origin,
    Pile,
    Prefs,
)

ERR_INTERVALS = [1, 3, 7, 14, 30]
MAX_ITEMS = 5000


class StateError(ValueError):
    """Payload inválido (HTTP 400)."""


class StaleState(Exception):
    """La copia del cliente está desfasada respecto al servidor (HTTP 409)."""

    def __init__(self, state):
        super().__init__("stale")
        self.state = state


# --------------------------------------------------------------------------
# Conversión de fechas: el frontend usa milisegundos (medianoche local)
# --------------------------------------------------------------------------

def date_to_ms(d):
    if not d:
        return 0
    return int(datetime.combine(d, time.min).timestamp() * 1000)


def ms_to_date(ms):
    if not ms:
        return None
    try:
        return datetime.fromtimestamp(int(ms) / 1000).date()
    except (ValueError, OverflowError, OSError):
        return None


def dt_from_ms(ms):
    if not ms:
        return None
    local_tz = datetime.now().astimezone().tzinfo
    return datetime.fromtimestamp(int(ms) / 1000, tz=local_tz)


def dt_to_ms(dt):
    if not dt:
        return 0
    return int(dt.timestamp() * 1000)


def new_id():
    return secrets.token_hex(6)


# --------------------------------------------------------------------------
# Serialización (BD -> JSON que espera el frontend)
# --------------------------------------------------------------------------

def serialize_card(c):
    return {
        "id": c.id,
        "book": c.book,
        "file": str(c.file),
        "lesson": c.lesson,
        "word": c.word,
        "origin": c.origin,
        "pile": c.pile,
        "sentence": c.sentence,
        "meaning": c.meaning,
        "translation": c.translation,
        "translationOptions": c.translation_options,
        "translationSelected": c.translation_selected,
        "translationCustom": c.translation_custom,
        "definition": c.definition,
        "phonetic": c.phonetic,
        "created": c.created,
    }


def serialize_point(p):
    return {
        "id": p.id,
        "book": p.book,
        "file": str(p.file),
        "lesson": p.lesson,
        "name": p.name,
        "status": p.status,
        "created": p.created,
        "updated": p.updated,
    }


def serialize_error(e):
    return {
        "id": e.id,
        "book": e.book,
        "file": str(e.file),
        "lesson": e.lesson,
        "wrong": e.wrong,
        "right": e.right,
        "why": e.why,
        "created": e.created,
        "step": e.step,
        "due": date_to_ms(e.due),
        "reviews": e.reviews,
        "misses": e.misses,
        "lastReview": dt_to_ms(e.last_review),
    }


def serialize_state():
    p = Prefs.load()
    return {
        "rev": p.rev,
        "prefs": {
            "book": p.book,
            "file": str(p.file),
            "lesson": p.lesson,
            "origin": p.origin,
            "view": p.view,
            "intro": p.intro,
        },
        "cards": [serialize_card(c) for c in Card.objects.all()],
        "grammar": {
            "points": [serialize_point(g) for g in GrammarPoint.objects.all()],
            "errors": [serialize_error(e) for e in GrammarError.objects.all()],
        },
    }


# --------------------------------------------------------------------------
# Validación (JSON -> modelos)
# --------------------------------------------------------------------------

def _text(value, field, max_len, required=False):
    if value is None:
        value = ""
    if not isinstance(value, str):
        raise StateError(f"{field}: debe ser texto")
    if len(value) > max_len:
        raise StateError(f"{field}: demasiado largo (máx. {max_len})")
    if required and not value.strip():
        raise StateError(f"{field}: no puede estar vacío")
    return value


def _id(value, field="id"):
    if not isinstance(value, str) or not value.strip():
        raise StateError(f"{field}: inválido")
    if len(value) > 32 or any(ch.isspace() for ch in value):
        raise StateError(f"{field}: inválido")
    return value


def _choice(value, field, valid):
    if value not in valid:
        raise StateError(f"{field}: valor no permitido ({value!r})")
    return value


def _int(value, field, default=0, minv=None, maxv=None):
    if value is None:
        return default
    if isinstance(value, bool):
        raise StateError(f"{field}: debe ser un entero")
    try:
        n = int(value)
    except (TypeError, ValueError):
        raise StateError(f"{field}: debe ser un entero")
    if minv is not None and n < minv:
        raise StateError(f"{field}: fuera de rango")
    if maxv is not None and n > maxv:
        raise StateError(f"{field}: fuera de rango")
    return n


def _file(value):
    n = _int(value, "file", default=None)
    if n is None or not 1 <= n <= 10:
        raise StateError("file: fuera de rango (1–10)")
    return n


def _string_list(value, field, max_items=20, max_len=200):
    if value is None:
        return []
    if not isinstance(value, list):
        raise StateError(f"{field}: debe ser una lista")
    if len(value) > max_items:
        raise StateError(f"{field}: demasiados elementos (máx. {max_items})")
    out = []
    for item in value:
        if not isinstance(item, str):
            raise StateError(f"{field}: cada elemento debe ser texto")
        if len(item) > max_len:
            raise StateError(f"{field}: elemento demasiado largo (máx. {max_len})")
        out.append(item)
    return out


def parse_card(raw):
    if not isinstance(raw, dict):
        raise StateError("tarjeta inválida")
    return Card(
        id=_id(raw.get("id"), "card.id"),
        book=_choice(raw.get("book"), "card.book", Book.values),
        file=_file(raw.get("file")),
        lesson=_choice(raw.get("lesson"), "card.lesson", Lesson.values),
        word=_text(raw.get("word"), "card.word", 500, required=True),
        origin=_choice(raw.get("origin"), "card.origin", Origin.values),
        pile=_choice(raw.get("pile"), "card.pile", Pile.values),
        sentence=_text(raw.get("sentence"), "card.sentence", 20000),
        meaning=_text(raw.get("meaning"), "card.meaning", 500),
        translation=_text(raw.get("translation"), "card.translation", 400),
        translation_options=_string_list(raw.get("translationOptions"), "card.translationOptions"),
        translation_selected=_string_list(raw.get("translationSelected"), "card.translationSelected"),
        translation_custom=_string_list(raw.get("translationCustom"), "card.translationCustom"),
        definition=_text(raw.get("definition"), "card.definition", 20000),
        phonetic=_text(raw.get("phonetic"), "card.phonetic", 120),
        created=_int(raw.get("created"), "card.created", 0, 0),
    )


def parse_point(raw):
    if not isinstance(raw, dict):
        raise StateError("punto de gramática inválido")
    return GrammarPoint(
        id=_id(raw.get("id"), "point.id"),
        book=_choice(raw.get("book"), "point.book", Book.values),
        file=_file(raw.get("file")),
        lesson=_choice(raw.get("lesson"), "point.lesson", Lesson.values),
        name=_text(raw.get("name"), "point.name", 300, required=True),
        status=_choice(raw.get("status"), "point.status", GrammarStatus.values),
        created=_int(raw.get("created"), "point.created", 0, 0),
        updated=_int(raw.get("updated"), "point.updated", 0, 0),
    )


def parse_error(raw):
    if not isinstance(raw, dict):
        raise StateError("error de gramática inválido")
    return GrammarError(
        id=_id(raw.get("id"), "error.id"),
        book=_choice(raw.get("book"), "error.book", Book.values),
        file=_file(raw.get("file")),
        lesson=_choice(raw.get("lesson"), "error.lesson", Lesson.values),
        wrong=_text(raw.get("wrong"), "error.wrong", 20000, required=True),
        right=_text(raw.get("right"), "error.right", 20000, required=True),
        why=_text(raw.get("why"), "error.why", 20000),
        created=_int(raw.get("created"), "error.created", 0, 0),
        step=_int(raw.get("step"), "error.step", 0, 0, len(ERR_INTERVALS) - 1),
        due=ms_to_date(raw.get("due")),
        reviews=_int(raw.get("reviews"), "error.reviews", 0, 0),
        misses=_int(raw.get("misses"), "error.misses", 0, 0),
        last_review=dt_from_ms(raw.get("lastReview")),
    )


def _check_unique(items, label):
    ids = [x.id for x in items]
    if len(ids) != len(set(ids)):
        raise StateError(f"ids duplicados en {label}")


def save_state(payload):
    """Valida y reemplaza todo el estado. Devuelve el estado serializado."""
    if not isinstance(payload, dict):
        raise StateError("payload inválido")

    prefs = Prefs.load()
    raw_rev = payload.get("rev")
    if raw_rev is not None:
        client_rev = _int(raw_rev, "rev", 0, 0)
        if client_rev != prefs.rev:
            raise StaleState(serialize_state())

    raw_prefs = payload.get("prefs")
    if not isinstance(raw_prefs, dict):
        raise StateError("prefs: falta o es inválido")

    book = _choice(raw_prefs.get("book", prefs.book), "prefs.book", Book.values)
    file = _file(raw_prefs.get("file", prefs.file))
    lesson = _choice(raw_prefs.get("lesson", prefs.lesson), "prefs.lesson", Lesson.values)
    origin = _choice(raw_prefs.get("origin", prefs.origin), "prefs.origin", Origin.values)
    view = _choice(raw_prefs.get("view", prefs.view), "prefs.view", Prefs.View.values)
    intro = bool(raw_prefs.get("intro", prefs.intro))

    raw_cards = payload.get("cards")
    raw_grammar = payload.get("grammar")
    if not isinstance(raw_cards, list):
        raise StateError("cards: falta o es inválido")
    if not isinstance(raw_grammar, dict):
        raise StateError("grammar: falta o es inválido")
    raw_points = raw_grammar.get("points")
    raw_errors = raw_grammar.get("errors")
    if not isinstance(raw_points, list) or not isinstance(raw_errors, list):
        raise StateError("grammar.points/errors: faltan o son inválidos")
    if max(len(raw_cards), len(raw_points), len(raw_errors)) > MAX_ITEMS:
        raise StateError("demasiados elementos")

    cards = [parse_card(c) for c in raw_cards]
    points = [parse_point(p) for p in raw_points]
    errors = [parse_error(e) for e in raw_errors]
    _check_unique(cards, "cards")
    _check_unique(points, "points")
    _check_unique(errors, "errors")

    with transaction.atomic():
        prefs = Prefs.load()
        if raw_rev is not None and _int(raw_rev, "rev", 0, 0) != prefs.rev:
            raise StaleState(serialize_state())
        prefs.book = book
        prefs.file = file
        prefs.lesson = lesson
        prefs.origin = origin
        prefs.view = view
        prefs.intro = intro
        prefs.rev += 1
        prefs.save()

        Card.objects.all().delete()
        Card.objects.bulk_create(cards)
        GrammarPoint.objects.all().delete()
        GrammarPoint.objects.bulk_create(points)
        GrammarError.objects.all().delete()
        GrammarError.objects.bulk_create(errors)

    return serialize_state()


# --------------------------------------------------------------------------
# Importación de copias (tolera copias antiguas o incompletas, como el JS)
# --------------------------------------------------------------------------

def _norm_file(value, default=4):
    try:
        n = int(str(value).strip())
    except (TypeError, ValueError):
        return default
    return n if 1 <= n <= 10 else default


def _norm_int(value, default=0):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return default
    return int(value)


def normalize_backup(payload):
    """Convierte una copia (formato triaje-copia.json) en un payload válido para save_state."""
    today = date.today()
    default_due = date_to_ms(today + timedelta(days=ERR_INTERVALS[0]))

    cards = []
    for raw in payload.get("cards") or []:
        if not isinstance(raw, dict):
            continue
        word = raw.get("word")
        if not isinstance(word, str) or not word.strip():
            continue
        cards.append({
            "id": raw.get("id") or new_id(),
            "book": raw.get("book") if raw.get("book") in Book.values else Book.SB,
            "file": _norm_file(raw.get("file")),
            "lesson": raw.get("lesson") if raw.get("lesson") in Lesson.values else Lesson.A,
            "word": word,
            "origin": raw.get("origin") if raw.get("origin") in Origin.values else Origin.R,
            "pile": raw.get("pile") if raw.get("pile") in Pile.values else Pile.INBOX,
            "sentence": raw.get("sentence") if isinstance(raw.get("sentence"), str) else "",
            "meaning": raw.get("meaning") if isinstance(raw.get("meaning"), str) else "",
            "translation": raw.get("translation") if isinstance(raw.get("translation"), str) else "",
            "translationOptions": [x for x in raw.get("translationOptions") or [] if isinstance(x, str)][:20]
                if isinstance(raw.get("translationOptions"), list) else [],
            "translationSelected": [x for x in raw.get("translationSelected") or [] if isinstance(x, str)][:20]
                if isinstance(raw.get("translationSelected"), list) else [],
            "translationCustom": [x for x in raw.get("translationCustom") or [] if isinstance(x, str)][:20]
                if isinstance(raw.get("translationCustom"), list) else [],
            "definition": raw.get("definition") if isinstance(raw.get("definition"), str) else "",
            "phonetic": raw.get("phonetic") if isinstance(raw.get("phonetic"), str) else "",
            "created": _norm_int(raw.get("created"), 0),
        })

    grammar = payload.get("grammar") if isinstance(payload.get("grammar"), dict) else {}

    points = []
    for raw in grammar.get("points") or []:
        if not isinstance(raw, dict):
            continue
        name = raw.get("name")
        if not isinstance(name, str) or not name.strip():
            continue
        created = _norm_int(raw.get("created"), 0)
        points.append({
            "id": raw.get("id") or new_id(),
            "book": raw.get("book") if raw.get("book") in Book.values else Book.SB,
            "file": _norm_file(raw.get("file")),
            "lesson": raw.get("lesson") if raw.get("lesson") in Lesson.values else Lesson.A,
            "name": name,
            "status": raw.get("status") if raw.get("status") in GrammarStatus.values else GrammarStatus.VISTO,
            "created": created,
            "updated": _norm_int(raw.get("updated"), created),
        })

    errors = []
    for raw in grammar.get("errors") or []:
        if not isinstance(raw, dict):
            continue
        wrong, right = raw.get("wrong"), raw.get("right")
        if not isinstance(wrong, str) or not wrong.strip() or not isinstance(right, str) or not right.strip():
            continue
        due = raw.get("due")
        if not isinstance(due, (int, float)) or isinstance(due, bool) or not due:
            due = default_due
        errors.append({
            "id": raw.get("id") or new_id(),
            "book": raw.get("book") if raw.get("book") in Book.values else Book.SB,
            "file": _norm_file(raw.get("file")),
            "lesson": raw.get("lesson") if raw.get("lesson") in Lesson.values else Lesson.A,
            "wrong": wrong,
            "right": right,
            "why": raw.get("why") if isinstance(raw.get("why"), str) else "",
            "created": _norm_int(raw.get("created"), 0),
            "step": _norm_int(raw.get("step"), 0) % len(ERR_INTERVALS),
            "due": int(due),
            "reviews": _norm_int(raw.get("reviews"), 0),
            "misses": _norm_int(raw.get("misses"), 0),
            "lastReview": _norm_int(raw.get("lastReview"), 0),
        })

    prefs = {
        "book": payload.get("book") if payload.get("book") in Book.values else Book.SB,
        "file": str(_norm_file(payload.get("file"))),
        "lesson": payload.get("lesson") if payload.get("lesson") in Lesson.values else Lesson.A,
        "origin": payload.get("origin") if payload.get("origin") in Origin.values else Origin.R,
        "view": payload.get("view") if payload.get("view") in Prefs.View.values else Prefs.View.VOCAB,
        "intro": False,
    }

    return {"prefs": prefs, "cards": cards, "grammar": {"points": points, "errors": errors}}


# --------------------------------------------------------------------------
# Semilla inicial (los mismos ejemplos que trae la versión HTML)
# --------------------------------------------------------------------------

def ensure_seeded():
    """Si no hay nada en la BD, crea las preferencias y los ejemplos del File 4."""
    if Prefs.objects.exists():
        return
    now = int(datetime.now().timestamp() * 1000)
    today = date.today()
    with transaction.atomic():
        Prefs(pk=1, book=Book.SB, file=4, lesson=Lesson.A, origin=Origin.R,
              view=Prefs.View.VOCAB, intro=True, rev=0).save()
        Card.objects.bulk_create([
            Card(id=new_id(), book=Book.SB, file=4, lesson=Lesson.A,
                 word="nowhere in sight", origin=Origin.R, pile=Pile.ACTIVE,
                 sentence="When I got to the check-in desk, they were nowhere in sight.",
                 meaning="en ningún lado / sin rastro", created=now),
            Card(id=new_id(), book=Book.SB, file=4, lesson=Lesson.A,
                 word="long-term parking lot", origin=Origin.R, pile=Pile.PASSIVE,
                 sentence="", meaning="", created=now + 1),
            Card(id=new_id(), book=Book.SB, file=4, lesson=Lesson.A,
                 word="understanding (staff)", origin=Origin.R, pile=Pile.DISCARD,
                 sentence="", meaning="", created=now + 2),
        ])
        GrammarPoint.objects.create(
            id=new_id(), book=Book.SB, file=4, lesson=Lesson.A,
            name="Past perfect continuous (narrative tenses)",
            status=GrammarStatus.PRACTICADO, created=now, updated=now,
        )
        GrammarError.objects.create(
            id=new_id(), book=Book.SB, file=4, lesson=Lesson.A,
            wrong="When I arrived, they already checked in.",
            right="When I arrived, they had already checked in.",
            why="La acción anterior a otra pasada va en past perfect.",
            created=now, step=0, due=today + timedelta(days=ERR_INTERVALS[0]),
            reviews=0, misses=0,
        )
