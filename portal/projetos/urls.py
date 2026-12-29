from django.urls import path

from . import views
from .consulta_documentos import ramo_documentos

app_name = "projetos"

urlpatterns = [
    path("", views.entrada, name="entrada"),
    path("os/", views.listar_ordens, name="ordens"),
    path("api/buscar-os/", views.buscar_ordens, name="buscar_ordens"),
    path("api/documentos/ramo/<slug:tipo>/<int:pk>/", ramo_documentos, name="ramo_documentos"),
    path("<slug:secao>/", views.pagina, name="global"),
    path("os/<int:os_id>/<slug:secao>/", views.pagina, name="secao"),
]
