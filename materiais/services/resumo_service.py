"""
Serviço de formatação técnica de materiais:
  - `gerar_resumo_tecnico(material_base)`: resumo compacto para listagens e cards.
  - `obter_campos_tecnicos_exibicao(material_obj)`: lista de campos técnicos formatados para o drawer.
"""

from __future__ import annotations

from decimal import Decimal

from materiais.models import (
    BarraChata,
    Calco,
    Cantoneira,
    Chapa,
    Condutor,
    CordaoPavio,
    Cunha,
    Fita,
    Fixador,
    Isolacao,
    MaterialAuxiliar,
    MaterialSolda,
    ResinaVerniz,
    SensorTemperatura,
    Termorretratil,
    TransmissaoMovimentacao,
    TuboPerfil,
    eh_fita_isolante_elegivel,
    rotulo_tipo_fita_isolante,
)

CAMPOS_BASE_IGNORAR = {
    "id",
    "material_ptr",
    "codigo_material",
    "ncm",
    "grupo_material",
    "codigo_fornecedor",
    "nome",
    "tipo_material",
    "descricao",
    "fornecedor",
    "prioridade",
    "preco",
    "unidade_preco",
    "data_atualizacao_preco",
    "ativo",
    "data_registro",
    "data_atualizacao",
    "requer_mistura",
}


def formatar_numero_br(valor) -> str | None:
    if valor is None:
        return None
    return f"{valor:f}".rstrip("0").rstrip(".").replace(".", ",")


