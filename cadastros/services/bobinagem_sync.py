from __future__ import annotations

import logging
from decimal import Decimal
from typing import Any

logger = logging.getLogger(__name__)

# 27 campos FK de materiais com correspondência direta entre unica, topo e fundo
CAMPOS_MATERIAIS_DIRETOS: tuple[str, ...] = (
    "condutor",
    "isolacao_panqueca",
    "consolidacao_condutores",
    "massa_enchimento",
    "isolacao_condutores",
    "isolacao_entre_colunas",
    "isolacao_principal",
    "fita_sacrificio",
    "verniz_condutivo",
    "fita_condutiva",
    "verniz_semicondutivo",
    "fita_semicondutiva",
    "cadarco_fibra_vidro",
    "fita_acabamento",
    "calcos_radiais",
    "calcos_tangenciais",
    "conexoes",
    "barramentos_ligacao",
    "pavio_central",
    "cunhagem",
    "sensor",
    "aros_amarracao",
    "isolacao_antiaderente",
    "protecao_forma_sem_adesivo",
    "tinta_acabamento",
    "lamina_solda",
    "resina_impregnacao",
    "resina_acabamento",
    "massa_condutiva",
    "termorretratil",
    "material_solda",
)

# Exceção: campo específico do topo (nunca copiado para fundo nem convertido em condutor)
CAMPO_EXCECAO_TOPO = "condutor_topo"

# 6 parâmetros decimais editáveis no formulário (comparados contra o default do modelo)
CAMPOS_PARAMETROS_DECIMAIS: tuple[str, ...] = (
    "sobreposicao_iso_principal",
    "sobreposicao_iso_panqueca",
    "comprimento_transposicao_mm",
    "sobreposicao_semicondutiva",
    "comprimento_semicondutiva_cabeceira_mm",
    "sobreposicao_fibra_vidro",
    "sobressalente_bobinas",
    "coeficiente_seguranca_bobinas",
)

CAMPOS_PARAMETROS_INTEIROS: tuple[str, ...] = ("n_transposicao",)


def _to_decimal(val: Any) -> Decimal | None:
    if val is None or val == "":
        return None
    return Decimal(str(val))


def _obter_defaults_parametros(model_cls) -> dict[str, Decimal]:
    defaults: dict[str, Decimal] = {}
    for nome in CAMPOS_PARAMETROS_DECIMAIS:
        field = model_cls._meta.get_field(nome)
        defaults[nome] = _to_decimal(field.default) or Decimal("0")
    return defaults


def _eh_default(valor: Any, default: Decimal) -> bool:
    dec = _to_decimal(valor)
    return dec is None or dec == default


