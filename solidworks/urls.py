from django.urls import path

from .views import piloto_roebel

app_name = "solidworks"
urlpatterns = [path("", piloto_roebel, name="piloto_roebel")]
