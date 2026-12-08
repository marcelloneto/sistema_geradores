from django.urls import path
from .views import (
    ClienteApiCriarView,
    UnidadeGeradoraApiCriarView,
    UnidadeGeradoraApiRemoverView,
    UnidadeGeradoraPainelCreateView,
    UnidadeGeradoraPainelDeleteView,
    UsinaApiCriarView,
    UsinaApiDetalheView,
    UsinaApiEditarView,
    UsinaListView,
    UsinaNovoPainelView,
    UsinaPainelView,
)

app_name = "usinas"

urlpatterns = [
    path("", UsinaListView.as_view(), name="lista_usinas"),
    # API JSON (React)
    path("api/nova/", UsinaApiCriarView.as_view(), name="api_usina_criar"),
    path("api/clientes/novo/", ClienteApiCriarView.as_view(), name="api_cliente_criar"),
    path("api/<int:pk>/", UsinaApiDetalheView.as_view(), name="api_usina_detalhe"),
    path("api/<int:pk>/editar/", UsinaApiEditarView.as_view(), name="api_usina_editar"),
    path(
        "api/<int:pk>/unidades/nova/",
        UnidadeGeradoraApiCriarView.as_view(),
        name="api_ug_criar",
    ),
    path(
        "api/<int:pk>/unidades/<int:ug_pk>/remover/",
        UnidadeGeradoraApiRemoverView.as_view(),
        name="api_ug_remover",
    ),
    # Rotas legadas de painel HTML
    path("novo/painel/", UsinaNovoPainelView.as_view(), name="usina_novo_painel"),
    path("<int:pk>/painel/", UsinaPainelView.as_view(), name="usina_painel"),
    path(
        "<int:pk>/unidades/nova/",
        UnidadeGeradoraPainelCreateView.as_view(),
        name="ug_nova_painel",
    ),
    path(
        "<int:pk>/unidades/<int:ug_pk>/remover/",
        UnidadeGeradoraPainelDeleteView.as_view(),
        name="ug_remover_painel",
    ),
]
