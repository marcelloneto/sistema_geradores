"""
Cálculo unificado de camadas, compactação e parede da Isolação Principal.

Compartilhado por `BarraRoebelOndulada` e `BobinaMultiespira` (incluindo Cavalete):
- Espessura nominal aplicada por camada = espessura_nominal_fita / (1 - sobreposicao_fracao)
- Meta nominal antes da compactação:
  - Resin Rich: parede_projeto / 0,65
  - VPI / Impregnação manual: parede_projeto
- Camadas a aplicar = ceil(meta_nominal / espessura_por_camada)
- Espessura nominal aplicada = camadas * espessura_por_camada
- Espessura final estimada:
  - Resin Rich: espessura_nominal_aplicada * 0,65
  - VPI / Impregnação manual: espessura_nominal_aplicada
"""

from __future__ import annotations

from decimal import Decimal, InvalidOperation, ROUND_CEILING
from typing import Any

from cadastros.services.processo_impregnacao import (
    FATOR_COMPACTACAO_RESIN_RICH,
    ProcessoImpregnacao,
    obter_label_processo,
    obter_label_tipo_fita_exigido,
    obter_roteiro_processo,
    obter_tipo_fita_exigido,
    resolver_politica_impregnacao,
    validar_compatibilidade_fita_processo,
)
from calculos.calculos.pendencias_material import referencia_cadastro_material
from materiais.models import Fita, Isolacao, TipoFitaIsolante, eh_fita_isolante_elegivel, rotulo_tipo_fita_isolante


def _to_dec(valor: Any) -> Decimal | None:
    if valor is None or valor == "" or isinstance(valor, bool):
        return None
    if isinstance(valor, Decimal):
        return valor if valor.is_finite() else None
    try:
        dec = Decimal(str(valor).strip().replace(",", "."))
    except (InvalidOperation, ValueError, TypeError):
        return None
    return dec if dec.is_finite() else None


def _ceil_int(valor: Decimal) -> int:
    if valor <= 0:
        return 0
    return int(valor.to_integral_value(rounding=ROUND_CEILING))


def _extrair_tipo_fita(material: Any) -> tuple[str, str]:
    if material is None:
        return "", ""
    inst = getattr(material, "instancia_especifica", material)
    if isinstance(inst, dict):
        codigo = str(inst.get("tipo_fita_isolante") or "").strip()
        label = dict(TipoFitaIsolante.choices).get(codigo, "Não classificada" if not codigo else codigo)
        return codigo, label
    if isinstance(inst, (Isolacao, Fita)) and not eh_fita_isolante_elegivel(inst):
        return "", rotulo_tipo_fita_isolante(inst)
    codigo = (getattr(inst, "tipo_fita_isolante", "") or "").strip()
    label = rotulo_tipo_fita_isolante(inst) or ("Não classificada" if not codigo else codigo)
    return codigo, label


