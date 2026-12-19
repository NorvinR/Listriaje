"""Consulta del diccionario inglés→español copiado de Listraductor.

El archivo `django/data/dict.db` es una copia de `listraductor/data/dict.db`.
Los datos vienen de Wiktionary (vía Wiktextract/Kaikki) y están bajo CC BY-SA 4.0.
Se abre siempre en solo lectura.

Se puede apuntar a otro archivo con la variable de entorno `LISTRADUCTOR_DB`
o con el ajuste `LISTRADUCTOR_DB` de Django.
"""

import os
import re
import sqlite3
import unicodedata
from pathlib import Path

from django.conf import settings

POS_RANK = {
    "noun": 1, "proper noun": 2, "verb": 3, "adjective": 4, "adverb": 5,
    "pronoun": 6, "preposition": 7, "conjunction": 8, "interjection": 9,
    "determiner": 10, "numeral": 11,
}
ACCENT_RANK = {"US": 0, "UK": 1}

APOSTROPHES = "\u2018\u2019\u201B\u2032\u0060\u00B4"
EDGE_JUNK = re.compile(r"^[^\w]+|[^\w]+$", re.UNICODE)

# «simple past of go», «first-person singular simple past indicative of be»,
# «plural of woman», «past participle of sing», etc.
_FORM_CORE = (
    r"simple past(?: and past participle)?|past participle|present participle(?: and gerund)?|"
    r"gerund|third-person singular(?: simple present)?|plural"
)
_FORM_PREFIX = r"(?:[a-z' -]*?\b)?"
_FORM_SUFFIX = r"(?:\s+[a-z]+)*?\s+of\s+(.+?)\.?$"
# Formas flexivas «fuertes» (conjugación/plural): indican que la palabra es forma de otra.
STRONG_FORM_RE = re.compile(
    r"^" + _FORM_PREFIX + r"(?:" + _FORM_CORE + r")" + _FORM_SUFFIX, re.IGNORECASE
)
# Cualquier flexión (incluye comparativo/superlativo) para seguir redirecciones.
INFLECTION_RE = re.compile(
    r"^" + _FORM_PREFIX + r"(?:" + _FORM_CORE + r"|comparative(?: degree)?|superlative(?: degree)?)"
    + _FORM_SUFFIX, re.IGNORECASE
)
# «Alternative form of …», «Synonym of …», «Misspelling of …», etc.
OTHER_REDIRECT_RE = re.compile(
    r"^(?:alternative form|alternative spelling|synonym|misspelling|obsolete form|archaic form)"
    r"\s+of\s+(.+?)\.?$",
    re.IGNORECASE,
)

MAX_PHONETIC = 120
MAX_TRANSLATION = 400
MAX_DEFINITION = 500
MAX_OPTIONS = 10  # traducciones candidatas que se ofrecen para elegir


def dict_path():
    override = os.environ.get("LISTRADUCTOR_DB") or getattr(settings, "LISTRADUCTOR_DB", None)
    if override:
        return Path(override)
    return Path(settings.BASE_DIR) / "data" / "dict.db"


# --------------------------------------------------------------------------
# Normalización (la misma que usa Listraductor para lemma_norm)
# --------------------------------------------------------------------------

def clean(text):
    text = unicodedata.normalize("NFKC", str(text or ""))
    for ch in APOSTROPHES:
        text = text.replace(ch, "'")
    text = re.sub(r"\s+", " ", text).strip().lower()
    return EDGE_JUNK.sub("", text)


def fold_diacritics(text):
    decomposed = unicodedata.normalize("NFD", text)
    return unicodedata.normalize("NFC", "".join(c for c in decomposed if unicodedata.category(c) != "Mn"))


def normalize(text):
    return fold_diacritics(clean(text))


def _clip(text, limit):
    text = re.sub(r"\s+", " ", str(text or "")).strip()
    if len(text) <= limit:
        return text
    return text[: limit - 1].rstrip() + "…"


# --------------------------------------------------------------------------
# Consultas
# --------------------------------------------------------------------------

def _connect():
    path = dict_path()
    try:
        if not path.exists():
            return None
        con = sqlite3.connect(f"{path.resolve().as_uri()}?mode=ro", uri=True)
        con.row_factory = sqlite3.Row
        return con
    except (sqlite3.Error, OSError, ValueError):
        return None


def _pos_rank(pos):
    return POS_RANK.get(str(pos or "").strip().lower(), 12)


def _entries(cur, norm):
    rows = cur.execute(
        """SELECT e.id, e.lemma, e.pos,
                  (NOT EXISTS (SELECT 1 FROM translations t WHERE t.entry_id = e.id)) AS no_trans
           FROM entries e WHERE e.lemma_norm = ?""",
        (norm,),
    ).fetchall()
    return sorted(rows, key=lambda r: (r["no_trans"], _pos_rank(r["pos"]), r["id"]))


