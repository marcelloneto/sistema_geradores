from django.urls import include, path
from . import views

app_name = "portal"

urlpatterns = [
    path("", views.home, name="home"),
    path("projetos/", include("portal.projetos.urls")),
]