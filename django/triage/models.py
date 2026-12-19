"""Modelos de Listriaje (versión Django, un solo usuario local)."""

from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models

FILE_VALIDATORS = [MinValueValidator(1), MaxValueValidator(10)]


class Book(models.TextChoices):
    SB = "SB", "Student Book"
    WB = "WB", "Workbook"


class Lesson(models.TextChoices):
    A = "A", "A"
    B = "B", "B"
    C = "C", "C"


class Origin(models.TextChoices):
    VB = "VB", "Vocabulary Bank"
    R = "R", "Reading"
    L = "L", "Listening"


class Pile(models.TextChoices):
    INBOX = "inbox", "Inbox"
    ACTIVE = "active", "① Activo"
    PASSIVE = "passive", "② Pasivo"
    DISCARD = "discard", "③ Descartar"


class GrammarStatus(models.TextChoices):
    VISTO = "visto", "Visto"
    PRACTICADO = "practicado", "Practicado"
    PRODUCIDO = "producido", "Producido"
    REPASADO = "repasado", "Repasado"


class Card(models.Model):
    """Tarjeta de vocabulario. El id es el uid que genera el frontend."""

    id = models.CharField(primary_key=True, max_length=32)
    book = models.CharField(max_length=2, choices=Book.choices, default=Book.SB)
    file = models.PositiveSmallIntegerField(default=4, validators=FILE_VALIDATORS)
    lesson = models.CharField(max_length=1, choices=Lesson.choices, default=Lesson.A)
    word = models.CharField(max_length=500)
    origin = models.CharField(max_length=2, choices=Origin.choices, default=Origin.R)
    pile = models.CharField(max_length=10, choices=Pile.choices, default=Pile.INBOX)
    sentence = models.TextField(blank=True, default="")
    meaning = models.CharField(max_length=500, blank=True, default="")
    translation = models.CharField(max_length=400, blank=True, default="", help_text="Traducción al español (automática)")
    translation_options = models.JSONField(default=list, blank=True, help_text="Traducciones candidatas del diccionario")
    translation_selected = models.JSONField(default=list, blank=True, help_text="Traducciones marcadas por el usuario")
    translation_custom = models.JSONField(default=list, blank=True, help_text="Traducciones añadidas a mano por el usuario")
    definition = models.TextField(blank=True, default="", help_text="Definición en inglés (automática)")
    phonetic = models.CharField(max_length=120, blank=True, default="", help_text="Transcripción fonética IPA")
    created = models.BigIntegerField(default=0, help_text="Timestamp en ms (lo pone el cliente)")

    class Meta:
        ordering = ["created", "id"]
        indexes = [
            models.Index(fields=["book", "file", "lesson"]),
            models.Index(fields=["file", "pile"]),
        ]

    def __str__(self):
        return f"{self.word} ({self.book} · {self.file}{self.lesson} · {self.pile})"


class GrammarPoint(models.Model):
    """Punto del checklist de grammar."""

    id = models.CharField(primary_key=True, max_length=32)
    book = models.CharField(max_length=2, choices=Book.choices, default=Book.SB)
    file = models.PositiveSmallIntegerField(default=4, validators=FILE_VALIDATORS)
    lesson = models.CharField(max_length=1, choices=Lesson.choices, default=Lesson.A)
    name = models.CharField(max_length=300)
    status = models.CharField(max_length=12, choices=GrammarStatus.choices, default=GrammarStatus.VISTO)
    created = models.BigIntegerField(default=0)
    updated = models.BigIntegerField(default=0)

    class Meta:
        ordering = ["created", "id"]
        indexes = [models.Index(fields=["book", "file", "lesson"])]

    def __str__(self):
        return f"{self.lesson} · {self.name} [{self.status}]"


class GrammarError(models.Model):
    """Error registrado, con su repaso espaciado (1, 3, 7, 14, 30 días)."""

    id = models.CharField(primary_key=True, max_length=32)
    book = models.CharField(max_length=2, choices=Book.choices, default=Book.SB)
    file = models.PositiveSmallIntegerField(default=4, validators=FILE_VALIDATORS)
    lesson = models.CharField(max_length=1, choices=Lesson.choices, default=Lesson.A)
    wrong = models.TextField()
    right = models.TextField()
    why = models.TextField(blank=True, default="")
    created = models.BigIntegerField(default=0)
    step = models.PositiveSmallIntegerField(default=0)
    due = models.DateField(null=True, blank=True)
    reviews = models.PositiveIntegerField(default=0)
    misses = models.PositiveIntegerField(default=0)
    last_review = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["due", "id"]
        indexes = [
            models.Index(fields=["book", "file", "lesson"]),
            models.Index(fields=["file", "due"]),
        ]

    def __str__(self):
        return f"{self.wrong[:40]} → {self.right[:40]}"


class Prefs(models.Model):
    """Estado de la interfaz. Fila única (pk=1) y contador de revisión para el sync."""

    class View(models.TextChoices):
        VOCAB = "vocab", "Vocabulario"
        GRAMMAR = "grammar", "Grammar"

    id = models.PositiveSmallIntegerField(primary_key=True, default=1)
    book = models.CharField(max_length=2, choices=Book.choices, default=Book.SB)
    file = models.PositiveSmallIntegerField(default=4, validators=FILE_VALIDATORS)
    lesson = models.CharField(max_length=1, choices=Lesson.choices, default=Lesson.A)
    origin = models.CharField(max_length=2, choices=Origin.choices, default=Origin.R)
    view = models.CharField(max_length=8, choices=View.choices, default=View.VOCAB)
    intro = models.BooleanField(default=True)
    rev = models.PositiveIntegerField(default=0)

    def save(self, *args, **kwargs):
        self.id = 1
        super().save(*args, **kwargs)

    @classmethod
    def load(cls):
        obj, _ = cls.objects.get_or_create(pk=1)
        return obj

    def __str__(self):
        return f"Prefs ({self.book} · {self.file}{self.lesson} · {self.view})"
