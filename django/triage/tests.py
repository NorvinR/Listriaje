import json
import sqlite3
import tempfile
from datetime import date, timedelta
from pathlib import Path

from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import Client, TestCase, override_settings

from . import dictionary
from . import state as state_service
from .models import Card, GrammarError, GrammarPoint, Prefs


class StateApiTests(TestCase):
    def setUp(self):
        self.client = Client()

    def get_state(self):
        resp = self.client.get("/api/state/")
        self.assertEqual(resp.status_code, 200)
        return resp.json()

    def post_state(self, payload):
        return self.client.post("/api/state/", data=json.dumps(payload), content_type="application/json")

    def wrap(self, state, **overrides):
        payload = {"rev": state["rev"], "prefs": state["prefs"], "cards": state["cards"], "grammar": state["grammar"]}
        payload.update(overrides)
        return payload

    def test_index_ok(self):
        resp = self.client.get("/")
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "Listriaje")

    def test_first_get_seeds_examples(self):
        s = self.get_state()
        self.assertEqual(s["rev"], 0)
        self.assertEqual(
            s["prefs"],
            {"book": "SB", "file": "4", "lesson": "A", "origin": "R", "view": "vocab", "intro": True},
        )
        self.assertEqual(
            [c["word"] for c in s["cards"]],
            ["nowhere in sight", "long-term parking lot", "understanding (staff)"],
        )
        self.assertEqual(len(s["grammar"]["points"]), 1)
        self.assertEqual(len(s["grammar"]["errors"]), 1)
        self.assertEqual(Prefs.objects.count(), 1)

    def test_second_get_does_not_reseed(self):
        self.get_state()
        Card.objects.all().delete()
        s = self.get_state()
        self.assertEqual(s["cards"], [])

    def test_post_updates_and_bumps_rev(self):
        s = self.get_state()
        s["cards"].append({
            "id": "c-new", "book": "WB", "file": "4", "lesson": "B", "word": "aisle seat",
            "origin": "VB", "pile": "inbox", "sentence": "", "meaning": "", "created": 123,
        })
        s["prefs"]["file"] = "5"
        resp = self.post_state(self.wrap(s))
        self.assertEqual(resp.status_code, 200)
        out = resp.json()
        self.assertEqual(out["rev"], 1)
        self.assertEqual(out["prefs"]["file"], "5")
        s2 = self.get_state()
        self.assertEqual(len(s2["cards"]), 4)
        self.assertIn("c-new", [c["id"] for c in s2["cards"]])
        card = Card.objects.get(pk="c-new")
        self.assertEqual((card.book, card.file, card.lesson, card.word), ("WB", 4, "B", "aisle seat"))

    def test_card_dictionary_fields_roundtrip(self):
        s = self.get_state()
        card = next(c for c in s["cards"] if c["word"] == "nowhere in sight")
        card.update({
            "translation": "en ningún lado",
            "translationOptions": ["en ningún lado", "en ninguna parte", "pasar por"],
            "translationSelected": ["en ningún lado", "pasar por"],
            "translationCustom": ["pasar por"],
            "definition": "In no place.",
            "phonetic": "/ˈnoʊ.(h)wɛɹ/",
        })
        resp = self.post_state(self.wrap(s))
        self.assertEqual(resp.status_code, 200)
        db_card = Card.objects.get(pk=card["id"])
        self.assertEqual(db_card.translation, "en ningún lado")
        self.assertEqual(db_card.translation_options, ["en ningún lado", "en ninguna parte", "pasar por"])
        self.assertEqual(db_card.translation_selected, ["en ningún lado", "pasar por"])
        self.assertEqual(db_card.translation_custom, ["pasar por"])
        self.assertEqual(db_card.definition, "In no place.")
        self.assertEqual(db_card.phonetic, "/ˈnoʊ.(h)wɛɹ/")
        s2 = self.get_state()
        c2 = next(c for c in s2["cards"] if c["id"] == card["id"])
        self.assertEqual((c2["translation"], c2["definition"], c2["phonetic"]),
                         ("en ningún lado", "In no place.", "/ˈnoʊ.(h)wɛɹ/"))
        self.assertEqual(c2["translationOptions"], ["en ningún lado", "en ninguna parte", "pasar por"])
        self.assertEqual(c2["translationSelected"], ["en ningún lado", "pasar por"])
        self.assertEqual(c2["translationCustom"], ["pasar por"])

    def test_translation_options_must_be_lists_of_text(self):
        s = self.get_state()
        bad = json.loads(json.dumps(s))
        bad["cards"][0]["translationOptions"] = "no es una lista"
        self.assertEqual(self.post_state(self.wrap(bad)).status_code, 400)
        bad = json.loads(json.dumps(s))
        bad["cards"][0]["translationSelected"] = [1, 2]
        self.assertEqual(self.post_state(self.wrap(bad)).status_code, 400)
        bad = json.loads(json.dumps(s))
        bad["cards"][0]["translationCustom"] = ["x" * 201]
        self.assertEqual(self.post_state(self.wrap(bad)).status_code, 400)

    def test_post_deletes_removed_items(self):
        s = self.get_state()
        s["cards"] = s["cards"][:1]
        s["grammar"]["points"] = []
        s["grammar"]["errors"] = []
        resp = self.post_state(self.wrap(s))
        self.assertEqual(resp.status_code, 200)
        s2 = self.get_state()
        self.assertEqual(len(s2["cards"]), 1)
        self.assertEqual(s2["grammar"], {"points": [], "errors": []})
        self.assertEqual(Card.objects.count(), 1)
        self.assertEqual(GrammarPoint.objects.count(), 0)
        self.assertEqual(GrammarError.objects.count(), 0)

    def test_error_due_and_last_review_roundtrip(self):
        s = self.get_state()
        err = s["grammar"]["errors"][0]
        err["step"] = 2
        err["due"] = 1790000000000
        err["lastReview"] = 1790000000000
        err["reviews"] = 3
        err["misses"] = 1
        resp = self.post_state(self.wrap(s))
        self.assertEqual(resp.status_code, 200)
        db_err = GrammarError.objects.get(pk=err["id"])
        self.assertEqual(db_err.step, 2)
        self.assertEqual(db_err.due, state_service.ms_to_date(1790000000000))
        self.assertEqual(db_err.reviews, 3)
        self.assertEqual(db_err.misses, 1)
        s2 = self.get_state()
        err2 = s2["grammar"]["errors"][0]
        self.assertEqual(err2["due"], state_service.date_to_ms(db_err.due))
        self.assertAlmostEqual(err2["lastReview"], 1790000000000, delta=2)

    def test_invalid_payload_rejected_atomically(self):
        s = self.get_state()
        bad = json.loads(json.dumps(s))
        bad["cards"][0]["file"] = "99"
        resp = self.post_state(self.wrap(bad))
        self.assertEqual(resp.status_code, 400)
        self.assertIn("error", resp.json())
        s2 = self.get_state()
        self.assertEqual(s2["rev"], 0)
        self.assertEqual(len(s2["cards"]), 3)

    def test_unknown_choice_rejected(self):
        s = self.get_state()
        bad = json.loads(json.dumps(s))
        bad["cards"][0]["pile"] = "archived"
        self.assertEqual(self.post_state(self.wrap(bad)).status_code, 400)

    def test_empty_word_rejected(self):
        s = self.get_state()
        bad = json.loads(json.dumps(s))
        bad["cards"][0]["word"] = "   "
        self.assertEqual(self.post_state(self.wrap(bad)).status_code, 400)

    def test_duplicate_ids_rejected(self):
        s = self.get_state()
        bad = json.loads(json.dumps(s))
        bad["cards"].append(dict(bad["cards"][0]))
        self.assertEqual(self.post_state(self.wrap(bad)).status_code, 400)

    def test_stale_rev_conflict(self):
        s = self.get_state()
        first = self.post_state(self.wrap(s))
        self.assertEqual(first.status_code, 200)
        stale = self.post_state(self.wrap(s))  # sigue mandando rev 0
        self.assertEqual(stale.status_code, 409)
        body = stale.json()
        self.assertEqual(body["error"], "stale")
        self.assertEqual(body["state"]["rev"], 1)

    def test_garbage_json(self):
        resp = self.client.post("/api/state/", data="not json", content_type="application/json")
        self.assertEqual(resp.status_code, 400)

    def test_missing_grammar_rejected(self):
        s = self.get_state()
        payload = self.wrap(s)
        del payload["grammar"]
        self.assertEqual(self.post_state(payload).status_code, 400)

    def test_csrf_enforced_on_post(self):
        client = Client(enforce_csrf_checks=True)
        self.assertEqual(client.get("/").status_code, 200)  # la página deja la cookie csrftoken
        s = client.get("/api/state/").json()
        payload = {"rev": s["rev"], "prefs": s["prefs"], "cards": s["cards"], "grammar": s["grammar"]}
        resp = client.post("/api/state/", data=json.dumps(payload), content_type="application/json")
        self.assertEqual(resp.status_code, 403)
        token = client.cookies["csrftoken"].value
        resp = client.post(
            "/api/state/", data=json.dumps(payload), content_type="application/json",
            HTTP_X_CSRFTOKEN=token,
        )
        self.assertEqual(resp.status_code, 200)