def _glosses(cur, entry_id, limit=2):
    rows = cur.execute(
        "SELECT gloss FROM senses WHERE entry_id = ? ORDER BY sense_no, id LIMIT ?",
        (entry_id, limit),
    ).fetchall()
    return [r["gloss"] for r in rows if r["gloss"]]


def _translations(cur, entry_id, limit=4):
    rows = cur.execute(
        "SELECT word FROM translations WHERE entry_id = ? "
        "ORDER BY (sense_no IS NULL), sense_no, id",
        (entry_id,),
    ).fetchall()
    out = []
    for r in rows:
        word = str(r["word"] or "").strip()
        if word and word not in out:
            out.append(word)
        if len(out) >= limit:
            break
    return out


def _pronunciations(cur, entry_id):
    rows = cur.execute(
        "SELECT ipa, accent FROM pronunciations WHERE entry_id = ? ORDER BY id",
        (entry_id,),
    ).fetchall()
    return [(str(r["ipa"]).strip(), str(r["accent"] or "").strip().upper()) for r in rows if r["ipa"]]


def _best_ipa(cur, entry_id):
    prons = _pronunciations(cur, entry_id)
    if not prons:
        return ""
    # Preferir acento US, luego UK, y transcripciones fonémicas (/…/) sobre fonéticas ([…]).
    prons.sort(key=lambda p: (ACCENT_RANK.get(p[1], 2), 0 if p[0].startswith("/") else 1))
    return prons[0][0]


def _first_gloss(cur, entry_id):
    glosses = _glosses(cur, entry_id, 1)
    return glosses[0].strip() if glosses else ""


def _clean_target(raw):
    target = re.split(r"\s+and\s+|,", raw, maxsplit=1)[0]
    return normalize(target)


def _target_from_gloss(gloss, strong_only=False):
    gloss = str(gloss or "").strip()
    m = STRONG_FORM_RE.match(gloss)
    if m:
        return _clean_target(m.group(1))
    if strong_only:
        return ""
    m = INFLECTION_RE.match(gloss) or OTHER_REDIRECT_RE.match(gloss)
    if not m:
        return ""
    return _clean_target(m.group(1))


def _best_base_target(cur, targets):
    """Entre las entradas de un lema base, la que tenga más traducciones (y acepciones)."""
    stats = []
    for e in targets:
        ntr = cur.execute("SELECT COUNT(*) FROM translations WHERE entry_id = ?", (e["id"],)).fetchone()[0]
        ns = cur.execute("SELECT COUNT(*) FROM senses WHERE entry_id = ?", (e["id"],)).fetchone()[0]
        stats.append((e, ntr, ns))
    best = max(ntr for _e, ntr, _ns in stats)
    if best > 0:
        pool = [s for s in stats if s[1] == best]
        pool.sort(key=lambda s: (-s[2], _pos_rank(s[0]["pos"]), s[0]["id"]))
        return pool[0][0]
    return sorted(targets, key=lambda r: (_pos_rank(r["pos"]), r["id"]))[0]


def _follow_redirects(cur, entry, depth=0):
    """Sigue «simple past of go» / «plural of woman» / «Alternative form of …» hasta la base."""
    if depth >= 2:
        return entry
    target_norm = _target_from_gloss(_first_gloss(cur, entry["id"]))
    if not target_norm or target_norm == normalize(entry["lemma"]):
        return entry
    targets = _entries(cur, target_norm)
    if not targets:
        return entry
    return _follow_redirects(cur, _best_base_target(cur, targets), depth + 1)


def _base_has_translations(cur, entry):
    base = _follow_redirects(cur, entry)
    if base["id"] == entry["id"]:
        return False
    return bool(_translations(cur, base["id"], 1))


def _entry_via_forms(cur, norm):
    rows = cur.execute(
        """SELECT e.id, e.lemma, e.pos
           FROM forms f JOIN entries e ON e.id = f.entry_id
           WHERE f.form_norm = ?
           ORDER BY LENGTH(e.lemma), f.id LIMIT 10""",
        (norm,),
    ).fetchall()
    if not rows:
        return None
    return sorted(rows, key=lambda r: (_pos_rank(r["pos"]), r["id"]))[0]


def _ipa_for_token(cur, token):
    entries = _entries(cur, token)
    if entries:
        for e in sorted(entries, key=lambda r: (_pos_rank(r["pos"]), r["id"])):
            ipa = _best_ipa(cur, e["id"])
            if ipa:
                return ipa
        base = _follow_redirects(cur, _pick_primary(cur, entries))
        ipa = _best_ipa(cur, base["id"])
        if ipa:
            return ipa
    via_form = _entry_via_forms(cur, token)
    if via_form is not None:
        return _best_ipa(cur, via_form["id"])
    if "-" in token:
        parts = [_ipa_for_token(cur, p) for p in token.split("-") if p]
        if parts and all(parts):
            return "-".join(parts)
    return ""


