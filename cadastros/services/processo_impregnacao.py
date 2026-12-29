"""
Política técnica de processo de impregnação da isolação principal.

Fonte única da verdade para opções, faixas de tensão nominal em volts,
classificação de fita exigida, fator de compactação (Resin Rich = 65%)
e roteiro operacional por processo.
"""

from __future__ import annotations

from decimal import Decimal, InvalidOperation
from typing import Any

from django.db import models


class ProcessoImpregnacao(models.TextChoices):
    RESIN_RICH = "resin_rich", "Resin Rich"
    VPI = "vpi", "VPI"
    MANUAL = "manual", "Impregnação manual"


TIPO_FITA_PREPREG = "prepreg"
TIPO_FITA_MICA_SECA = "mica_seca"
LABELS_TIPO_FITA_ISOLANTE: dict[str, str] = {
    TIPO_FITA_PREPREG: "Prepreg",
    TIPO_FITA_MICA_SECA: "Fita de mica seca",
}


TENSAO_LIMITE_MEDIA_V = Decimal("6600")
TENSAO_RESIN_RICH_OBRIGATORIO_V = Decimal("13800")
FATOR_COMPACTACAO_RESIN_RICH = Decimal("0.65")

LABELS_PROCESSO: dict[str, str] = dict(ProcessoImpregnacao.choices)

TIPO_FITA_EXIGIDO_POR_PROCESSO: dict[str, str] = {
    ProcessoImpregnacao.RESIN_RICH: TIPO_FITA_PREPREG,
    ProcessoImpregnacao.VPI: TIPO_FITA_MICA_SECA,
    ProcessoImpregnacao.MANUAL: TIPO_FITA_MICA_SECA,
}

ROTEIRO_POR_PROCESSO: dict[str, dict[str, Any]] = {
    ProcessoImpregnacao.RESIN_RICH: {
        "codigo": ProcessoImpregnacao.RESIN_RICH,
        "rotulo": "Resin Rich",
        "fita_exigida": TIPO_FITA_PREPREG,
        "fita_exigida_label": "Prepreg",
        "fator_compactacao": FATOR_COMPACTACAO_RESIN_RICH,
        "compactacao_label": "65% da espessura nominal calculada permanece após a compactação",
        "usa_resina_impregnacao": False,
        "etapa_impregnacao": None,
        "roteiro": "Aplicação da fita, preparação, cura e conferência segundo procedimento interno.",
    },
    ProcessoImpregnacao.VPI: {
        "codigo": ProcessoImpregnacao.VPI,
        "rotulo": "VPI",
        "fita_exigida": TIPO_FITA_MICA_SECA,
        "fita_exigida_label": "Fita de mica seca",
        "fator_compactacao": None,
        "compactacao_label": "Não aplicável",
        "usa_resina_impregnacao": True,
        "etapa_impregnacao": "Registro da etapa de vácuo e pressão (VPI) com resina de impregnação",
        "roteiro": "Aplicação da fita, resina de impregnação, registro da etapa de vácuo e pressão, cura e conferência.",
    },
    ProcessoImpregnacao.MANUAL: {
        "codigo": ProcessoImpregnacao.MANUAL,
        "rotulo": "Impregnação manual",
        "fita_exigida": TIPO_FITA_MICA_SECA,
        "fita_exigida_label": "Fita de mica seca",
        "fator_compactacao": None,
        "compactacao_label": "Não aplicável",
        "usa_resina_impregnacao": True,
        "etapa_impregnacao": "Registro da aplicação manual da resina de impregnação",
        "roteiro": "Aplicação da fita, resina de impregnação, registro da aplicação manual, cura e conferência.",
    },
}


def normalizar_tensao_volts(tensao_v: Any) -> Decimal | None:
    """
    Normaliza a tensão nominal para Decimal em volts, sem arredondamento.
    Retorna None quando ausente, inválida ou <= 0.
    """
    if tensao_v is None or isinstance(tensao_v, bool):
        return None
    if isinstance(tensao_v, Decimal):
        val = tensao_v
    else:
        texto = str(tensao_v).strip()
        if not texto:
            return None
        try:
            val = Decimal(texto.replace(",", "."))
        except (InvalidOperation, ValueError, TypeError):
            return None
    if not val.is_finite() or val <= 0:
        return None
    return val


