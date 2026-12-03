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
    "MaterialPainelView",
    "MaterialNovoPainelView",
    "MaterialCreateView",
    "MaterialUpdateView",
    "MaterialDeleteView",
    "MaterialBulkDeleteView",
]