def _token_info(cur, token):
    """(ipa, [traducciones], [definiciones]) de una palabra suelta."""
    entries = _entries(cur, token)
    if entries:
        primary = _pick_primary(cur, entries)
        base = _follow_redirects(cur, primary)
        ipa = _best_ipa(cur, primary["id"]) or _best_ipa(cur, base["id"])
        tr = _translations(cur, primary["id"], 2) or _translations(cur, base["id"], 2)
        gl = _glosses(cur, base["id"], 1) or _glosses(cur, primary["id"], 1)
        return ipa, tr, gl
    via_form = _entry_via_forms(cur, token)
    if via_form is not None:
        base = _follow_redirects(cur, via_form)
        ipa = _best_ipa(cur, via_form["id"]) or _best_ipa(cur, base["id"])
        tr = _translations(cur, via_form["id"], 2) or _translations(cur, base["id"], 2)
        gl = _glosses(cur, base["id"], 1) or _glosses(cur, via_form["id"], 1)
        return ipa, tr, gl
    return "", [], []


def _split_words(norm):
    return [w for w in re.split(r"\s+", norm) if w]


def _phrase_fallback(cur, norm):
    """Compone IPA, traducción y definición palabra a palabra."""
    words = _split_words(norm)
    if len(words) < 2 and "-" not in norm:
        return None
    infos = [(w, _token_info(cur, w)) for w in words]
    ipas = []
    for w, (ipa, _tr, _gl) in infos:
        if not ipa and "-" in w:
            ipa = _ipa_for_token(cur, w)
        if ipa:
            ipas.append(ipa)
    tr_parts = [f"{w}: {', '.join(tr)}" for w, (_ipa, tr, _gl) in infos if tr]
    def_parts = [f"{w}: {_clip(gl[0], 70)}" for w, (_ipa, _tr, gl) in infos if gl]
    phonetic = " ".join(ipas)
    translation = "; ".join(tr_parts[:6])
    definition = "; ".join(def_parts[:3])
    if not (phonetic or translation or definition):
        return None
    return {
        "matched": "phrase",
        "phonetic": phonetic,
        "translation": translation,
        "translations": [],
        "definition": definition,
    }


def _is_redirect_entry(cur, entry_id):
    return bool(_target_from_gloss(_first_gloss(cur, entry_id)))


def _pick_primary(cur, entries):
    """Elige la entrada principal de una palabra.

    - Normalmente gana la entrada con más traducciones (y acepciones).
    - Si esa entrada no tiene IPA y hay una flexión con IPA cuyo lema base tiene
      traducciones, gana la flexión (women → plural of woman; ate → simple past of eat).
    - Si ninguna entrada tiene traducciones, se prefiere la flexión real cuyo lema base
      tiene traducciones (was → be, got → get, sung → sing) antes que entradas oscuras
      como «Alternative form of …».
    """
    stats = []
    for e in entries:
        ntr = cur.execute("SELECT COUNT(*) FROM translations WHERE entry_id = ?", (e["id"],)).fetchone()[0]
        ns = cur.execute("SELECT COUNT(*) FROM senses WHERE entry_id = ?", (e["id"],)).fetchone()[0]
        stats.append({"e": e, "ntr": ntr, "ns": ns, "ipa": _best_ipa(cur, e["id"])})

    best_tr = max(s["ntr"] for s in stats)
    if best_tr > 0:
        pool = [s for s in stats if s["ntr"] == best_tr]
        pool.sort(key=lambda s: (-s["ns"], _pos_rank(s["e"]["pos"]), s["e"]["id"]))
        chosen = pool[0]
        if not chosen["ipa"]:
            alternatives = [
                s for s in stats
                if s["ipa"] and _target_from_gloss(_first_gloss(cur, s["e"]["id"]), strong_only=True)
                and _base_has_translations(cur, s["e"])
            ]
            if alternatives:
                alternatives.sort(key=lambda s: (_pos_rank(s["e"]["pos"]), s["e"]["id"]))
                return alternatives[0]["e"]
        return chosen["e"]

    strong = [
        s for s in stats
        if s["ipa"] and _target_from_gloss(_first_gloss(cur, s["e"]["id"]), strong_only=True)
        and _base_has_translations(cur, s["e"])
    ]
    if strong:
        strong.sort(key=lambda s: (_pos_rank(s["e"]["pos"]), s["e"]["id"]))
        return strong[0]["e"]

    inflect = [s for s in stats if _is_redirect_entry(cur, s["e"]["id"])]
    pool = inflect or stats
    pool.sort(key=lambda s: (_pos_rank(s["e"]["pos"]), s["e"]["id"]))
    return pool[0]["e"]


