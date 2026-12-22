from django.urls import path
from . import views
from .views_edicao import editar_orcamento

app_name = "orcamento"

urlpatterns = [
    path("", views.lista_orcamentos, name="lista"),
    path("novo/", views.novo_orcamento, name="novo"),
    path("api/calculo-rapido-condutor/", views.api_calculo_rapido_condutor, name="calculo_rapido_condutor"),
    path("api/materiais/", views.api_materiais_editor, name="api_materiais"),
    path("api/importar-maquina/", views.api_importar_maquina, name="api_importar_maquina"),
    path("api/simular/", views.api_simular_orcamento, name="api_simular"),
    path("api/criar/", views.api_criar_orcamento, name="api_criar"),
    path("api/<int:pk>/salvar/", views.api_salvar_orcamento, name="api_salvar"),
    path("<int:pk>/detalhe/", views.detalhe_orcamento, name="detalhe"),
    path("<int:pk>/editar/", editar_orcamento, name="editar"),
]
