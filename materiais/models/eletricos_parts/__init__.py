"""Pacote modular dos modelos elétricos e consumíveis do catálogo de materiais."""

from .condutores import Condutor
from .isolacoes import (
    Fita,
    Isolacao,
    ROTULO_FITA_NAO_CLASSIFICADA,
    Termorretratil,
    TipoFitaIsolante,
    eh_fita_isolante_elegivel,
    rotulo_tipo_fita_isolante,
)
from .resinas import ComponenteMistura, ResinaVerniz
from .consumiveis import CordaoPavio, MaterialSolda
from .auxiliares import Calco, Cunha, MaterialAuxiliar, SensorTemperatura

__all__ = [
    "Condutor",
    "Isolacao",
    "Fita",
    "TipoFitaIsolante",
    "ROTULO_FITA_NAO_CLASSIFICADA",
    "eh_fita_isolante_elegivel",
    "rotulo_tipo_fita_isolante",
    "Termorretratil",
    "ResinaVerniz",
    "ComponenteMistura",
    "MaterialSolda",
    "CordaoPavio",
    "Calco",
    "Cunha",
    "SensorTemperatura",
    "MaterialAuxiliar",
]
