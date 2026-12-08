"""
Fachada de compatibilidade para os modelos elétricos e consumíveis.

A implementação foi modularizada no pacote `materiais.models.eletricos_parts`:
- `condutores.py`: `Condutor`;
- `isolacoes.py`: `Isolacao`, `Fita` e `Termorretratil`;
- `resinas.py`: `ResinaVerniz` e `ComponenteMistura`;
- `consumiveis.py`: `MaterialSolda` e `CordaoPavio`;
- `auxiliares.py`: `Calco`, `Cunha`, `SensorTemperatura` e `MaterialAuxiliar`.
"""

from .eletricos_parts import (
    Calco,
    ComponenteMistura,
    Condutor,
    CordaoPavio,
    Cunha,
    Fita,
    Isolacao,
    MaterialAuxiliar,
    MaterialSolda,
    ResinaVerniz,
    SensorTemperatura,
    Termorretratil,
)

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
