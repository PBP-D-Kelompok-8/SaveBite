from django.urls import path

from . import api_views

app_name = "katalog_api"

urlpatterns = [
    path("recipes/", api_views.recipe_list, name="recipe-list"),
    path("recipes/<str:meal_id>/", api_views.recipe_detail, name="recipe-detail"),
    path("bookmarks/", api_views.bookmark_list, name="bookmark-list"),
    path("bookmarks/<int:bookmark_id>/", api_views.bookmark_detail, name="bookmark-detail"),
]