def calcular_camadas_isolacao_principal(
    *,
    parede_projeto_mm: Any,
    espessura_fita_mm: Any,
    sobreposicao_pct: Any,
    material: Any = None,
    processo_impregnacao: str | None = "",
    tensao_v: Any = None,
    processo_efetivo_explicito: str | None = None,
    politica: dict[str, Any] | None = None,
    pela_classificacao_da_fita: bool = False,
) -> dict[str, Any]:
    """
    Calcula camadas, espessura nominal aplicada e espessura final estimada da isolação principal,
    validando política do processo e compatibilidade da fita antes de confirmar o quantitativo.

    - Com processo efetivo válido (`resin_rich`, `vpi` ou `manual`): exige fita classificada e compatível;
      incompatibilidade ou ausência de classificação impede quantitativo confirmado (`confirmado=False`, `n_camadas=0`).
    - Sem processo efetivo resolvido (cadastro legado sem tensão/processo ou tensão fora das faixas):
      registra pendências e, havendo medidas válidas, devolve prévia marcada como `provisorio=True`
      pelo método histórico (sem compactação), sem confirmar o quantitativo.
    """
    if politica is None:
        if processo_efetivo_explicito:
            proc_limpo = str(processo_efetivo_explicito).strip()
            politica = {
                "tensao_v": None,
                "tensao_formatada": "—",
                "faixa": "explicito",
                "obrigatorio": False,
                "opcoes_permitidas": [proc_limpo],
                "opcoes": [{"value": proc_limpo, "label": obter_label_processo(proc_limpo)}],
                "processo_salvo": proc_limpo,
                "processo_salvo_label": obter_label_processo(proc_limpo),
                "processo_efetivo": proc_limpo,
                "processo_efetivo_label": obter_label_processo(proc_limpo),
                "tipo_fita_exigido": obter_tipo_fita_exigido(proc_limpo),
                "tipo_fita_exigido_label": obter_label_tipo_fita_exigido(proc_limpo),
                "processo_salvo_incompativel": False,
                "resolvido": bool(proc_limpo),
                "pendencia": None,
                "aviso_tensao": None,
                "roteiro": obter_roteiro_processo(proc_limpo),
            }
        else:
            politica = resolver_politica_impregnacao(tensao_v, processo_salvo=processo_impregnacao)

    processo_efetivo = (politica.get("processo_efetivo") or "").strip()
    processo_label = politica.get("processo_efetivo_label") or obter_label_processo(processo_efetivo)
    tipo_fita_codigo, tipo_fita_label = _extrair_tipo_fita(material)
    parede_dec = _to_dec(parede_projeto_mm)
    esp_dec = _to_dec(espessura_fita_mm)
    sobrep_dec = _to_dec(sobreposicao_pct)

    pendencias: list[dict[str, Any]] = []
    if pela_classificacao_da_fita:
        processo_efetivo = processo_label = ""
        regra_definida = tipo_fita_codigo in TipoFitaIsolante.values
        tem_compactacao = tipo_fita_codigo == TipoFitaIsolante.PREPREG
    else:
        regra_definida = bool(processo_efetivo)
        tem_compactacao = processo_efetivo == ProcessoImpregnacao.RESIN_RICH

    fator_compactacao = FATOR_COMPACTACAO_RESIN_RICH if tem_compactacao else None
    compactacao_texto = "65%" if tem_compactacao else ("Não aplicável" if regra_definida else "Não definida (provisório)")

    base_saida: dict[str, Any] = {
        "calculavel": False,
        "confirmado": False,
        "provisorio": False,
        "situacao_tecnica": "indisponivel",
        "motivo_tecnico": None,
        "aviso_provisorio": None,
        "motivo_indisponivel": None,
        "processo_impregnacao": processo_efetivo,
        "processo_impregnacao_label": processo_label or ("" if pela_classificacao_da_fita else "Não definido"),
        "processo_salvo": politica.get("processo_salvo") or "",
        "processo_salvo_label": politica.get("processo_salvo_label") or "",
        "tensao_v": politica.get("tensao_v"),
        "tensao_formatada": politica.get("tensao_formatada") or "—",
        "faixa_tensao": politica.get("faixa") or "",
        "processo_obrigatorio": bool(politica.get("obrigatorio")),
        "tipo_fita_exigido": "" if pela_classificacao_da_fita else (politica.get("tipo_fita_exigido") or ""),
        "tipo_fita_exigido_label": "" if pela_classificacao_da_fita else (politica.get("tipo_fita_exigido_label") or ""),
        "tipo_fita_isolante": tipo_fita_codigo,
        "tipo_fita_isolante_label": tipo_fita_label or ("Não classificada" if material is not None else ""),
        "fita_compativel": False,
        "fator_compactacao": fator_compactacao,
        "compactacao_pct": Decimal("65") if tem_compactacao else None,
        "compactacao_texto": compactacao_texto,
        "roteiro_processo": None if pela_classificacao_da_fita else politica.get("roteiro"),
        "parede_projeto_mm": parede_dec,
        "espessura_nominal_fita_mm": esp_dec,
        "sobreposicao_pct": sobrep_dec,
        "espessura_por_camada_mm": None,
        "meta_nominal_mm": None,
        "n_camadas": 0,
        "espessura_nominal_aplicada_mm": None,
        "espessura_final_estimada_mm": None,
        "excedente_parede_mm": None,
        "pendencias": pendencias,
    }

    # 1) Validação de processo + compatibilidade da fita
    if pela_classificacao_da_fita:
        base_saida["fita_compativel"] = regra_definida
        if material is not None and not regra_definida:
            pendencias.append({
                "item": "Isolação Principal",
                "motivo": "Classifique a fita das cabeceiras como Prepreg ou Fita de mica seca.",
                "tipo": "aviso",
            })
    elif not processo_efetivo:
        motivo_proc = politica.get("pendencia") or "Processo de impregnação não definido."
        pendencias.append({
            "item": "Isolação Principal",
            "motivo": motivo_proc,
            "tipo": "aviso",
        })
        if material is not None and not tipo_fita_codigo:
            pendencias.append({
                "item": "Isolação Principal",
                "motivo": "Fita de isolação principal sem classificação (Prepreg ou Fita de mica seca).",
                "tipo": "aviso",
            })
    else:
        compativel, erro_fita = validar_compatibilidade_fita_processo(material, processo_efetivo)
        base_saida["fita_compativel"] = compativel
        if not compativel:
            pendencias.append({
                "item": "Isolação Principal",
                "motivo": erro_fita,
                "tipo": "erro",
            })
            base_saida["motivo_indisponivel"] = erro_fita
            base_saida["situacao_tecnica"] = "indisponivel"
            base_saida["motivo_tecnico"] = erro_fita
            return base_saida

    # 2) Validação de material e parâmetros numéricos
    if material is None:
        motivo = "Material de isolação principal não selecionado."
        pendencias.append({"item": "Isolação Principal", "motivo": motivo, "tipo": "erro"})
        base_saida["motivo_indisponivel"] = motivo
        base_saida["situacao_tecnica"] = "indisponivel"
        base_saida["motivo_tecnico"] = motivo
        return base_saida

    erros_numericos: list[str] = []
    if esp_dec is None or esp_dec <= 0:
        msg_esp = "Espessura nominal da fita (mm) não cadastrada ou inválida."
        erros_numericos.append(msg_esp)
        pendencias.append({
            "item": "Isolação Principal",
            "motivo": msg_esp,
            "tipo": "erro",
            "cadastro_material": referencia_cadastro_material(material, ["espessura_mm"]),
        })

    if parede_dec is None or parede_dec <= 0:
        msg_par = "Parede de isolação de projeto (mm) indisponível ou inválida."
        erros_numericos.append(msg_par)
        pendencias.append({
            "item": "Isolação Principal",
            "motivo": msg_par,
            "tipo": "erro",
        })

    if sobrep_dec is None or sobrep_dec < Decimal("0") or sobrep_dec >= Decimal("100"):
        msg_sob = "Sobreposição da isolação principal deve estar entre 0% (inclusive) e 100% (exclusive)."
        erros_numericos.append(msg_sob)
        pendencias.append({
            "item": "Isolação Principal",
            "motivo": msg_sob,
            "tipo": "erro",
        })

    if erros_numericos:
        msg_num = " ".join(erros_numericos)
        base_saida["motivo_indisponivel"] = msg_num
        base_saida["situacao_tecnica"] = "indisponivel"
        base_saida["motivo_tecnico"] = msg_num
        return base_saida

    # 3) Fórmula unificada em Decimal
    sobrep_frac = sobrep_dec / Decimal("100")
    esp_camada = esp_dec / (Decimal("1") - sobrep_frac)

    if tem_compactacao:
        meta_nominal = parede_dec / FATOR_COMPACTACAO_RESIN_RICH
    else:
        meta_nominal = parede_dec

    camadas = _ceil_int(meta_nominal / esp_camada)
    esp_nominal_aplicada = Decimal(camadas) * esp_camada

    if tem_compactacao:
        esp_final = esp_nominal_aplicada * FATOR_COMPACTACAO_RESIN_RICH
    else:
        esp_final = esp_nominal_aplicada

    excedente = esp_final - parede_dec

    provisorio = not regra_definida
    aviso_provisorio = None
    if provisorio:
        aviso_provisorio = (
            "Cálculo provisório sem compactação. Classifique a fita das cabeceiras para confirmar."
            if pela_classificacao_da_fita
            else "Cálculo provisório (método anterior sem compactação): defina tensão nominal válida, "
                 "processo de impregnação e classificação da fita para confirmar."
        )
    base_saida.update({
        "calculavel": True,
        "confirmado": not provisorio,
        "provisorio": provisorio,
        "situacao_tecnica": "provisorio" if provisorio else "confirmado",
        "motivo_tecnico": aviso_provisorio,
        "aviso_provisorio": aviso_provisorio,
        "espessura_por_camada_mm": esp_camada,
        "meta_nominal_mm": meta_nominal,
        "n_camadas": camadas,
        "espessura_nominal_aplicada_mm": esp_nominal_aplicada,
        "espessura_final_estimada_mm": esp_final,
        "excedente_parede_mm": excedente,
    })
    return base_saida

