from django.urls import path

from . import views

app_name = "pcp"

urlpatterns = [
    path("", views.painel_pcp, name="painel"),
    path("api/painel/", views.api_painel_pcp, name="api_painel"),
    path("api/etapas/<int:etapa_id>/programar/", views.api_programar_etapa, name="api_programar_etapa"),
    path("api/etapas/<int:etapa_id>/iniciar/", views.api_iniciar_execucao, name="api_iniciar_execucao"),
    path("api/etapas/<int:etapa_id>/pausar/", views.api_pausar_execucao, name="api_pausar_execucao"),
    path("api/etapas/<int:etapa_id>/concluir/", views.api_concluir_execucao, name="api_concluir_execucao"),
    path("api/etapas/<int:etapa_id>/reabrir/", views.api_reabrir_execucao, name="api_reabrir_execucao"),
    path("api/recursos/criar/", views.api_criar_recurso, name="api_criar_recurso"),
    path(
        "api/recursos/<int:recurso_id>/status/",
        views.api_alterar_status_recurso,
        name="api_alterar_status_recurso",
    ),
    path("api/funcionarios/criar/", views.api_criar_funcionario, name="api_criar_funcionario"),
    path(
        "api/funcionarios/<int:funcionario_id>/atualizar/",
        views.api_atualizar_funcionario,
        name="api_atualizar_funcionario",
    ),
]
