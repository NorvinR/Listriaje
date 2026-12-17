from django.contrib import admin

from .models import Card, GrammarError, GrammarPoint, Prefs


@admin.register(Card)
class CardAdmin(admin.ModelAdmin):
    list_display = ("word", "book", "file", "lesson", "origin", "pile", "created")
    list_filter = ("book", "file", "lesson", "pile", "origin")
    search_fields = ("word", "sentence", "meaning")


@admin.register(GrammarPoint)
class GrammarPointAdmin(admin.ModelAdmin):
    list_display = ("name", "book", "file", "lesson", "status", "updated")
    list_filter = ("book", "file", "lesson", "status")
    search_fields = ("name",)


@admin.register(GrammarError)
class GrammarErrorAdmin(admin.ModelAdmin):
    list_display = ("wrong", "right", "book", "file", "lesson", "step", "due", "reviews", "misses")
    list_filter = ("book", "file", "lesson", "step")
    search_fields = ("wrong", "right", "why")


@admin.register(Prefs)
class PrefsAdmin(admin.ModelAdmin):
    list_display = ("book", "file", "lesson", "origin", "view", "intro", "rev")