def formatar_tensao_volts_br(tensao_v: Decimal | None) -> str:
    if tensao_v is None:
        return "—"
    if tensao_v == tensao_v.to_integral_value():
        return f"{int(tensao_v):,}".replace(",", ".") + " V"
    texto = f"{tensao_v:f}".rstrip("0").rstrip(".")
    inteira, _, dec = texto.partition(".")
    inteira_fmt = f"{int(inteira):,}".replace(",", ".")
    return f"{inteira_fmt},{dec} V" if dec else f"{inteira_fmt} V"


def obter_label_processo(codigo: str | None) -> str:
    if not codigo:
        return ""
    return LABELS_PROCESSO.get(str(codigo).strip(), str(codigo))


def obter_tipo_fita_exigido(processo: str | None) -> str:
    if not processo:
        return ""
    return TIPO_FITA_EXIGIDO_POR_PROCESSO.get(str(processo).strip(), "")


def obter_label_tipo_fita_exigido(processo: str | None) -> str:
    tipo = obter_tipo_fita_exigido(processo)
    if not tipo:
        return ""
    return LABELS_TIPO_FITA_ISOLANTE.get(tipo, tipo)


def obter_roteiro_processo(processo: str | None) -> dict[str, Any] | None:
    if not processo:
        return None
    base = ROTEIRO_POR_PROCESSO.get(str(processo).strip())
    if base is None:
        return None
    return {
        **base,
        "fator_compactacao": str(base["fator_compactacao"]) if base["fator_compactacao"] is not None else None,
    }


