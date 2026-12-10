from django.urls import include, path

urlpatterns = [path("fotos/", include("fotos.urls"))]