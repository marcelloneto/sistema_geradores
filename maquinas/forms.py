"""Fachada pública de formulários do app ``maquinas``.

As implementações concretas vivem em ``maquinas.forms_modules`` separadas por
domínio técnico do prontuário.
"""

from .forms_modules import (  # noqa: F401
    DadosBobinaForm,
    DadosEnsaiosForm,
    DadosEstatorForm,
    DadosGeometricosForm,
    DadosMaquinaForm,
    DadosPerifericosForm,
    MateriaisBobinagemRoebelForm,
    NovaMaquinaForm,
)

__all__ = [
    "DadosMaquinaForm",
    "NovaMaquinaForm",
    "DadosEstatorForm",
    "DadosGeometricosForm",
    "DadosPerifericosForm",
    "DadosBobinaForm",
    "DadosEnsaiosForm",
    "MateriaisBobinagemRoebelForm",
]