def resolver_politica_impregnacao(
    tensao_v: Any,
    processo_salvo: str | None = "",
) -> dict[str, Any]:
    """
    Resolve opções permitidas, processo efetivo, classificação exigida e pendências
    a partir da tensão nominal normalizada (sem arredondamento) e do processo salvo.
    """
    salvo = (processo_salvo or "").strip()
    salvo_valido = salvo if salvo in LABELS_PROCESSO else ""
    tensao_norm = normalizar_tensao_volts(tensao_v)
    tensao_fmt = formatar_tensao_volts_br(tensao_norm)

    if tensao_norm is None:
        return {
            "tensao_v": None,
            "tensao_formatada": "—",
            "faixa": "sem_tensao",
            "obrigatorio": False,
            "opcoes_permitidas": [],
            "opcoes": [],
            "processo_salvo": salvo_valido,
            "processo_salvo_label": obter_label_processo(salvo_valido),
            "processo_efetivo": "",
            "processo_efetivo_label": "",
            "tipo_fita_exigido": "",
            "tipo_fita_exigido_label": "",
            "fator_compactacao": None,
            "compactacao_texto": "",
            "usa_resina_impregnacao": None,
            "processo_salvo_incompativel": False,
            "resolvido": False,
            "pendencia": "Informe uma tensão nominal válida (V) para definir o processo de impregnação.",
            "aviso_tensao": None,
            "roteiro": None,
        }

    if tensao_norm == TENSAO_RESIN_RICH_OBRIGATORIO_V:
        efetivo = ProcessoImpregnacao.RESIN_RICH
        opcoes = [ProcessoImpregnacao.RESIN_RICH]
        return {
            "tensao_v": tensao_norm,
            "tensao_formatada": tensao_fmt,
            "faixa": "13800v_obrigatorio",
            "obrigatorio": True,
            "opcoes_permitidas": list(opcoes),
            "opcoes": [{"value": c, "label": LABELS_PROCESSO[c]} for c in opcoes],
            "processo_salvo": salvo_valido,
            "processo_salvo_label": obter_label_processo(salvo_valido),
            "processo_efetivo": efetivo,
            "processo_efetivo_label": LABELS_PROCESSO[efetivo],
            "tipo_fita_exigido": obter_tipo_fita_exigido(efetivo),
            "tipo_fita_exigido_label": obter_label_tipo_fita_exigido(efetivo),
            "fator_compactacao": FATOR_COMPACTACAO_RESIN_RICH,
            "compactacao_texto": "65%",
            "usa_resina_impregnacao": False,
            "processo_salvo_incompativel": bool(salvo_valido and salvo_valido != efetivo),
            "resolvido": True,
            "pendencia": None,
            "aviso_tensao": f"Tensão nominal de {tensao_fmt}: Resin Rich é o processo obrigatório.",
            "roteiro": obter_roteiro_processo(efetivo),
        }

    if tensao_norm == TENSAO_LIMITE_MEDIA_V:
        opcoes = [
            ProcessoImpregnacao.RESIN_RICH,
            ProcessoImpregnacao.VPI,
            ProcessoImpregnacao.MANUAL,
        ]
        efetivo = salvo_valido if salvo_valido in opcoes else ""
        pendencia = None if efetivo else "Selecione o processo de impregnação (Resin Rich, VPI ou Impregnação manual)."
        return {
            "tensao_v": tensao_norm,
            "tensao_formatada": tensao_fmt,
            "faixa": "6600v_livre",
            "obrigatorio": False,
            "opcoes_permitidas": list(opcoes),
            "opcoes": [{"value": c, "label": LABELS_PROCESSO[c]} for c in opcoes],
            "processo_salvo": salvo_valido,
            "processo_salvo_label": obter_label_processo(salvo_valido),
            "processo_efetivo": efetivo,
            "processo_efetivo_label": obter_label_processo(efetivo),
            "tipo_fita_exigido": obter_tipo_fita_exigido(efetivo),
            "tipo_fita_exigido_label": obter_label_tipo_fita_exigido(efetivo),
            "fator_compactacao": FATOR_COMPACTACAO_RESIN_RICH if efetivo == ProcessoImpregnacao.RESIN_RICH else None,
            "compactacao_texto": "65%" if efetivo == ProcessoImpregnacao.RESIN_RICH else ("Não aplicável" if efetivo else ""),
            "usa_resina_impregnacao": (False if efetivo == ProcessoImpregnacao.RESIN_RICH else (True if efetivo else None)),
            "processo_salvo_incompativel": False,
            "resolvido": bool(efetivo),
            "pendencia": pendencia,
            "aviso_tensao": f"Tensão nominal de {tensao_fmt}: escolha entre Resin Rich, VPI ou Impregnação manual.",
            "roteiro": obter_roteiro_processo(efetivo),
        }

    if Decimal("0") < tensao_norm < TENSAO_LIMITE_MEDIA_V:
        opcoes = [ProcessoImpregnacao.VPI, ProcessoImpregnacao.MANUAL]
        incomp = bool(salvo_valido and salvo_valido not in opcoes)
        efetivo = salvo_valido if salvo_valido in opcoes else ""
        if incomp:
            pendencia = (
                f"O processo salvo ({obter_label_processo(salvo_valido)}) não é permitido para tensão "
                f"inferior a 6.600 V ({tensao_fmt}); selecione VPI ou Impregnação manual."
            )
        elif not efetivo:
            pendencia = "Selecione o processo de impregnação (VPI ou Impregnação manual)."
        else:
            pendencia = None
        return {
            "tensao_v": tensao_norm,
            "tensao_formatada": tensao_fmt,
            "faixa": "abaixo_6600v",
            "obrigatorio": False,
            "opcoes_permitidas": list(opcoes),
            "opcoes": [{"value": c, "label": LABELS_PROCESSO[c]} for c in opcoes],
            "processo_salvo": salvo_valido,
            "processo_salvo_label": obter_label_processo(salvo_valido),
            "processo_efetivo": efetivo,
            "processo_efetivo_label": obter_label_processo(efetivo),
            "tipo_fita_exigido": obter_tipo_fita_exigido(efetivo),
            "tipo_fita_exigido_label": obter_label_tipo_fita_exigido(efetivo),
            "fator_compactacao": None,
            "compactacao_texto": "Não aplicável" if efetivo else "",
            "usa_resina_impregnacao": True if efetivo else None,
            "processo_salvo_incompativel": incomp,
            "resolvido": bool(efetivo),
            "pendencia": pendencia,
            "aviso_tensao": f"Tensão nominal de {tensao_fmt} (< 6.600 V): disponível VPI ou Impregnação manual.",
            "roteiro": obter_roteiro_processo(efetivo),
        }

    # Fora das faixas definidas (> 6.600 V e != 13.800 V, ex.: 6.601 V, 11.000 V, 13.801 V)
    return {
        "tensao_v": tensao_norm,
        "tensao_formatada": tensao_fmt,
        "faixa": "fora_faixa",
        "obrigatorio": False,
        "opcoes_permitidas": [],
        "opcoes": [],
        "processo_salvo": salvo_valido,
        "processo_salvo_label": obter_label_processo(salvo_valido),
        "processo_efetivo": "",
        "processo_efetivo_label": "",
        "tipo_fita_exigido": "",
        "tipo_fita_exigido_label": "",
        "fator_compactacao": None,
        "compactacao_texto": "",
        "usa_resina_impregnacao": None,
        "processo_salvo_incompativel": bool(salvo_valido),
        "resolvido": False,
        "pendencia": (
            f"Tensão nominal ({tensao_fmt}) fora das faixas definidas pela regra de engenharia "
            "(≤ 6.600 V ou exatamente 13.800 V). Defina a regra aplicável antes de confirmar a isolação principal."
        ),
        "aviso_tensao": f"Tensão nominal de {tensao_fmt} fora das faixas definidas.",
        "roteiro": None,
    }


