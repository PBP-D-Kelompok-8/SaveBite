"""
URL configuration for main_project project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/6.1/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.urls import include, path


from SaveBite.views import landing_page, login_page, logout_page, register_page

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', landing_page, name='landing_page'),
    path('', include('request_board.urls')),
    path('food-rescue-planner/', include('food_rescue_planner.urls')),
    path('logout/', logout_page, name='logout'),
    path('jurnal/', include('jurnal.urls')),
    path('login/', login_page, name='login'),
    path('register/', register_page, name='register'),
    path('resep-komunitas/', include('resep_komunitas.urls')),
    path('katalog/', include('katalog.urls')),
    path('api/v1/', include('request_board.api_urls')),
    path('api/v1/', include('food_rescue_planner.api_urls')),
    path('api-auth/', include('rest_framework.urls')),

    path("api/v1/", include("jurnal.api_urls")),
    path('api/v1/katalog/', include('katalog.api_urls')),
    path('api/v3/', include('resep_komunitas.api_urls')),
]

