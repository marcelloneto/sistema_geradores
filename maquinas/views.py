"""Fachada pública das views e APIs do app ``maquinas``.

As implementações concretas vivem em ``maquinas.views_modules`` separadas por
responsabilidade (``catalogo``, ``cadastro``, ``prontuario`` e ``materiais``).
"""

from .views_modules import (  # noqa: F401
    BobinagemCalcularApiView,
    BobinagemRoebelView,
    ClienteApiCriarMaquinasView,
    ConstrutivosView,
    DeletarMaquinaView,
    EnsaiosView,
    FabricacaoView,
    EstatorView,
    GeometricosView,
    IrParaCalculosView,
    ListaOSView,
    ListagemMateriaisMaquinaApiView,
    MaquinaHomeView,
    MaquinaListView,
    NovaMaquinaApiView,
    NovaMaquinaView,
    PerifericosView,
    ProntuarioSalvarApiView,
    UnidadesPorUsinaView,
    UsinaApiCriarMaquinasView,
    _render_prontuario_react,
    _serializar_maquina,
)

__all__ = [
    "_serializar_maquina",
    "_render_prontuario_react",
    "MaquinaListView",
    "ListaOSView",
    "NovaMaquinaView",
    "NovaMaquinaApiView",
    "DeletarMaquinaView",
    "UnidadesPorUsinaView",
    "IrParaCalculosView",
    "ClienteApiCriarMaquinasView",
    "UsinaApiCriarMaquinasView",
    "MaquinaHomeView",
    "EstatorView",
    "GeometricosView",
    "PerifericosView",
    "EnsaiosView",
    "FabricacaoView",
    "ConstrutivosView",
    "BobinagemRoebelView",
    "ProntuarioSalvarApiView",
    "BobinagemCalcularApiView",
    "ListagemMateriaisMaquinaApiView",
]
