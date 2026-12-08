"""
Utilitários comuns, parsing/validações básicas, permissões do catálogo,
resolução de entidades estruturais e obtenção/criação de rotas de processos.
"""

from __future__ import annotations

from typing import Any

from django.core.exceptions import ValidationError
from django.http import Http404
from django.shortcuts import get_object_or_404

from organizador.models import (
    Conjunto,
    Item,
    ItemListaMaterialDocumento,
    ModoFornecimentoItem,
    OrdemServico,
    RotaProcessoItem,
    StatusEtapaProcesso,
    Subconjunto,
    TipoItemProjetoProcesso,
)

ALVOS_VALIDOS = ("conjunto", "subconjunto", "item")

PRIORIDADE_STATUS_CONSOLIDACAO = {
    StatusEtapaProcesso.DISPENSADA: 0,
    StatusEtapaProcesso.PREVISTA: 1,
    StatusEtapaProcesso.EM_ANDAMENTO: 2,
    StatusEtapaProcesso.CONCLUIDA: 3,
}


def _parse_int_positivo(valor: Any, campo: str, obrigatorio: bool = True, minimo: int = 1) -> int | None:
    if valor in (None, ""):
        if obrigatorio:
            raise ValidationError({campo: f"O campo '{campo}' é obrigatório."})
        return None
    if isinstance(valor, bool):
        raise ValidationError({campo: f"Valor inválido para '{campo}'."})
    try:
        num = int(str(valor).strip())
    except (TypeError, ValueError):
        raise ValidationError({campo: f"Informe um número inteiro válido para '{campo}'."})
    if num < minimo:
        raise ValidationError({campo: f"O valor de '{campo}' deve ser maior ou igual a {minimo}."})
    return num


def _parse_bool(valor: Any, default: bool = False) -> bool:
    if valor is None:
        return default
    if isinstance(valor, bool):
        return valor
    txt = str(valor).strip().lower()
    if txt in ("1", "true", "sim", "yes", "on"):
        return True
    if txt in ("0", "false", "nao", "não", "no", "off", ""):
        return False
    return default


def usuario_pode_gerenciar_catalogo(user) -> bool:
    if not user or not getattr(user, "is_authenticated", False):
        return False
    return bool(
        getattr(user, "is_staff", False)
        or getattr(user, "is_superuser", False)
        or user.has_perm("organizador.add_processofabricacao")
        or user.has_perm("organizador.change_processofabricacao")
    )


def resolver_entidade_alvo(alvo_tipo: str, alvo_id: int) -> tuple[str, Any, OrdemServico]:
    """
    Resolve `(alvo_tipo, alvo_id)` para a entidade real da estrutura do projeto
    (`Conjunto`, `Subconjunto` ou `Item`) e sua respectiva `OrdemServico`.
    """
    tipo = (alvo_tipo or "").strip().lower()
    if tipo == "conjunto":
        obj = get_object_or_404(
            Conjunto.objects.select_related("os__ordem_cadastros"),
            pk=alvo_id,
        )
        return tipo, obj, obj.os
    if tipo == "subconjunto":
        obj = get_object_or_404(
            Subconjunto.objects.select_related("conjunto__os__ordem_cadastros"),
            pk=alvo_id,
        )
        return tipo, obj, obj.conjunto.os
    if tipo == "item":
        obj = get_object_or_404(
            Item.objects.select_related("subconjunto__conjunto__os__ordem_cadastros"),
            pk=alvo_id,
        )
        return tipo, obj, obj.subconjunto.conjunto.os
    raise Http404("Entidade estrutural inválida para processos.")


def _filtro_rota_por_alvo(alvo_tipo: str, alvo_obj) -> dict[str, Any]:
    if alvo_tipo == "conjunto":
        return {"conjunto": alvo_obj}
    if alvo_tipo == "subconjunto":
        return {"subconjunto": alvo_obj}
    if alvo_tipo == "item":
        return {"item": alvo_obj}
    raise ValidationError("Tipo de entidade estrutural inválido.")


def _os_do_alvo(alvo_tipo: str, alvo_obj) -> OrdemServico:
    if alvo_tipo == "conjunto":
        return alvo_obj.os
    if alvo_tipo == "subconjunto":
        return alvo_obj.conjunto.os
    if alvo_tipo == "item":
        return alvo_obj.subconjunto.conjunto.os
    raise ValidationError("Tipo de entidade estrutural inválido.")


def _inferir_tipo_item_projeto(alvo_tipo: str, alvo_obj) -> str:
    if alvo_tipo in ("conjunto", "subconjunto"):
        return TipoItemProjetoProcesso.MONTAGEM
    tem_montagem = ItemListaMaterialDocumento.objects.filter(
        documento__item=alvo_obj,
        tipo_desenho=ItemListaMaterialDocumento.TipoDesenho.MONTAGEM,
    ).exists()
    return TipoItemProjetoProcesso.MONTAGEM if tem_montagem else TipoItemProjetoProcesso.PECA


def obter_rota_existente(alvo_tipo: str, alvo_obj) -> RotaProcessoItem | None:
    """Retorna a rota salva da entidade, ou None (nunca cria rota fictícia)."""
    return (
        RotaProcessoItem.objects.filter(**_filtro_rota_por_alvo(alvo_tipo, alvo_obj))
        .select_related("modelo_origem", "atualizado_por")
        .prefetch_related("etapas__processo_catalogo")
        .first()
    )


def obter_ou_criar_rota_entidade(alvo_tipo: str, alvo_obj, user=None) -> RotaProcessoItem:
    rota = obter_rota_existente(alvo_tipo, alvo_obj)
    if rota is not None:
        return rota
    kwargs = _filtro_rota_por_alvo(alvo_tipo, alvo_obj)
    return RotaProcessoItem.objects.create(
        **kwargs,
        ordem_servico=_os_do_alvo(alvo_tipo, alvo_obj),
        tipo_item_projeto=_inferir_tipo_item_projeto(alvo_tipo, alvo_obj),
        modo_fornecimento=ModoFornecimentoItem.COM_PROCESSOS,
        quantidade_referencia=1,
        atualizado_por=user if (user and getattr(user, "is_authenticated", False)) else None,
    )


def obter_ou_criar_rota_item(item: Item, user=None) -> RotaProcessoItem:
    return obter_ou_criar_rota_entidade("item", item, user=user)
