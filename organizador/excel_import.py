"""
Fachada de compatibilidade para importação e geração de planilhas Excel.

A implementação foi modularizada no pacote `organizador.excel`:
- `normalizacao.py`: cabeçalhos, aliases, status, datas, revisão, disciplina, códigos e responsáveis;
- `analise.py`: detecção de aba/cabeçalho, `LinhaExcelPreview`, `ResultadoAnaliseExcel` e prévia;
- `importacao.py`: execução transacional da importação;
- `modelo.py`: geração da planilha-modelo.
"""

from .excel.analise import (
    LinhaExcelPreview,
    ResultadoAnaliseExcel,
    _detectar_aba_e_cabecalho,
    analisar_planilha_excel,
)
from .excel.importacao import executar_importacao_excel
from .excel.modelo import gerar_modelo_planilha_excel
from .excel.normalizacao import (
    _CODIGOS_TIPO_VALIDOS,
    _DISCIPLINA_ALIAS,
    _NOMES_TIPO_PARA_COD,
    _STATUS_POR_NORM,
    _extrair_codigo_segmentos,
    _mapear_cabecalho,
    _norm,
    _normalizar_data,
    _normalizar_disciplina,
    _normalizar_revisao,
    _normalizar_status,
    _normalizar_tipo_documento,
    _resolver_aliases_header,
    _resolver_responsavel,
    _simular_titulo_formatado,
)

__all__ = [
    "LinhaExcelPreview",
    "ResultadoAnaliseExcel",
    "analisar_planilha_excel",
    "executar_importacao_excel",
    "gerar_modelo_planilha_excel",
]
