from django.utils.html import strip_tags
from rest_framework import serializers

from . import services
from .models import SavedRecipe


def _clean_text(value):
    if isinstance(value, str):
        return value.strip()
    return ""


def format_meal(meal, include_detail=False, bookmark=None):
    """Siapkan dictionary resep dari TheMealDB; kembalikan None jika ID atau nama tidak valid."""
    if not isinstance(meal, dict):
        return None

    meal_id = _clean_text(str(meal.get("idMeal") or ""))
    name = _clean_text(meal.get("strMeal"))
    if not meal_id.isdigit() or len(meal_id) > 10 or not name:
        return None

    thumbnail = _clean_text(meal.get("strMealThumb"))
    if not thumbnail.startswith("https://www.themealdb.com/"):
        thumbnail = ""

    data = {
        "meal_id": meal_id,
        "name": name,
        "thumbnail": thumbnail,
        "category": _clean_text(meal.get("strCategory")),
        "area": _clean_text(meal.get("strArea")),
    }
    if "matches" in meal:
        data["matches"] = meal["matches"]

    if include_detail:
        raw_tags = _clean_text(meal.get("strTags"))
        tags = []
        for tag in raw_tags.split(","):
            if tag.strip():
                tags.append(tag.strip())

        data["instructions"] = _clean_text(meal.get("strInstructions"))
        data["tags"] = tags
        data["youtube"] = _clean_text(meal.get("strYoutube"))
        data["source"] = _clean_text(meal.get("strSource"))
        data["ingredients"] = services.meal_ingredients(meal)
        data["is_saved"] = bookmark is not None
        data["bookmark_id"] = bookmark.id if bookmark is not None else None

    return data


class RecipeSearchQuerySerializer(serializers.Serializer):
    """Validasi parameter pencarian resep (aturan sama dengan SearchForm)."""

    q = serializers.CharField(
        required=False,
        allow_blank=True,
        default="",
        max_length=100,
    )
    ingredients = serializers.CharField(
        required=False,
        allow_blank=True,
        default="",
        max_length=200,
    )

    def validate_ingredients(self, value):
        parts = [part.strip() for part in value.split(",") if part.strip()]
        ingredients = []
        for part in parts:
            ingredient = " ".join(part.lower().split())
            if ingredient and ingredient not in ingredients:
                ingredients.append(ingredient)

        if len(ingredients) > 3:
            raise serializers.ValidationError("Masukkan maksimal 3 bahan sekaligus.")

        return ", ".join(ingredients)


class IngredientSerializer(serializers.Serializer):
    name = serializers.CharField()
    measure = serializers.CharField(allow_blank=True)


class RecipeSearchSerializer(serializers.Serializer):
    """Bentuk JSON ringkas dari hasil pencarian TheMealDB."""

    meal_id = serializers.CharField()
    name = serializers.CharField()
    thumbnail = serializers.CharField(allow_blank=True)
    category = serializers.CharField(allow_blank=True)
    area = serializers.CharField(allow_blank=True)
    matches = serializers.IntegerField(required=False)


class RecipeDetailSerializer(RecipeSearchSerializer):
    """Bentuk JSON detail resep untuk aplikasi mobile."""

    instructions = serializers.CharField(allow_blank=True)
    tags = serializers.ListField(child=serializers.CharField())
    youtube = serializers.CharField(allow_blank=True)
    source = serializers.CharField(allow_blank=True)
    ingredients = IngredientSerializer(many=True)
    is_saved = serializers.BooleanField()
    bookmark_id = serializers.IntegerField(allow_null=True)


class SavedRecipeSerializer(serializers.ModelSerializer):
    class Meta:
        model = SavedRecipe
        fields = [
            "id",
            "meal_id",
            "name",
            "thumbnail",
            "category",
            "area",
            "note",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "meal_id",
            "name",
            "thumbnail",
            "category",
            "area",
            "note",
            "created_at",
            "updated_at",
        ]


class SavedRecipeCreateSerializer(serializers.Serializer):
    """Klien cukup mengirim meal_id; detail resep diambil ulang oleh server dari TheMealDB."""

    meal_id = serializers.CharField(max_length=10)

    def validate_meal_id(self, value):
        value = value.strip()
        if not value.isdigit():
            raise serializers.ValidationError("ID resep harus berupa angka.")
        return value


class SavedRecipeNoteSerializer(serializers.ModelSerializer):
    note = serializers.CharField(required=True, allow_blank=True, max_length=500)

    class Meta:
        model = SavedRecipe
        fields = ["note"]

    def validate_note(self, value):
        return strip_tags(value).strip()
