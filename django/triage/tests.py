import json
import tempfile
from datetime import date, timedelta
from pathlib import Path

from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import Client, TestCase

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
