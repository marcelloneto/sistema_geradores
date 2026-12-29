# calculos/urls.py
from django.urls import path
from . import views

app_name = "calculos"

urlpatterns = [
    path("", views.home_calculos, name="home"),
    path("fabricacao/", views.fabricacao_view, name="fabricacao"),
    path("bobinagem/", views.bobinagem_view, name="bobinagem"),
    path("condutor/", views.condutor_view, name="condutor"),
    path("isolamento/", views.isolamento_view, name="isolamento"),
    path("pintura/", views.pintura_view, name="pintura"),
    path("api/compilar/", views.api_compilar_calculos, name="api_compilar"),
    path("api/exportar-materiais/", views.exportar_lista_materiais, name="exportar_materiais"),
    path("api/exportar-resultados-pdf/", views.exportar_resultados_pdf, name="exportar_resultados_pdf"),
]