class ImportBackupCommandTests(TestCase):
    def test_import_old_copy(self):
        self.client.get("/api/state/")  # siembra los ejemplos
        payload = {
            "app": "triaje-vocab", "version": 1,
            "state": {
                "book": "SB", "file": "7", "lesson": "B", "origin": "L", "intro": False, "view": "grammar",
                "cards": [
                    {"id": "c1", "word": "legacy word", "origin": "L", "pile": "active",
                     "sentence": "s", "meaning": "m", "created": 5},
                ],
                "grammar": {
                    "points": [{"id": "p1", "lesson": "C", "name": "Passive voice", "status": "producido"}],
                    "errors": [{"id": "e1", "wrong": "w", "right": "r"}],
                },
            },
        }
        with tempfile.TemporaryDirectory() as tmp:
            f = Path(tmp) / "triaje-copia.json"
            f.write_text(json.dumps(payload), encoding="utf-8")
            call_command("import_backup", str(f))

        s = self.client.get("/api/state/").json()
        self.assertEqual(
            s["prefs"],
            {"book": "SB", "file": "7", "lesson": "B", "origin": "L", "view": "grammar", "intro": False},
        )
        self.assertEqual(len(s["cards"]), 1)
        c = s["cards"][0]
        self.assertEqual((c["id"], c["book"], c["file"], c["lesson"], c["pile"]), ("c1", "SB", "4", "A", "active"))
        p = s["grammar"]["points"][0]
        self.assertEqual((p["id"], p["book"], p["file"], p["lesson"], p["status"]), ("p1", "SB", "4", "C", "producido"))
        e = s["grammar"]["errors"][0]
        self.assertEqual((e["id"], e["book"], e["file"], e["lesson"], e["step"], e["why"]), ("e1", "SB", "4", "A", 0, ""))
        tomorrow = state_service.date_to_ms(date.today() + timedelta(days=1))
        self.assertEqual(e["due"], tomorrow)

    def test_invalid_file_raises(self):
        with tempfile.TemporaryDirectory() as tmp:
            f = Path(tmp) / "bad.json"
            f.write_text("{}", encoding="utf-8")
            with self.assertRaises(CommandError):
                call_command("import_backup", str(f))

    def test_missing_file_raises(self):
        with self.assertRaises(CommandError):
            call_command("import_backup", "no-existe.json")