def gerar_resumo_tecnico(material_base) -> str:
    obj = material_base.instancia_especifica

    if isinstance(obj, Condutor):
        partes = [obj.get_material_condutor_display()]
        if obj.forma == Condutor.Forma.REDONDO and obj.diametro_mm:
            partes.append(f"Ø {formatar_numero_br(obj.diametro_mm)} mm")
        elif obj.forma == Condutor.Forma.QUADRADO and obj.lado_mm:
            partes.append(f"Lado {formatar_numero_br(obj.lado_mm)} mm")
        elif obj.largura_mm and obj.altura_mm:
            partes.append(f"{formatar_numero_br(obj.largura_mm)} × {formatar_numero_br(obj.altura_mm)} mm")
        if obj.tipo_isolacao:
            partes.append(obj.tipo_isolacao)
        if obj.classe_termica:
            partes.append(f"Classe {obj.classe_termica}")
        return " • ".join(partes) or obj.get_forma_display()

    if isinstance(obj, Isolacao):
        partes = [obj.get_categoria_display()]
        rotulo_fita = rotulo_tipo_fita_isolante(obj)
        if rotulo_fita:
            partes.append(rotulo_fita)
        if obj.finalidades_texto:
            partes.append(obj.finalidades_texto)
        elif obj.aplicacao:
            partes.append(obj.get_aplicacao_display())
        if obj.substrato:
            partes.append(obj.get_substrato_display())
        if obj.adesivado:
            partes.append(f"Adesivado ({obj.get_tipo_adesivo_display()})")
        if obj.espessura_mm and obj.largura_mm:
            partes.append(f"{formatar_numero_br(obj.espessura_mm)} × {formatar_numero_br(obj.largura_mm)} mm")
        elif obj.espessura_mm:
            partes.append(f"Esp. {formatar_numero_br(obj.espessura_mm)} mm")
        if obj.comprimento_rolo_m:
            partes.append(f"Rolo {formatar_numero_br(obj.comprimento_rolo_m)} m")
        if obj.categoria == Isolacao.Categoria.PAPEL_FILME and obj.metros_por_kg:
            partes.append(f"{formatar_numero_br(obj.metros_por_kg)} m/kg")
        return " • ".join(partes)

    if isinstance(obj, Fita):
        partes = [obj.get_categoria_display()]
        rotulo_fita = rotulo_tipo_fita_isolante(obj)
        if rotulo_fita:
            partes.append(rotulo_fita)
        if obj.finalidades_texto:
            partes.append(obj.finalidades_texto)
        if obj.substrato:
            partes.append(obj.get_substrato_display())
        if obj.adesivada:
            partes.append("Adesivada")
        if obj.espessura_mm and obj.largura_mm:
            partes.append(f"{formatar_numero_br(obj.espessura_mm)} × {formatar_numero_br(obj.largura_mm)} mm")
        elif obj.largura_mm:
            partes.append(f"Larg. {formatar_numero_br(obj.largura_mm)} mm")
        if obj.comprimento_rolo_m:
            partes.append(f"Rolo {formatar_numero_br(obj.comprimento_rolo_m)} m")
        return " • ".join(partes)

    if isinstance(obj, Termorretratil):
        partes = [
            obj.get_propriedade_eletrica_display(),
            obj.get_material_polimero_display(),
            obj.razao_contracao,
        ]
        if obj.diametro_fornecido_mm:
            diam = f"Ø {formatar_numero_br(obj.diametro_fornecido_mm)}"
            if obj.diametro_contraido_mm:
                diam += f" → {formatar_numero_br(obj.diametro_contraido_mm)}"
            partes.append(f"{diam} mm")
        if obj.comprimento_rolo_m and obj.comprimento_rolo_m > 0:
            partes.append(f"Rolo {formatar_numero_br(obj.comprimento_rolo_m)} m")
        if obj.cor:
            partes.append(obj.cor)
        return " • ".join(partes)

    if isinstance(obj, ResinaVerniz):
        finalidades_str = obj.finalidades_texto
        cabecalho = (
            f"{obj.get_categoria_quimica_display()} ({finalidades_str})"
            if finalidades_str
            else obj.get_categoria_quimica_display()
        )
        partes = [cabecalho, obj.get_sistema_componentes_display()]
        if obj.cor:
            partes.append(obj.cor)
        if obj.quantidade_embalagem:
            partes.append(f"Emb. {formatar_numero_br(obj.quantidade_embalagem)} kg/L")
        return " • ".join(partes)

    if isinstance(obj, MaterialSolda):
        partes = [obj.get_familia_liga_display()]
        if obj.norma_aws:
            partes.append(obj.norma_aws)
        if obj.teor_prata_pct:
            partes.append(f"{formatar_numero_br(obj.teor_prata_pct)}% Ag")
        if obj.espessura_mm and obj.largura_mm:
            partes.append(f"{formatar_numero_br(obj.espessura_mm)} × {formatar_numero_br(obj.largura_mm)} mm")
        elif obj.espessura_mm:
            partes.append(f"Ø {formatar_numero_br(obj.espessura_mm)} mm")
        return " • ".join(partes)

    if isinstance(obj, CordaoPavio):
        partes = [obj.get_tipo_display(), obj.get_propriedade_eletrica_display()]
        if obj.diametro_mm:
            partes.append(f"Ø {formatar_numero_br(obj.diametro_mm)} mm")
        return " • ".join(partes)

    if isinstance(obj, (Calco, Cunha)):
        partes = [obj.material_base] if obj.material_base else []
        dims = [formatar_numero_br(d) for d in (obj.espessura_mm, obj.largura_mm, obj.comprimento_mm) if d]
        if dims:
            partes.append(" × ".join(dims) + " mm")
        return " • ".join(partes) or "-"

    if isinstance(obj, SensorTemperatura):
        return f"{obj.get_tipo_sensor_display()} ({obj.get_configuracao_display()}) • {obj.numero_fios} fios"

    if isinstance(obj, MaterialAuxiliar):
        return obj.especificacao_dimensional or obj.get_subtipo_display()

    if isinstance(obj, Chapa):
        partes = [obj.liga_metalica]
        if obj.bitola_comercial:
            partes.append(f"Bitola {obj.bitola_comercial}")
        if obj.espessura_mm:
            partes.append(f"Esp. {formatar_numero_br(obj.espessura_mm)} mm")
        if obj.peso_especifico_kg_m2:
            partes.append(f"{formatar_numero_br(obj.peso_especifico_kg_m2)} kg/m²")
        return " • ".join(partes)

    if isinstance(obj, BarraChata):
        partes = [obj.liga_metalica]
        if obj.bitola_comercial:
            partes.append(obj.bitola_comercial)
        if obj.espessura_mm and obj.largura_mm:
            partes.append(f"{formatar_numero_br(obj.espessura_mm)} × {formatar_numero_br(obj.largura_mm)} mm")
        if obj.peso_linear_kg_m:
            partes.append(f"{formatar_numero_br(obj.peso_linear_kg_m)} kg/m")
        return " • ".join(partes)

    if isinstance(obj, Cantoneira):
        partes = [obj.liga_metalica]
        if obj.bitola_comercial:
            partes.append(obj.bitola_comercial)
        if obj.aba_a_mm and obj.espessura_mm:
            aba_b = obj.aba_b_mm or obj.aba_a_mm
            partes.append(
                f"{formatar_numero_br(obj.aba_a_mm)} × {formatar_numero_br(aba_b)} × {formatar_numero_br(obj.espessura_mm)} mm"
            )
        if obj.peso_linear_kg_m:
            partes.append(f"{formatar_numero_br(obj.peso_linear_kg_m)} kg/m")
        return " • ".join(partes)

    if isinstance(obj, TuboPerfil):
        partes = [obj.get_formato_display(), obj.liga_metalica]
        if obj.bitola_comercial:
            partes.append(obj.bitola_comercial)
        elif obj.diametro_externo_mm:
            dim = f"Ø {formatar_numero_br(obj.diametro_externo_mm)}"
            if obj.espessura_parede_mm:
                dim += f" × {formatar_numero_br(obj.espessura_parede_mm)}"
            partes.append(f"{dim} mm")
        if obj.peso_linear_kg_m:
            partes.append(f"{formatar_numero_br(obj.peso_linear_kg_m)} kg/m")
        return " • ".join(partes)

    if isinstance(obj, Fixador):
        partes = [obj.get_tipo_fixador_display()]
        if obj.rosca_bitola:
            dim = obj.rosca_bitola
            if obj.comprimento_mm:
                dim += f" × {formatar_numero_br(obj.comprimento_mm)} mm"
            partes.append(dim)
        if obj.norma:
            partes.append(obj.norma)
        if obj.classe_resistencia:
            partes.append(f"Cl. {obj.classe_resistencia}")
        return " • ".join(partes)

    if isinstance(obj, TransmissaoMovimentacao):
        partes = [obj.get_subtipo_display()]
        if obj.codigo_referencia:
            partes.append(obj.codigo_referencia)
        if obj.fabricante_marca:
            partes.append(obj.fabricante_marca)
        if obj.dimensoes_especificacao:
            partes.append(obj.dimensoes_especificacao)
        return " • ".join(partes)

    return "-"


