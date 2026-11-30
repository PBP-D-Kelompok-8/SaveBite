from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient, APITestCase

from jurnal.api_auth import make_token

from .models import SavedRecipe
from .services import MealDBError

User = get_user_model()

SAMPLE_MEAL = {
    "idMeal": "52772",
    "strMeal": "Teriyaki Chicken Casserole",
    "strMealThumb": "https://www.themealdb.com/images/media/meals/wvpscp1511551460.jpg",
    "strCategory": "Chicken",
    "strArea": "Japanese",
    "strInstructions": "Mix the ingredients and cook.",
    "strTags": "Chicken,Casserole",
    "strYoutube": "https://www.youtube.com/watch?v=example",
    "strSource": "https://www.themealdb.com/",
    "strIngredient1": "Chicken",
    "strMeasure1": "500g",
    "strIngredient2": "Soy Sauce",
    "strMeasure2": "2 tbsp",
}


class KatalogAPITests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="katalog-user",
            password="test-password-123",
        )
        self.other_user = User.objects.create_user(
            username="other-user",
            password="test-password-123",
        )
        self.recipe_list_url = reverse("katalog_api:recipe-list")
        self.recipe_detail_url = reverse("katalog_api:recipe-detail", args=["52772"])
        self.bookmark_list_url = reverse("katalog_api:bookmark-list")

        self.bookmark = SavedRecipe.objects.create(
            user=self.user,
            meal_id="52772",
            name="Teriyaki Chicken Casserole",
            thumbnail=SAMPLE_MEAL["strMealThumb"],
            category="Chicken",
            area="Japanese",
        )
        self.other_bookmark = SavedRecipe.objects.create(
            user=self.other_user,
            meal_id="53000",
            name="Private Recipe",
        )
        self.bookmark_detail_url = reverse(
            "katalog_api:bookmark-detail",
            args=[self.bookmark.pk],
        )
        self.other_bookmark_detail_url = reverse(
            "katalog_api:bookmark-detail",
            args=[self.other_bookmark.pk],
        )

        self.client = APIClient()
        self.token_client = APIClient(enforce_csrf_checks=True)
        self.token_client.credentials(
            HTTP_AUTHORIZATION=f"Token {make_token(self.user)}"
        )

    @patch("katalog.api_views.services.search_meals", return_value=[SAMPLE_MEAL])
    def test_guest_can_search_recipes_and_empty_query(self, mock_search):
        response = self.client.get(self.recipe_list_url, {"q": "teriyaki"})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data[0]["meal_id"], "52772")
        self.assertEqual(response.data[0]["name"], "Teriyaki Chicken Casserole")
        mock_search.assert_called_once_with(query="teriyaki", ingredients="")

    @patch("katalog.api_views.services.search_meals")
    def test_search_rejects_more_than_three_ingredients(self, mock_search):
        response = self.client.get(
            self.recipe_list_url,
            {"ingredients": "ayam, nasi, telur, tomat"},
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("ingredients", response.data)
        mock_search.assert_not_called()

    @patch("katalog.api_views.services.search_meals", side_effect=MealDBError("offline"))
    def test_search_returns_503_when_mealdb_fails(self, mock_search):
        response = self.client.get(self.recipe_list_url, {"q": "soup"})
        self.assertEqual(response.status_code, status.HTTP_503_SERVICE_UNAVAILABLE)

    @patch("katalog.api_views.services.get_meal", return_value=SAMPLE_MEAL)
    def test_recipe_detail_returns_ingredients_and_bookmark_state(self, mock_get_meal):
        guest_response = self.client.get(self.recipe_detail_url)
        self.assertEqual(guest_response.status_code, status.HTTP_200_OK)
        self.assertEqual(guest_response.data["meal_id"], "52772")
        self.assertEqual(
            guest_response.data["ingredients"][0],
            {"name": "Chicken", "measure": "500g"},
        )
        self.assertEqual(guest_response.data["tags"], ["Chicken", "Casserole"])
        self.assertFalse(guest_response.data["is_saved"])
        self.assertIsNone(guest_response.data["bookmark_id"])

        auth_response = self.token_client.get(self.recipe_detail_url)
        self.assertEqual(auth_response.status_code, status.HTTP_200_OK)
        self.assertTrue(auth_response.data["is_saved"])
        self.assertEqual(auth_response.data["bookmark_id"], self.bookmark.pk)

    @patch("katalog.api_views.services.get_meal", return_value=None)
    def test_missing_recipe_returns_404(self, mock_get_meal):
        response = self.client.get(reverse("katalog_api:recipe-detail", args=["999999"]))
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_invalid_recipe_id_returns_400(self):
        response = self.client.get(reverse("katalog_api:recipe-detail", args=["abc"]))
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_bookmark_endpoints_require_authentication(self):
        for response in (
            self.client.get(self.bookmark_list_url),
            self.client.post(self.bookmark_list_url, {"meal_id": "52772"}, format="json"),
            self.client.get(self.bookmark_detail_url),
        ):
            self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_token_authentication_reads_only_own_bookmarks(self):
        response = self.token_client.get(self.bookmark_list_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual([item["id"] for item in response.data], [self.bookmark.pk])

    def test_session_authentication_can_read_bookmarks(self):
        session_client = APIClient()
        session_client.force_login(self.user)
        response = session_client.get(self.bookmark_list_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual([item["id"] for item in response.data], [self.bookmark.pk])

    @patch("katalog.api_views.services.get_meal")
    def test_create_uses_mealdb_data_and_current_user(self, mock_get_meal):
        new_meal = SAMPLE_MEAL.copy()
        new_meal["idMeal"] = "52801"
        mock_get_meal.return_value = new_meal

        response = self.token_client.post(
            self.bookmark_list_url,
            {"meal_id": "52801", "name": "Forged name", "user": self.other_user.pk},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data["name"], "Teriyaki Chicken Casserole")
        self.assertTrue(SavedRecipe.objects.filter(meal_id="52801", user=self.user).exists())
        self.assertFalse(SavedRecipe.objects.filter(meal_id="52801", user=self.other_user).exists())

    @patch("katalog.api_views.services.get_meal")
    def test_existing_bookmark_is_returned_without_duplicate_or_external_fetch(self, mock_get_meal):
        response = self.token_client.post(
            self.bookmark_list_url,
            {"meal_id": "52772"},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(SavedRecipe.objects.filter(user=self.user, meal_id="52772").count(), 1)
        mock_get_meal.assert_not_called()

    def test_create_rejects_invalid_meal_id(self):
        response = self.token_client.post(
            self.bookmark_list_url,
            {"meal_id": "abc"},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    @patch("katalog.api_views.services.get_meal", side_effect=MealDBError("offline"))
    def test_create_returns_503_when_mealdb_fails(self, mock_get_meal):
        response = self.token_client.post(
            self.bookmark_list_url,
            {"meal_id": "52800"},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_503_SERVICE_UNAVAILABLE)

    def test_user_cannot_access_or_delete_other_users_bookmark(self):
        self.assertEqual(
            self.token_client.get(self.other_bookmark_detail_url).status_code,
            status.HTTP_404_NOT_FOUND,
        )
        self.assertEqual(
            self.token_client.patch(
                self.other_bookmark_detail_url,
                {"note": "x"},
                format="json",
            ).status_code,
            status.HTTP_404_NOT_FOUND,
        )
        self.assertEqual(
            self.token_client.delete(self.other_bookmark_detail_url).status_code,
            status.HTTP_404_NOT_FOUND,
        )
        self.assertTrue(SavedRecipe.objects.filter(pk=self.other_bookmark.pk).exists())

    def test_owner_can_update_bookmark_note_and_strips_html_tags(self):
        response = self.token_client.patch(
            self.bookmark_detail_url,
            {"note": "<b>Kurangi</b> garam."},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.bookmark.refresh_from_db()
        self.assertEqual(self.bookmark.note, "Kurangi garam.")

    def test_patch_validates_note_field_and_length(self):
        too_long = self.token_client.patch(
            self.bookmark_detail_url,
            {"note": "x" * 501},
            format="json",
        )
        missing_note = self.token_client.patch(
            self.bookmark_detail_url,
            {"name": "Baru"},
            format="json",
        )
        self.assertEqual(too_long.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(missing_note.status_code, status.HTTP_400_BAD_REQUEST)
        self.bookmark.refresh_from_db()
        self.assertEqual(self.bookmark.note, "")
        self.assertEqual(self.bookmark.name, "Teriyaki Chicken Casserole")

    def test_owner_can_delete_bookmark(self):
        response = self.token_client.delete(self.bookmark_detail_url)
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertEqual(response.content, b"")
        self.assertFalse(SavedRecipe.objects.filter(pk=self.bookmark.pk).exists())

    def test_wrong_method_returns_405(self):
        response = self.token_client.delete(self.bookmark_list_url)
        self.assertEqual(response.status_code, status.HTTP_405_METHOD_NOT_ALLOWED)

    def test_session_write_without_csrf_is_rejected(self):
        client = APIClient(enforce_csrf_checks=True)
        self.assertTrue(client.login(username="katalog-user", password="test-password-123"))
        response = client.post(self.bookmark_list_url, {"meal_id": "52802"}, format="json")
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        self.assertFalse(SavedRecipe.objects.filter(user=self.user, meal_id="52802").exists())

    @patch("katalog.api_views.services.get_meal")
    def test_session_write_with_csrf_succeeds(self, mock_get_meal):
        new_meal = SAMPLE_MEAL.copy()
        new_meal["idMeal"] = "52802"
        mock_get_meal.return_value = new_meal

        client = APIClient(enforce_csrf_checks=True)
        client.login(username="katalog-user", password="test-password-123")
        page = client.get(self.bookmark_list_url, HTTP_ACCEPT="text/html")
        self.assertEqual(page.status_code, status.HTTP_200_OK)
        token = client.cookies["csrftoken"].value
        response = client.post(
            self.bookmark_list_url,
            {"meal_id": "52802"},
            format="json",
            HTTP_X_CSRFTOKEN=token,
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