def _make_test_dict(path):
    """Diccionario diminuto con el esquema de Listraductor para probar las consultas."""
    con = sqlite3.connect(path)
    cur = con.cursor()
    cur.executescript(
        """
        CREATE TABLE entries (id INTEGER PRIMARY KEY, lemma TEXT NOT NULL, lemma_norm TEXT NOT NULL,
                              pos TEXT NOT NULL, source_url TEXT NOT NULL DEFAULT '');
        CREATE TABLE senses (id INTEGER PRIMARY KEY, entry_id INTEGER NOT NULL, sense_no INTEGER NOT NULL,
                             gloss TEXT NOT NULL, tags TEXT NOT NULL DEFAULT '[]');
        CREATE TABLE pronunciations (id INTEGER PRIMARY KEY, entry_id INTEGER NOT NULL, ipa TEXT,
                                     accent TEXT, audio_url TEXT);
        CREATE TABLE forms (id INTEGER PRIMARY KEY, entry_id INTEGER NOT NULL, form TEXT NOT NULL,
                            form_norm TEXT NOT NULL, tags TEXT NOT NULL DEFAULT '[]');
        CREATE TABLE translations (id INTEGER PRIMARY KEY, entry_id INTEGER NOT NULL, word TEXT NOT NULL,
                                   sense_label TEXT, sense_no INTEGER, tags TEXT NOT NULL DEFAULT '[]');
        """
    )
    cur.executemany(
        "INSERT INTO entries (id, lemma, lemma_norm, pos) VALUES (?, ?, ?, ?)",
        [
            (1, "parking", "parking", "verb"),
            (2, "parking", "parking", "noun"),
            (3, "go", "go", "verb"),
            (4, "went", "went", "verb"),
            (5, "take", "take", "verb"),
            (6, "aisle seat", "aisle seat", "noun"),
            (7, "aisle", "aisle", "noun"),
            (8, "seat", "seat", "noun"),
            (9, "nowhere in sight", "nowhere in sight", "adjective"),
            (10, "nowhere to be found", "nowhere to be found", "adjective"),
            (11, "nowhere", "nowhere", "adverb"),
            (12, "in", "in", "preposition"),
            (13, "sight", "sight", "noun"),
        ],
    )
    cur.executemany(
        "INSERT INTO senses (id, entry_id, sense_no, gloss) VALUES (?, ?, ?, ?)",
        [
            (1, 1, 1, "present participle and gerund of park"),
            (2, 2, 1, "Space in which to park a car."),
            (3, 2, 2, "The action of the verb to park."),
            (4, 3, 1, "To move or travel somewhere."),
            (5, 4, 1, "simple past of go"),
            (6, 4, 2, "past participle of go"),
            (7, 5, 1, "To get into one's hands."),
            (8, 6, 1, "A seat beside an aisle."),
            (9, 7, 1, "A narrow passage."),
            (10, 8, 1, "A place to sit."),
            (11, 9, 1, "Alternative form of nowhere to be found."),
            (12, 10, 1, "not present; missing or lost."),
            (13, 11, 1, "In no place."),
            (14, 12, 1, "Contained by."),
            (15, 13, 1, "The sense of seeing."),
        ],
    )
    cur.executemany(
        "INSERT INTO pronunciations (entry_id, ipa, accent) VALUES (?, ?, ?)",
        [
            (2, "/ˈpɑː.kɪŋ/", "UK"), (2, "/ˈpɑɹ.kɪŋ/", "US"),
            (3, "/ɡəʊ/", "UK"), (4, "/wɛnt/", "US"), (5, "/teɪk/", "US"),
            (7, "/aɪl/", "US"), (8, "/siːt/", "US"),
            (11, "/ˈnoʊ.wɛɹ/", "US"), (12, "/ɪn/", "US"), (13, "/saɪt/", "US"),
        ],
    )
    cur.executemany(
        "INSERT INTO translations (entry_id, word) VALUES (?, ?)",
        [
            (2, "aparcamiento"), (2, "estacionamiento"), (2, "aparcamiento"),
            (3, "ir"), (3, "irse"),
            (5, "tomar"), (5, "coger"),
            (7, "pasillo"), (8, "asiento"),
            (11, "en ninguna parte"), (12, "en"), (13, "vista"),
        ],
    )
    cur.executemany(
        "INSERT INTO forms (entry_id, form, form_norm) VALUES (?, ?, ?)",
        [(3, "went", "went"), (5, "taken", "taken")],
    )

    # Casos de flexiones con entradas oscuras que antes ganaban la elección
    cur.executemany(
        "INSERT INTO entries (id, lemma, lemma_norm, pos) VALUES (?, ?, ?, ?)",
        [
            (14, "woman", "woman", "noun"),
            (15, "women", "women", "noun"),
            (16, "women", "women", "noun"),
            (17, "eat", "eat", "verb"),
            (18, "ate", "ate", "suffix"),
            (19, "ate", "ate", "verb"),
            (20, "be", "be", "verb"),
            (21, "was", "was", "verb"),
            (22, "was", "was", "noun"),
            (23, "sing", "sing", "verb"),
            (24, "sung", "sung", "verb"),
            (25, "sung", "sung", "proper noun"),
        ],
    )
    cur.executemany(
        "INSERT INTO senses (id, entry_id, sense_no, gloss) VALUES (?, ?, ?, ?)",
        [
            (16, 14, 1, "An adult female human."),
            (17, 15, 1, "plural of woman"),
            (18, 16, 1, "Clipping of women's team, used in club names."),
            (19, 17, 1, "To ingest."),
            (20, 18, 1, "forms nouns denoting a rank or office"),
            (21, 19, 1, "simple past of eat"),
            (22, 20, 1, "To exist."),
            (23, 21, 1, "first-person singular simple past indicative of be."),
            (24, 22, 1, "Alternative form of wa (Thai unit of length)."),
            (25, 23, 1, "To produce musical sounds."),
            (26, 24, 1, "past participle of sing"),
            (27, 25, 1, "Alternative form of Song (Chinese dynasty)."),
        ],
    )
    cur.executemany(
        "INSERT INTO pronunciations (entry_id, ipa, accent) VALUES (?, ?, ?)",
        [
            (14, "/ˈwʊmən/", "US"), (15, "/ˈwɪmɪn/", "US"),
            (17, "/iːt/", "US"), (19, "/eɪt/", "US"),
            (20, "/biː/", "US"), (21, "/wʌz/", "US"),
            (23, "/sɪŋ/", "US"), (24, "/sʌŋ/", "US"),
        ],
    )
    cur.executemany(
        "INSERT INTO translations (entry_id, word) VALUES (?, ?)",
        [
            (14, "mujer"), (16, "Femenino"), (16, "Femenil"),
            (17, "comer"), (18, "-ato"),
            (20, "ser"), (23, "cantar"),
        ],
    )

    # Frases: con definición pero sin traducción («at the time») y con traducción real («in the end»)
    cur.executemany(
        "INSERT INTO entries (id, lemma, lemma_norm, pos) VALUES (?, ?, ?, ?)",
        [
            (26, "at", "at", "preposition"),
            (27, "the", "the", "determiner"),
            (28, "time", "time", "noun"),
            (29, "at the time", "at the time", "prepositional phrase"),
            (30, "in the end", "in the end", "prepositional phrase"),
            (31, "end", "end", "noun"),
        ],
    )
    cur.executemany(
        "INSERT INTO senses (id, entry_id, sense_no, gloss) VALUES (?, ?, ?, ?)",
        [
            (28, 26, 1, "Contained by."),
            (29, 27, 1, "Used before a noun."),
            (30, 28, 1, "The inevitable progression into the future."),
            (31, 29, 1, "At the time referred to (by the present discussion)."),
            (32, 30, 1, "Eventually, finally."),
            (33, 31, 1, "The terminal point of something."),
        ],
    )
    cur.executemany(
        "INSERT INTO pronunciations (entry_id, ipa, accent) VALUES (?, ?, ?)",
        [
            (26, "/æt/", "US"), (27, "/ðə/", "US"), (28, "/taɪm/", "US"), (31, "/ɛnd/", "US"),
        ],
    )
    cur.executemany(
        "INSERT INTO translations (entry_id, word) VALUES (?, ?)",
        [
            (26, "en"), (27, "el"), (28, "tiempo"), (30, "finalmente"), (31, "fin"),
        ],
    )
    con.commit()
    con.close()