def obter_campos_tecnicos_exibicao(material_obj) -> list[dict]:
    """Extrai todos os campos específicos da subclasse com rótulo e valor formatado."""
    obj = material_obj.instancia_especifica
    itens = []

    campos_ocultar = set()
    labels_override: dict[str, str] = {}
    valores_override: dict[str, str] = {}
    if isinstance(obj, Isolacao):
        if obj.categoria != Isolacao.Categoria.PAPEL_FILME:
            campos_ocultar.add("metros_por_kg")
        if not eh_fita_isolante_elegivel(obj):
            if obj.tipo_fita_isolante:
                valores_override["tipo_fita_isolante"] = (
                    f"Não aplicável (valor legado: {obj.get_tipo_fita_isolante_display()})"
                )
            else:
                valores_override["tipo_fita_isolante"] = "Não aplicável"
        elif not obj.tipo_fita_isolante:
            valores_override["tipo_fita_isolante"] = "Não classificada"
    elif isinstance(obj, Fita):
        if not eh_fita_isolante_elegivel(obj):
            if obj.tipo_fita_isolante:
                valores_override["tipo_fita_isolante"] = (
                    f"Não aplicável (valor legado: {obj.get_tipo_fita_isolante_display()})"
                )
            else:
                valores_override["tipo_fita_isolante"] = "Não aplicável"
        elif not obj.tipo_fita_isolante:
            valores_override["tipo_fita_isolante"] = "Não classificada"
    elif isinstance(obj, Condutor):
        if obj.forma == Condutor.Forma.REDONDO:
            campos_ocultar = {
                "largura_mm", "altura_mm", "largura_isolacao_mm", "altura_isolacao_mm",
                "lado_mm", "lado_isolacao_mm",
            }
        elif obj.forma == Condutor.Forma.QUADRADO:
            campos_ocultar = {
                "largura_mm", "altura_mm", "largura_isolacao_mm", "altura_isolacao_mm",
                "diametro_mm", "diametro_isolacao_mm",
            }
        else:
            campos_ocultar = {
                "diametro_mm", "diametro_isolacao_mm",
                "lado_mm", "lado_isolacao_mm",
            }
    elif isinstance(obj, Fixador):
        norma_up = (obj.norma or "").upper()
        is_anel_eixo = "471" in norma_up
        is_anel_furo = "472" in norma_up
        if is_anel_eixo or is_anel_furo:
            campos_ocultar = {"comprimento_mm", "classe_resistencia"}
            labels_override["rosca_bitola"] = (
                "Diâmetro do Furo (mm)" if is_anel_furo else "Diâmetro do Eixo (mm)"
            )
            valores_override["tipo_fixador"] = (
                "Anel Elástico (Furo / Interno)" if is_anel_furo else "Anel Elástico (Eixo / Externo)"
            )
        elif obj.tipo_fixador in (Fixador.TipoFixador.ARRUELA_LISA, Fixador.TipoFixador.ARRUELA_PRESSAO):
            campos_ocultar = {"comprimento_mm", "classe_resistencia"}
        elif obj.tipo_fixador == Fixador.TipoFixador.PORCA:
            campos_ocultar = {"comprimento_mm"}
        elif obj.tipo_fixador == Fixador.TipoFixador.PINO_CHAVETA:
            campos_ocultar = {"classe_resistencia"}
            labels_override["rosca_bitola"] = "Bitola / Dimensão"

    for field in obj._meta.fields:
        if field.name in CAMPOS_BASE_IGNORAR or field.name in campos_ocultar:
            continue

        if field.name in valores_override:
            valor = valores_override[field.name]
        else:
            display_fn = getattr(obj, f"get_{field.name}_display", None)
            if callable(display_fn):
                valor = display_fn()
            else:
                valor = getattr(obj, field.name)

        if field.name in ("finalidade", "aplicacao"):
            continue

        if field.name == "finalidades" and hasattr(obj, "finalidades_display"):
            itens.append({
                "label": labels_override.get(field.name, str(field.verbose_name)),
                "tipo": "badges",
                "valores": obj.finalidades_display,
                "valor": obj.finalidades_texto or "—",
            })
            continue

        if isinstance(valor, bool):
            valor_fmt = "Sim" if valor else "Não"
        elif isinstance(valor, Decimal):
            valor_fmt = formatar_numero_br(valor)
        elif isinstance(valor, list):
            valor_fmt = ", ".join(str(v) for v in valor) if valor else "—"
        elif valor is None or str(valor).strip() == "":
            valor_fmt = "—"
        else:
            valor_fmt = str(valor)

        itens.append({
            "label": labels_override.get(field.name, str(field.verbose_name)),
            "tipo": "texto",
            "valor": valor_fmt,
        })

    return itens