def _lookup_exact(cur, norm):
    entries = _entries(cur, norm)
    if not entries:
        return None
    primary = _pick_primary(cur, entries)
    primary_tr = _translations(cur, primary["id"], MAX_OPTIONS)
    # Solo se sigue la redirección («simple past of go», «Alternative form of…») si la
    # entrada principal no tiene traducción propia; así «went» → go, pero «better» se queda.
    base = primary if primary_tr else _follow_redirects(cur, primary)
    redirected = base["id"] != primary["id"]

    phonetic = _best_ipa(cur, primary["id"])
    if not phonetic:
        # Préstamo de IPA de otra entrada de la misma palabra (p. ej. women ↔ plural of woman).
        for other in sorted(entries, key=lambda r: (_pos_rank(r["pos"]), r["id"])):
            if other["id"] == primary["id"]:
                continue
            phonetic = _best_ipa(cur, other["id"])
            if phonetic:
                break
    if not phonetic and redirected:
        phonetic = _best_ipa(cur, base["id"])

    options = list(primary_tr)
    if not options and redirected:
        options = _translations(cur, base["id"], MAX_OPTIONS)
    if not options:
        for other in sorted(entries, key=lambda r: (_pos_rank(r["pos"]), r["id"])):
            if other["id"] == primary["id"]:
                continue
            tr = _translations(cur, other["id"], MAX_OPTIONS)
            if tr:
                options = tr
                break

    glosses = _glosses(cur, base["id"], 2)
    if not glosses or (redirected and not glosses[0]):
        glosses = _glosses(cur, primary["id"], 2)
    definition = " ".join(g.strip() for g in glosses if g and g.strip())

    translations = options
    translation = ", ".join(options[:4]) if options else ""

    # Si a la entrada exacta le falta IPA o traducción (típico en frases hechas),
    # se completa palabra a palabra.
    if not phonetic or not translation:
        fb = _phrase_fallback(cur, norm)
        if fb:
            if not phonetic:
                phonetic = fb["phonetic"]
            if not translation:
                translation = fb["translation"]
                translations = []
            if not definition:
                definition = fb["definition"]

    return {
        "matched": "exact",
        "phonetic": phonetic,
        "translation": translation,
        "translations": translations,
        "definition": definition,
    }


def _lookup_with(cur, norm):
    exact = _lookup_exact(cur, norm)
    if exact:
        return exact

    # Flexiones: "taken" → take (si no hay entrada exacta para "taken")
    via_form = _entry_via_forms(cur, norm)
    if via_form is not None:
        base = _follow_redirects(cur, via_form)
        tr = _translations(cur, via_form["id"], MAX_OPTIONS) or _translations(cur, base["id"], MAX_OPTIONS)
        gl = _glosses(cur, base["id"], 2) or _glosses(cur, via_form["id"], 2)
        return {
            "matched": "form",
            "phonetic": _best_ipa(cur, via_form["id"]) or _best_ipa(cur, base["id"]),
            "translation": ", ".join(tr[:4]),
            "translations": tr,
            "definition": " ".join(g.strip() for g in gl if g and g.strip()),
        }

    return _phrase_fallback(cur, norm)


def lookup(query):
    """Busca una palabra o frase y devuelve phonetic / definition / translation(es)."""
    original = re.sub(r"\s+", " ", str(query or "")).strip()
    result = {
        "found": False, "query": original, "matched": "none",
        "phonetic": "", "definition": "", "translation": "", "translations": [],
    }
    norm = normalize(query)
    if not norm or len(norm) > 120:
        return result

    con = _connect()
    if con is None:
        return result
    try:
        data = _lookup_with(con.cursor(), norm)
    except sqlite3.Error:
        data = None
    finally:
        con.close()

    if not data:
        return result

    raw_options = data.get("translations") or []
    options, seen = [], set()
    for item in raw_options:
        text = _clip(item, 200)
        if text and text not in seen:
            seen.add(text)
            options.append(text)
        if len(options) >= MAX_OPTIONS:
            break

    result.update({
        "matched": data.get("matched", "none"),
        "phonetic": _clip(data.get("phonetic", ""), MAX_PHONETIC),
        "translation": _clip(data.get("translation", ""), MAX_TRANSLATION),
        "translations": options,
        "definition": _clip(data.get("definition", ""), MAX_DEFINITION),
    })
    result["found"] = bool(
        result["phonetic"] or result["translation"] or result["definition"] or result["translations"]
    )
    return result