def validar_processo_para_tensao(
    processo: Any,
    tensao_v: Any,
    *,
    permitir_vazio: bool = True,
) -> tuple[str, str | None]:
    """Valida um valor submetido de `processo_impregnacao` contra a tensão nominal."""
    valor = str(processo or "").strip()
    politica = resolver_politica_impregnacao(tensao_v, processo_salvo=valor)

    if valor and valor not in LABELS_PROCESSO:
        return "", "Processo de impregnação inválido."

    if politica["faixa"] == "13800v_obrigatorio":
        if not valor:
            return ProcessoImpregnacao.RESIN_RICH, None
        if valor != ProcessoImpregnacao.RESIN_RICH:
            return "", "Para tensão nominal de 13.800 V, Resin Rich é o processo obrigatório."
        return ProcessoImpregnacao.RESIN_RICH, None

    if not valor:
        if permitir_vazio:
            return "", None
        return "", politica["pendencia"] or "Selecione o processo de impregnação."

    if not politica["opcoes_permitidas"]:
        return "", politica["pendencia"] or "Tensão nominal não permite selecionar processo de impregnação."

    if valor not in politica["opcoes_permitidas"]:
        permitidos_txt = ", ".join(o["label"] for o in politica["opcoes"])
        return (
            "",
            f"O processo {obter_label_processo(valor)} não é permitido para {politica['tensao_formatada']}. "
            f"Opções permitidas: {permitidos_txt}.",
        )

    return valor, None


def validar_compatibilidade_fita_processo(
    material: Any,
    processo: str | None,
) -> tuple[bool, str | None]:
    """
    Verifica se o material de isolação principal possui a classificação de fita exigida
    pelo processo efetivo (sem usar finalidades legadas).
    """
    processo_limpo = (processo or "").strip()
    if not processo_limpo:
        return False, "Defina o processo de impregnação antes de validar a fita de isolação principal."

    tipo_exigido = obter_tipo_fita_exigido(processo_limpo)
    rotulo_exigido = obter_label_tipo_fita_exigido(processo_limpo)
    rotulo_processo = obter_label_processo(processo_limpo)

    if material is None:
        return False, f"Selecione uma fita de isolação principal ({rotulo_exigido}) para {rotulo_processo}."

    inst = getattr(material, "instancia_especifica", material)
    if isinstance(inst, dict):
        tipo_atual = str(inst.get("tipo_fita_isolante", "") or "").strip()
    else:
        from materiais.models import Fita, Isolacao, eh_fita_isolante_elegivel

        if isinstance(inst, (Isolacao, Fita)) and not eh_fita_isolante_elegivel(inst):
            tipo_atual = ""
        else:
            tipo_atual = (getattr(inst, "tipo_fita_isolante", "") or "").strip()
    nome_mat = (
        inst.get("nome", "Material")
        if isinstance(inst, dict)
        else getattr(inst, "nome", str(inst))
    )

    if not tipo_atual:
        return (
            False,
            f"A fita '{nome_mat}' não está classificada (Prepreg ou Fita de mica seca). "
            f"O processo {rotulo_processo} exige {rotulo_exigido}.",
        )

    if tipo_atual != tipo_exigido:
        rotulo_atual = LABELS_TIPO_FITA_ISOLANTE.get(tipo_atual, tipo_atual)
        return (
            False,
            f"A fita '{nome_mat}' está classificada como {rotulo_atual}, "
            f"mas o processo {rotulo_processo} exige {rotulo_exigido}.",
        )

    return True, None