def calcular_aplicacao_isolacao_principal(
    *,
    material,
    espessura_fita_mm,
    parede_projeto_mm,
    sobreposicao_pct,
    processo_impregnacao,
    tensao_v,
    politica,
    aplicar_fita,
    registrar_pendencia,
    trechos,
    trecho="",
):
    """Calcula um trecho da isolação ou a aplicação compartilhada."""
    nome = f"Isolação Principal — {trecho}" if trecho else "Isolação Principal"
    camadas = calcular_camadas_isolacao_principal(
        parede_projeto_mm=parede_projeto_mm,
        espessura_fita_mm=espessura_fita_mm,
        sobreposicao_pct=sobreposicao_pct,
        material=material,
        processo_impregnacao=processo_impregnacao,
        tensao_v=tensao_v,
        politica=politica,
        pela_classificacao_da_fita=trecho == "Cabeceiras",
    )
    for pendencia in camadas["pendencias"]:
        registrar_pendencia(
            nome, pendencia["motivo"], tipo=pendencia.get("tipo", "erro"),
            cadastro_material=pendencia.get("cadastro_material"),
        )
    if camadas["calculavel"] and (not trecho or any(comprimento > 0 for comprimento, _ in trechos)):
        resultado = aplicar_fita(
            nome_item=nome, fita=material, sobreposicao_pct=sobreposicao_pct,
            n_camadas=Decimal(camadas["n_camadas"]), trechos=trechos, exigir_espessura=True,
        )
    else:
        resultado = {
            "calculavel": False,
            "motivo_indisponivel": camadas["motivo_indisponivel"] or f"Comprimento de aplicação não informado para {nome}.",
            "material": material,
            "metros_barra": Decimal("0"),
            "metros_total": Decimal("0"),
            "metros_total_margem": Decimal("0"),
            "rolos_total": 0,
            "rolos_total_margem": 0,
        }
    if camadas["calculavel"] and not resultado["calculavel"] and not any(comprimento > 0 for comprimento, _ in trechos):
        registrar_pendencia(nome, resultado["motivo_indisponivel"], tipo="erro")

    metadados = {
        chave: valor for chave, valor in camadas.items()
        if chave not in {"calculavel", "motivo_indisponivel", "pendencias", "sobreposicao_pct"}
    }
    metadados["confirmado"] = bool(resultado["calculavel"] and metadados["confirmado"])
    if not resultado["calculavel"]:
        metadados["situacao_tecnica"] = "indisponivel"
        metadados["motivo_tecnico"] = resultado.get("motivo_indisponivel") or metadados.get("motivo_tecnico")
    elif metadados.get("provisorio"):
        metadados["situacao_tecnica"] = "provisorio"
    else:
        metadados["situacao_tecnica"] = "confirmado"
    resultado.update(metadados, trecho_isolacao=trecho)
    if isinstance(resultado.get("base_calculo"), dict):
        resultado["base_calculo"].update(metadados)
    return resultado
