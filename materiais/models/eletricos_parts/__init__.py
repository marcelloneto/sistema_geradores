"""Pacote modular dos modelos elétricos e consumíveis do catálogo de materiais."""

from .condutores import Condutor
from .isolacoes import Fita, Isolacao, Termorretratil
from .resinas import ComponenteMistura, ResinaVerniz
from .consumiveis import CordaoPavio, MaterialSolda
from .auxiliares import Calco, Cunha, MaterialAuxiliar, SensorTemperatura

__all__ = [
    "Condutor",
    "Isolacao",
    "Fita",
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
