from __future__ import annotations

from typing import Any

from cadastros.models import (
    DadosConstrutivosBobina,
    DadosEstator,
    DadosGeometricosMaquina,
    DadosPerifericos,
    Maquina,
    MateriaisBobinagemRoebel,
    ResIsolamento,
)
from cadastros.services.sobressalentes import distribuir_sobressalentes_roebel

MATERIAIS_BOBINAGEM_POR_TIPO = (
    ("protecao_condutiva_tipo", "verniz_condutivo", "fita_condutiva"),
    ("protecao_semicondutiva_tipo", "verniz_semicondutivo", "fita_semicondutiva"),
)


def _fmt_num(val: Any, casas: int = 2) -> str:
    if val is None or val == "":
        return "—"
    try:
        num = float(val)
    except (TypeError, ValueError):
        return str(val)
    if casas == 0:
        return f"{num:,.0f}".replace(",", ".")
    texto = f"{num:,.{casas}f}".replace(",", "X").replace(".", ",").replace("X", ".")
    if "," in texto:
        texto = texto.rstrip("0").rstrip(",")
    return texto


def _is_positive(val: Any) -> bool:
    if val is None or val == "":
        return False
    try:
        return float(val) > 0
    except (TypeError, ValueError):
        return False


def _obter_ou_criar_bobinagem(maquina: Maquina, posicao: str) -> MateriaisBobinagemRoebel:
    obj, _ = MateriaisBobinagemRoebel.objects.get_or_create(
        maquina=maquina,
        posicao=posicao,
    )
    estator = DadosEstator.objects.filter(maquina=maquina).first()
    if obj.n_transposicao is None and estator and estator.tipo_bobina == "barra_roebel":
        n_cond = (
            estator.condutores_barra_topo if posicao == "topo"
            else estator.condutores_barra_fundo if posicao == "fundo"
            else estator.numero_condutores_por_espira
        ) or 0
        if n_cond:
            obj.n_transposicao = int(n_cond) * 2
            obj.save(update_fields=["n_transposicao"])
    return obj


def _copiar_campos_bobinagem(
    origem: MateriaisBobinagemRoebel,
    destino: MateriaisBobinagemRoebel,
    apenas_campos: set[str] | None = None,
    *,
    usar_materiais_legados: bool = False,
) -> None:
    for f in MateriaisBobinagemRoebel._meta.concrete_fields:
        if f.name in ("id", "maquina", "posicao", "copiar_topo_campos"):
            continue
        if apenas_campos is not None and f.name not in apenas_campos:
            continue
        if f.name == "sobressalente_barras":
            _, sob_topo = distribuir_sobressalentes_roebel(origem, destino)
            destino.sobressalente_barras = sob_topo
        elif usar_materiais_legados and f.name == "condutor":
            destino.condutor_id = origem.condutor_id or origem.condutor_topo_id
        elif usar_materiais_legados and f.name == "cadarco_fibra_vidro":
            destino.cadarco_fibra_vidro_id = origem.cadarco_fibra_vidro_id
            destino.fita_acabamento_id = origem.fita_acabamento_id
        else:
            setattr(destino, f.attname, getattr(origem, f.attname))
    destino.save()


def _get_tab_instance(maquina: Maquina, tab_id: str, posicao: str | None = None):
    if tab_id == "dados_gerais":
        return maquina
    if tab_id == "estator":
        obj, _ = DadosEstator.objects.get_or_create(maquina=maquina)
        return obj
    if tab_id == "perifericos":
        obj, _ = DadosPerifericos.objects.get_or_create(maquina=maquina)
        return obj
    if tab_id == "geometricos":
        obj, _ = DadosGeometricosMaquina.objects.get_or_create(maquina=maquina)
        return obj
    if tab_id == "construtivos":
        obj, _ = DadosConstrutivosBobina.objects.get_or_create(maquina=maquina)
        return obj
    if tab_id == "ensaios":
        obj, _ = ResIsolamento.objects.get_or_create(maquina=maquina)
        return obj
    if tab_id == "bobinagem":
        estator, _ = DadosEstator.objects.get_or_create(maquina=maquina)
        pos_padrao = "unica" if estator.tipo_bobina == "multiespiras" else "topo"
        return _obter_ou_criar_bobinagem(maquina, posicao or pos_padrao)
    raise ValueError(f"Aba desconhecida: {tab_id}")


def _get_contexto_bobina(maquina: Maquina) -> tuple[str, str, bool]:
    estator, _ = DadosEstator.objects.get_or_create(maquina=maquina)
    tipo_bobina = estator.tipo_bobina or ""
    tipo_bobinado = estator.tipo_bobinado or "imbricado"
    barras_iguais = bool(estator.barras_topo_fundo_iguais)
    return tipo_bobina, tipo_bobinado, barras_iguais
