from django.urls import path
from .views import (
    BitolaApiCriarView,
    ConfiguracoesMateriaisApiView,
    ConfiguracoesMateriaisMutacaoApiView,
    LigaApiCriarView,
    MaterialApiListView,
    MaterialApiLoteView,
    MaterialBulkDeleteView,
    MaterialCompletarParametrosApiView,
    MaterialCreateView,
    MaterialDeleteView,
    MaterialListView,
    MaterialNovoPainelView,
    MaterialPainelView,
    MaterialSelecaoApiView,
    MaterialUpdateView,
    NormaTecnicaApiCriarView,
    OpcaoTecnicaApiCriarView,
)

app_name = "materiais"

urlpatterns = [
    path("", MaterialListView.as_view(), name="lista_materiais"),
    path("api/lista/", MaterialApiListView.as_view(), name="api_lista"),
    path("api/lote/", MaterialApiLoteView.as_view(), name="api_lote"),
    path("api/selecao/", MaterialSelecaoApiView.as_view(), name="api_selecao"),
    path(
        "api/<int:pk>/completar-parametros/",
        MaterialCompletarParametrosApiView.as_view(),
        name="api_completar_parametros",
    ),
    path("api/ligas/criar/", LigaApiCriarView.as_view(), name="api_criar_liga"),
    path("api/bitolas/criar/", BitolaApiCriarView.as_view(), name="api_criar_bitola"),
    path("api/opcoes-tecnicas/criar/", OpcaoTecnicaApiCriarView.as_view(), name="api_criar_opcao_tecnica"),
    path("api/normas/criar/", NormaTecnicaApiCriarView.as_view(), name="api_criar_norma"),
    path("api/configuracoes/", ConfiguracoesMateriaisApiView.as_view(), name="api_configuracoes"),
    path(
        "api/configuracoes/<str:entidade>/",
        ConfiguracoesMateriaisMutacaoApiView.as_view(),
        name="api_configuracoes_mutacao",
    ),
    path("novo/", MaterialCreateView.as_view(), name="material_novo"),
    path("novo/painel/", MaterialNovoPainelView.as_view(), name="material_novo_painel"),
    path("<int:pk>/painel/", MaterialPainelView.as_view(), name="material_painel"),
    path("<int:pk>/editar/", MaterialUpdateView.as_view(), name="material_editar"),
    path("<int:pk>/remover/", MaterialDeleteView.as_view(), name="material_remover"),
    path("excluir-lote/", MaterialBulkDeleteView.as_view(), name="material_bulk_delete"),
]
