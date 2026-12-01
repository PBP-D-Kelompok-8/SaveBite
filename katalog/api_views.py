from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.authentication import SessionAuthentication
from rest_framework.decorators import api_view, authentication_classes, permission_classes
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response

from jurnal.api_auth import SignedTokenAuthentication

from . import services
from .api_serializers import (
    RecipeDetailSerializer,
    RecipeSearchQuerySerializer,
    RecipeSearchSerializer,
    SavedRecipeCreateSerializer,
    SavedRecipeNoteSerializer,
    SavedRecipeSerializer,
    format_meal,
)
from .models import SavedRecipe

# Urutan sesuai Tutorial 10 & modul Jurnal: Token diperiksa lebih dulu (agar anonim
# mendapat 401), diikuti Session agar Browsable API di browser tetap berfungsi.
API_AUTHENTICATION = [SignedTokenAuthentication, SessionAuthentication]
MEALDB_ERROR = "TheMealDB sedang tidak bisa dihubungi. Coba lagi nanti."


@api_view(["GET", "HEAD"])
@authentication_classes(API_AUTHENTICATION)
@permission_classes([AllowAny])
def recipe_list(request):
    """Cari resep berdasarkan nama dan/atau maksimal tiga bahan."""
    filters = RecipeSearchQuerySerializer(data=request.query_params)
    filters.is_valid(raise_exception=True)

    try:
        meals = services.search_meals(
            query=filters.validated_data["q"],
            ingredients=filters.validated_data["ingredients"],
        )
    except services.MealDBError:
        return Response(
            {"detail": MEALDB_ERROR},
            status=status.HTTP_503_SERVICE_UNAVAILABLE,
        )

    cleaned_meals = []
    for meal in meals:
        cleaned = format_meal(meal)
        if cleaned is not None:
            cleaned_meals.append(cleaned)

    serializer = RecipeSearchSerializer(cleaned_meals, many=True)
    return Response(serializer.data)


@api_view(["GET", "HEAD"])
@authentication_classes(API_AUTHENTICATION)
@permission_classes([AllowAny])
def recipe_detail(request, meal_id):
    """Ambil detail satu resep dari TheMealDB."""
    id_serializer = SavedRecipeCreateSerializer(data={"meal_id": str(meal_id)})
    id_serializer.is_valid(raise_exception=True)
    validated_meal_id = id_serializer.validated_data["meal_id"]

    try:
        meal = services.get_meal(validated_meal_id)
    except services.MealDBError:
        return Response(
            {"detail": MEALDB_ERROR},
            status=status.HTTP_503_SERVICE_UNAVAILABLE,
        )

    cleaned_basic = format_meal(meal)
    if cleaned_basic is None or cleaned_basic["meal_id"] != validated_meal_id:
        return Response(
            {"detail": "Resep tidak ditemukan."},
            status=status.HTTP_404_NOT_FOUND,
        )

    bookmark = None
    if request.user.is_authenticated:
        bookmark = SavedRecipe.objects.filter(
            user=request.user,
            meal_id=validated_meal_id,
        ).first()

    cleaned = format_meal(meal, include_detail=True, bookmark=bookmark)
    serializer = RecipeDetailSerializer(cleaned)
    return Response(serializer.data)


@api_view(["GET", "HEAD", "POST"])
@authentication_classes(API_AUTHENTICATION)
@permission_classes([IsAuthenticated])
def bookmark_list(request):
    """Tampilkan daftar bookmark milik pengguna atau simpan resep baru."""
    if request.method in ("GET", "HEAD"):
        recipes = SavedRecipe.objects.filter(user=request.user)
        serializer = SavedRecipeSerializer(recipes, many=True)
        return Response(serializer.data)

    input_serializer = SavedRecipeCreateSerializer(data=request.data)
    input_serializer.is_valid(raise_exception=True)
    meal_id = input_serializer.validated_data["meal_id"]

    existing = SavedRecipe.objects.filter(user=request.user, meal_id=meal_id).first()
    if existing is not None:
        return Response(SavedRecipeSerializer(existing).data, status=status.HTTP_200_OK)

    try:
        meal = services.get_meal(meal_id)
    except services.MealDBError:
        return Response(
            {"detail": MEALDB_ERROR},
            status=status.HTTP_503_SERVICE_UNAVAILABLE,
        )

    cleaned = format_meal(meal)
    if cleaned is None or cleaned["meal_id"] != meal_id:
        return Response(
            {"detail": "Resep tidak ditemukan."},
            status=status.HTTP_404_NOT_FOUND,
        )

    recipe, created = SavedRecipe.objects.get_or_create(
        user=request.user,
        meal_id=meal_id,
        defaults={
            "name": cleaned["name"][:200],
            "thumbnail": cleaned["thumbnail"],
            "category": cleaned["category"][:100],
            "area": cleaned["area"][:100],
        },
    )
    serializer = SavedRecipeSerializer(recipe)
    response_status = status.HTTP_201_CREATED if created else status.HTTP_200_OK
    return Response(serializer.data, status=response_status)


@api_view(["GET", "HEAD", "PATCH", "DELETE"])
@authentication_classes(API_AUTHENTICATION)
@permission_classes([IsAuthenticated])
def bookmark_detail(request, bookmark_id):
    """Lihat, ubah catatan, atau hapus bookmark milik pengguna."""
    recipe = get_object_or_404(SavedRecipe, pk=bookmark_id, user=request.user)

    if request.method in ("GET", "HEAD"):
        serializer = SavedRecipeSerializer(recipe)
        return Response(serializer.data)

    if request.method == "DELETE":
        recipe.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)

    serializer = SavedRecipeNoteSerializer(recipe, data=request.data)
    serializer.is_valid(raise_exception=True)
    serializer.save()
    return Response(SavedRecipeSerializer(recipe).data)
