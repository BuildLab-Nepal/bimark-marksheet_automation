from django.contrib import admin
from django.urls import include, path


urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/auth/", include("accounts.urls")),
    path("api/notices/", include("notices.urls")),
    path("api/marksheets/", include("marksheets.urls")),
]