class DictionaryLookupTests(TestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.tmpdir = tempfile.TemporaryDirectory()
        cls.db_path = str(Path(cls.tmpdir.name) / "dict.db")
        _make_test_dict(cls.db_path)

    @classmethod
    def tearDownClass(cls):
        cls.tmpdir.cleanup()
        super().tearDownClass()

    def setUp(self):
        self.override = override_settings(LISTRADUCTOR_DB=self.db_path)
        self.override.enable()
        self.addCleanup(self.override.disable)

    def test_exact_word_prefers_us_and_translation(self):
        r = dictionary.lookup("Parking")
        self.assertTrue(r["found"])
        self.assertEqual(r["matched"], "exact")
        self.assertEqual(r["phonetic"], "/ˈpɑɹ.kɪŋ/")
        self.assertEqual(r["definition"], "Space in which to park a car. The action of the verb to park.")
        self.assertEqual(r["translation"], "aparcamiento, estacionamiento")
        self.assertEqual(r["translations"], ["aparcamiento", "estacionamiento"])

    def test_inflected_form_redirects_to_base(self):
        r = dictionary.lookup("went")
        self.assertTrue(r["found"])
        self.assertEqual(r["phonetic"], "/wɛnt/")
        self.assertEqual(r["translation"], "ir, irse")
        self.assertEqual(r["translations"], ["ir", "irse"])
        self.assertIn("To move or travel somewhere.", r["definition"])

    def test_forms_table_fallback(self):
        r = dictionary.lookup("taken")
        self.assertTrue(r["found"])
        self.assertEqual(r["matched"], "form")
        self.assertEqual(r["phonetic"], "/teɪk/")
        self.assertEqual(r["translation"], "tomar, coger")
        self.assertEqual(r["translations"], ["tomar", "coger"])
        self.assertIn("To get into one's hands.", r["definition"])

    def test_plural_prefers_inflection_with_ipa_over_obscure_translated_entry(self):
        # «women»: la entrada con traducción (clipping deportivo) no tiene IPA;
        # debe ganar «plural of woman» (/ˈwɪmɪn/) y usar la traducción de «woman».
        r = dictionary.lookup("women")
        self.assertTrue(r["found"])
        self.assertEqual(r["phonetic"], "/ˈwɪmɪn/")
        self.assertEqual(r["translation"], "mujer")
        self.assertEqual(r["translations"], ["mujer"])
        self.assertEqual(r["definition"], "An adult female human.")

    def test_past_with_person_prefix_redirects_to_base(self):
        # «was»: gloss «first-person singular simple past indicative of be.» → be
        r = dictionary.lookup("was")
        self.assertTrue(r["found"])
        self.assertEqual(r["phonetic"], "/wʌz/")
        self.assertEqual(r["translation"], "ser")
        self.assertEqual(r["definition"], "To exist.")

    def test_inflection_beats_translated_suffix(self):
        # «ate»: el sufijo «-ate» tiene traducción pero no IPA; gana «simple past of eat»
        r = dictionary.lookup("ate")
        self.assertTrue(r["found"])
        self.assertEqual(r["phonetic"], "/eɪt/")
        self.assertEqual(r["translation"], "comer")
        self.assertEqual(r["definition"], "To ingest.")

    def test_inflection_beats_alternative_form_proper_noun(self):
        # «sung»: «past participle of sing» gana a «Alternative form of Song (dinastía)»
        r = dictionary.lookup("sung")
        self.assertTrue(r["found"])
        self.assertEqual(r["phonetic"], "/sʌŋ/")
        self.assertEqual(r["translation"], "cantar")
        self.assertIn("To produce musical sounds.", r["definition"])

    def test_lemma_with_own_ipa_keeps_translated_entry(self):
        # «parking» no debe caer a «present participle and gerund of park»
        r = dictionary.lookup("parking")
        self.assertEqual(r["phonetic"], "/ˈpɑɹ.kɪŋ/")
        self.assertEqual(r["translation"], "aparcamiento, estacionamiento")

    def test_phrase_with_definition_but_no_translation_gets_no_literal_text(self):
        # «aisle seat»: definición propia, pero sin traducción; no se inventa nada literal.
        r = dictionary.lookup("aisle seat")
        self.assertTrue(r["found"])
        self.assertIn("A seat beside an aisle.", r["definition"])
        self.assertEqual(r["phonetic"], "/aɪl/ /siːt/")
        self.assertEqual(r["translation"], "")
        self.assertEqual(r["translations"], [])

    def test_alternative_form_redirects_without_literal_translation(self):
        r = dictionary.lookup("nowhere in sight")
        self.assertTrue(r["found"])
        self.assertIn("not present; missing or lost.", r["definition"])
        self.assertEqual(r["phonetic"], "/ˈnoʊ.wɛɹ/ /ɪn/ /saɪt/")
        self.assertEqual(r["translation"], "")
        self.assertEqual(r["translations"], [])

    def test_phrase_entry_without_translation_keeps_definition_and_ipa_only(self):
        # «at the time»: entrada exacta con definición, sin traducción.
        r = dictionary.lookup("at the time")
        self.assertTrue(r["found"])
        self.assertEqual(r["matched"], "exact")
        self.assertEqual(r["phonetic"], "/æt/ /ðə/ /taɪm/")
        self.assertIn("At the time referred to", r["definition"])
        self.assertEqual(r["translation"], "")
        self.assertEqual(r["translations"], [])

    def test_phrase_entry_with_real_translation_keeps_options(self):
        r = dictionary.lookup("in the end")
        self.assertTrue(r["found"])
        self.assertEqual(r["translation"], "finalmente")
        self.assertEqual(r["translations"], ["finalmente"])
        self.assertEqual(r["phonetic"], "/ɪn/ /ðə/ /ɛnd/")
        self.assertEqual(r["definition"], "Eventually, finally.")

    def test_phrase_without_entry_gets_only_composed_phonetic(self):
        # «in seat» no está en el diccionario: solo IPA compuesta; ni traducción ni definición.
        r = dictionary.lookup("in seat")
        self.assertTrue(r["found"])
        self.assertEqual(r["matched"], "phrase")
        self.assertEqual(r["phonetic"], "/ɪn/ /siːt/")
        self.assertEqual(r["translation"], "")
        self.assertEqual(r["translations"], [])
        self.assertEqual(r["definition"], "")

    def test_accents_and_apostrophes_normalize(self):
        self.assertEqual(dictionary.normalize("  Aisle   SEAT! "), "aisle seat")
        r = dictionary.lookup("  AISLE   seat ")
        self.assertEqual(r["phonetic"], "/aɪl/ /siːt/")
        self.assertEqual(r["translation"], "")

    def test_unknown_word(self):
        r = dictionary.lookup("qwertyx")
        self.assertFalse(r["found"])
        self.assertEqual(r["matched"], "none")
        self.assertEqual((r["phonetic"], r["definition"], r["translation"], r["translations"]), ("", "", "", []))

    def test_empty_query(self):
        r = dictionary.lookup("   ")
        self.assertFalse(r["found"])

    def test_missing_database_is_graceful(self):
        with override_settings(LISTRADUCTOR_DB=str(Path(self.tmpdir.name) / "no-existe.db")):
            r = dictionary.lookup("parking")
        self.assertFalse(r["found"])
        self.assertEqual(r["matched"], "none")

    def test_lookup_api(self):
        client = Client()
        resp = client.get("/api/lookup/", {"q": "parking"})
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertTrue(data["found"])
        self.assertEqual(data["translation"], "aparcamiento, estacionamiento")
        self.assertEqual(data["translations"], ["aparcamiento", "estacionamiento"])
        self.assertEqual(data["phonetic"], "/ˈpɑɹ.kɪŋ/")
        self.assertFalse(client.get("/api/lookup/", {"q": ""}).json()["found"])
        self.assertEqual(client.get("/api/lookup/", {"q": "x" * 121}).status_code, 400)
        self.assertEqual(client.post("/api/lookup/", {"q": "parking"}).status_code, 405)
