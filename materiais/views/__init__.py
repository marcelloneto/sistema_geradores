"""Pacote modular de views do catálogo de materiais."""

from .catalogo import (
    BitolaApiCriarView,
    LigaApiCriarView,
    MaterialApiListView,
    MaterialApiLoteView,
    MaterialListView,
    NormaTecnicaApiCriarView,
    OpcaoTecnicaApiCriarView,
)
from .configuracoes import (
    ConfiguracoesMateriaisApiView,
    ConfiguracoesMateriaisMutacaoApiView,
)
from .crud import (
    MaterialBulkDeleteView,
    MaterialCreateView,
    MaterialDeleteView,
    MaterialUpdateView,
)
from .painel import MaterialNovoPainelView, MaterialPainelView
from .parametros_tecnicos import MaterialCompletarParametrosApiView
from .selecao import MaterialSelecaoApiView

__all__ = [
    "BitolaApiCriarView",
    "ConfiguracoesMateriaisApiView",
    "ConfiguracoesMateriaisMutacaoApiView",
    "LigaApiCriarView",
    "NormaTecnicaApiCriarView",
    "OpcaoTecnicaApiCriarView",
    "MaterialListView",
    "MaterialApiListView",
    "MaterialApiLoteView",
    "MaterialCompletarParametrosApiView",
    "MaterialSelecaoApiView",
    "MaterialPainelView",
    "MaterialNovoPainelView",
    "MaterialCreateView",
    "MaterialUpdateView",
    "MaterialDeleteView",
    "MaterialBulkDeleteView",
]
