"""
Fachada de compatibilidade para views e helpers de Ordens de Serviço.

A implementação foi modularizada em:
- `os_lista.py`: listagem de OS (`lista_os_view`);
- `os_detalhe.py`: detalhe da OS (`detalhe_os_view`);
- `os_serializacao.py`: serialização da hierarquia, catálogo de OS oficiais e helpers de requisição/form;
- `os_payload.py`: parsing/normalização de payloads JSON da hierarquia, responsáveis e disciplinas;
- `os_persistencia.py`: salvamento de OS com hierarquia, cadastro, edição e exclusão.
"""

from .os_detalhe import detalhe_os_view
from .os_lista import lista_os_view
from .os_payload import (
    _parse_disciplinas_docs_payload,
    _parse_hierarquia_os_payload,
    _parse_responsaveis_docs_payload,
)
from .os_persistencia import (
    _formatar_validation_error,
    _salvar_os_com_hierarquia,
    cadastrar_os,
    editar_os,
    excluir_os,
)
from .os_serializacao import (
    _componentes_sugeridos_para_os,
    _eh_requisicao_json,
    _extrair_erros_form,
    _montar_catalogo_os_cadastros,
    _nome_usuario_logado,
    _obter_opcoes_responsaveis,
    _serializar_conjuntos_os,
)

__all__ = [
    "cadastrar_os",
    "detalhe_os_view",
    "editar_os",
    "excluir_os",
    "lista_os_view",
]