def sincronizar_materiais_por_tipo_bobina(maquina, tipo_bobina: str) -> dict[str, Any]:
    """
    Sincroniza materiais e parâmetros de bobinagem ao alterar DadosEstator.tipo_bobina:
    - Para 'barra_roebel': copia campos preenchidos de 'unica' para campos vazios/default de 'topo' e 'fundo'
      ('condutor_topo' é preservado apenas em 'topo', nunca copiado para 'fundo').
    - Para 'multiespiras': copia campos preenchidos de 'topo'/'fundo' para campos vazios/default de 'unica'.
      Em caso de conflito (topo != fundo com destino vazio/default), não escolhe arbitrariamente e registra o conflito.

    Idempotente: nunca sobrescreve campos já preenchidos/personalizados e preserva todos os registros de origem.
    """
    from cadastros.models import MateriaisBobinagemRoebel

    resultado: dict[str, Any] = {
        "tipo_bobina": tipo_bobina,
        "criados": [],
        "atualizados": [],
        "conflitos": [],
    }

    if not maquina or not getattr(maquina, "pk", None):
        return resultado

    defaults_param = _obter_defaults_parametros(MateriaisBobinagemRoebel)

    if tipo_bobina == "barra_roebel":
        origem = MateriaisBobinagemRoebel.objects.filter(
            maquina=maquina, posicao="unica"
        ).first()
        if origem is None:
            return resultado

        fks_preenchidos = {
            f"{nome}_id": getattr(origem, f"{nome}_id")
            for nome in CAMPOS_MATERIAIS_DIRETOS
            if getattr(origem, f"{nome}_id") is not None
        }
        params_personalizados = {
            nome: _to_decimal(getattr(origem, nome))
            for nome in CAMPOS_PARAMETROS_DECIMAIS
            if not _eh_default(getattr(origem, nome), defaults_param[nome])
        }
        parametros_inteiros = {
            nome: int(getattr(origem, nome))
            for nome in CAMPOS_PARAMETROS_INTEIROS
            if getattr(origem, nome) is not None
        }
        cond_topo_id = getattr(origem, f"{CAMPO_EXCECAO_TOPO}_id")

        if not fks_preenchidos and not params_personalizados and not parametros_inteiros and cond_topo_id is None:
            return resultado

        for pos_destino in ("topo", "fundo"):
            dest = MateriaisBobinagemRoebel.objects.filter(
                maquina=maquina, posicao=pos_destino
            ).first()

            candidatos: dict[str, Any] = {**fks_preenchidos, **params_personalizados, **parametros_inteiros}
            # condutor_topo nunca é copiado para 'fundo'
            if pos_destino == "topo" and cond_topo_id is not None:
                candidatos[f"{CAMPO_EXCECAO_TOPO}_id"] = cond_topo_id

            if not candidatos:
                continue

            if dest is None:
                MateriaisBobinagemRoebel.objects.create(
                    maquina=maquina,
                    posicao=pos_destino,
                    **candidatos,
                )
                resultado["criados"].append(pos_destino)
            else:
                alterados: list[str] = []
                for attname, valor in candidatos.items():
                    if attname in defaults_param:
                        val_atual = getattr(dest, attname)
                        if _eh_default(val_atual, defaults_param[attname]) and _to_decimal(val_atual) != valor:
                            setattr(dest, attname, valor)
                            alterados.append(attname)
                    else:
                        if getattr(dest, attname) is None:
                            setattr(dest, attname, valor)
                            alterados.append(attname)
                if alterados:
                    dest.save(update_fields=alterados)
                    resultado["atualizados"].append(pos_destino)

        return resultado

    if tipo_bobina == "multiespiras":
        topo = MateriaisBobinagemRoebel.objects.filter(
            maquina=maquina, posicao="topo"
        ).first()
        fundo = MateriaisBobinagemRoebel.objects.filter(
            maquina=maquina, posicao="fundo"
        ).first()
        if topo is None and fundo is None:
            return resultado

        dest = MateriaisBobinagemRoebel.objects.filter(
            maquina=maquina, posicao="unica"
        ).first()

        novos_valores: dict[str, Any] = {}

        # 1) 27 campos FK diretos
        for nome in CAMPOS_MATERIAIS_DIRETOS:
            attname = f"{nome}_id"
            if dest is not None and getattr(dest, attname) is not None:
                continue

            val_topo = getattr(topo, attname) if topo is not None else None
            val_fundo = getattr(fundo, attname) if fundo is not None else None

            if val_topo is not None and val_fundo is not None:
                if val_topo == val_fundo:
                    novos_valores[attname] = val_topo
                else:
                    conflito = {
                        "maquina_id": maquina.pk,
                        "campo": nome,
                        "topo": val_topo,
                        "fundo": val_fundo,
                    }
                    resultado["conflitos"].append(conflito)
                    logger.warning(
                        "Conflito ao sincronizar material '%s' para multiespiras na máquina %s: topo=%s, fundo=%s",
                        nome,
                        maquina.pk,
                        val_topo,
                        val_fundo,
                    )
            elif val_topo is not None:
                novos_valores[attname] = val_topo
            elif val_fundo is not None:
                novos_valores[attname] = val_fundo

        # 2) Exceção condutor_topo: preservado separadamente no campo condutor_topo de 'unica' (nunca convertido em condutor)
        if topo is not None:
            att_ct = f"{CAMPO_EXCECAO_TOPO}_id"
            val_ct = getattr(topo, att_ct)
            if val_ct is not None and (dest is None or getattr(dest, att_ct) is None):
                novos_valores[att_ct] = val_ct

        # 3) 6 parâmetros decimais com default
        for nome in CAMPOS_PARAMETROS_DECIMAIS:
            default_val = defaults_param[nome]
            if dest is not None and not _eh_default(getattr(dest, nome), default_val):
                continue

            val_topo = _to_decimal(getattr(topo, nome)) if topo is not None else None
            val_fundo = _to_decimal(getattr(fundo, nome)) if fundo is not None else None

            topo_pers = val_topo is not None and not _eh_default(val_topo, default_val)
            fundo_pers = val_fundo is not None and not _eh_default(val_fundo, default_val)

            if topo_pers and fundo_pers:
                if val_topo == val_fundo:
                    novos_valores[nome] = val_topo
                else:
                    conflito = {
                        "maquina_id": maquina.pk,
                        "campo": nome,
                        "topo": str(val_topo),
                        "fundo": str(val_fundo),
                    }
                    resultado["conflitos"].append(conflito)
                    logger.warning(
                        "Conflito ao sincronizar parâmetro '%s' para multiespiras na máquina %s: topo=%s, fundo=%s",
                        nome,
                        maquina.pk,
                        val_topo,
                        val_fundo,
                    )
            elif topo_pers:
                novos_valores[nome] = val_topo
            elif fundo_pers:
                novos_valores[nome] = val_fundo

        for nome in CAMPOS_PARAMETROS_INTEIROS:
            if dest is not None and getattr(dest, nome) is not None:
                continue
            val_topo = getattr(topo, nome) if topo is not None else None
            val_fundo = getattr(fundo, nome) if fundo is not None else None
            if val_topo is not None and val_fundo is not None:
                if val_topo == val_fundo:
                    novos_valores[nome] = val_topo
                else:
                    resultado["conflitos"].append({"maquina_id": maquina.pk, "campo": nome, "topo": val_topo, "fundo": val_fundo})
            elif val_topo is not None:
                novos_valores[nome] = val_topo
            elif val_fundo is not None:
                novos_valores[nome] = val_fundo

        if dest is None:
            if novos_valores or resultado["conflitos"]:
                MateriaisBobinagemRoebel.objects.create(
                    maquina=maquina,
                    posicao="unica",
                    **novos_valores,
                )
                resultado["criados"].append("unica")
        elif novos_valores:
            for attname, valor in novos_valores.items():
                setattr(dest, attname, valor)
            dest.save(update_fields=list(novos_valores.keys()))
            resultado["atualizados"].append("unica")

        return resultado

    return resultado
