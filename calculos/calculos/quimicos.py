from __future__ import annotations

import math
import re
from decimal import Decimal, InvalidOperation
from typing import Any


def _attr(obj: Any, name: str, default=None):
    return obj.get(name, default) if isinstance(obj, dict) else getattr(obj, name, default)


def _dec_positivo(val: Any) -> Decimal | None:
    if val is None or val == "" or isinstance(val, bool):
        return None
    try:
        dec = val if isinstance(val, Decimal) else Decimal(str(val).strip().replace(",", "."))
    except (InvalidOperation, TypeError, ValueError):
        return None
    return dec if (dec.is_finite() and dec > 0) else None


def parsear_proporcao_mistura(proporcao: str | None) -> list[Decimal]:
    """Parse weight ratios such as 100:40, 2 : 1, 100/40 or decimal commas."""
    if not proporcao:
        return []
    partes_txt = re.split(r"[:/]", str(proporcao).strip())
    if len(partes_txt) < 2:
        return []
    partes: list[Decimal] = []
    try:
        for texto in partes_txt:
            valor = Decimal(texto.strip().replace(",", "."))
            if not valor.is_finite() or valor <= 0:
                return []
            partes.append(valor)
    except (InvalidOperation, ValueError, TypeError):
        return []
    return partes if len(partes) >= 2 else []


def _ceil_div(numerador: Decimal, denominador: Decimal) -> int | None:
    if denominador <= 0:
        return None
    return int(math.ceil(numerador / denominador)) if numerador > 0 else 0


def _nome_material(material: Any) -> str:
    nome = str(_attr(material, "nome", "") or "")
    codigo = str(_attr(material, "codigo_material", "") or "")
    return nome or codigo or "Componente"


def _coletar_componentes_brutos(material: Any) -> list[Any]:
    relacao = _attr(material, "componentes_mistura", None)
    if relacao is None:
        return []
    if isinstance(relacao, (list, tuple)):
        return list(relacao)
    try:
        return list(relacao.select_related("componente").all())
    except (AttributeError, TypeError):
        try:
            return list(relacao.all())
        except (AttributeError, TypeError):
            return []


def _possui_ciclo_componentes(sistema_id: int | None, componentes_iniciais: list[Any]) -> bool:
    """Detecta ciclo no grafo de ComponenteMistura a partir dos componentes do sistema."""
    if not sistema_id:
        return False
    visitados: set[int] = set()
    fronteira: set[int] = set()
    for item in componentes_iniciais:
        comp = _attr(item, "componente", None)
        cid = _attr(comp, "pk", None) or _attr(comp, "id", None) or _attr(item, "componente_id", None)
        if cid:
            if cid == sistema_id:
                return True
            fronteira.add(cid)

    if not fronteira:
        return False

    try:
        from materiais.models import ComponenteMistura
    except Exception:
        return False

    while fronteira:
        proximos = set(
            ComponenteMistura.objects.filter(sistema_id__in=fronteira).values_list("componente_id", flat=True)
        )
        if sistema_id in proximos:
            return True
        visitados |= fronteira
        fronteira = proximos - visitados
    return False


def validar_mistura_quimica(material: Any) -> dict[str, Any]:
    """
    Valida a integridade técnica dos vínculos de `ComponenteMistura` de um produto químico:
    - Rejeita autorreferência (sistema == componente) e vínculos circulares (ciclos).
    - Rejeita componente faltante ou proporção inválida (<= 0).
    - Rejeita mistura de bases (peso + volume no mesmo sistema).
    - Para base em volume, exige densidade positiva confirmada em todos os componentes.
    """
    if material is None:
        return {
            "valida": True,
            "tem_componentes": False,
            "erro_integridade": False,
            "autorreferencia": False,
            "possui_ciclo": False,
            "pendente_densidade": False,
            "modo_base": "peso",
            "erros": [],
            "avisos": [],
        }

    componentes = _coletar_componentes_brutos(material)
    if not componentes:
        return {
            "valida": True,
            "tem_componentes": False,
            "erro_integridade": False,
            "autorreferencia": False,
            "possui_ciclo": False,
            "pendente_densidade": False,
            "modo_base": "peso",
            "erros": [],
            "avisos": [],
        }

    sistema_id = _attr(material, "pk", None) or _attr(material, "id", None)
    erros: list[str] = []
    avisos: list[str] = []
    autorref = False
    bases: set[str] = set()
    sem_densidade: list[str] = []
    papeis: set[str] = set()

    for item in componentes:
        comp = _attr(item, "componente", None)
        comp_id = _attr(comp, "pk", None) or _attr(comp, "id", None) or _attr(item, "componente_id", None)
        prop_dec = _dec_positivo(_attr(item, "proporcao", None))
        base = str(_attr(item, "tipo_proporcao", "peso") or "peso").strip().lower()
        bases.add(base)
        papel_cod = str(_attr(item, "papel", "") or "").strip()
        if papel_cod:
            papeis.add(papel_cod)

        if comp is None and not comp_id:
            erros.append("Componente faltante na composição da mistura.")
        if prop_dec is None:
            erros.append(f"Proporção inválida para o componente '{_nome_material(comp)}'.")
        if sistema_id and comp_id and sistema_id == comp_id:
            autorref = True
            erros.append(
                f"Autorreferência detectada: o sistema '{_nome_material(material)}' referencia a si mesmo como componente."
            )
        if base == "volume" and comp is not None:
            dens = _dec_positivo(_attr(comp, "densidade_kg_m3", None))
            if dens is None:
                sem_densidade.append(_nome_material(comp))

    possui_ciclo = False
    if not autorref and sistema_id:
        possui_ciclo = _possui_ciclo_componentes(sistema_id, componentes)
        if possui_ciclo:
            erros.append(
                f"Vínculo circular detectado na composição de '{_nome_material(material)}'."
            )

    if len(bases) > 1:
        erros.append(
            "Mistura com bases de proporção incompatíveis (peso e volume misturados no mesmo sistema)."
        )

    modo_base = next(iter(bases)) if len(bases) == 1 else "misto"
    pendente_densidade = bool(modo_base == "volume" and sem_densidade)
    if pendente_densidade:
        erros.append(
            "Proporção por volume sem densidade (kg/m³) confirmada para: "
            + ", ".join(sem_densidade)
            + ". Massas e linhas de compra dos componentes ficam pendentes."
        )

    sist_tipo = str(_attr(material, "sistema_componentes", "") or "")
    if sist_tipo == "bicomponente" and papeis and not ({"base_a", "endurecedor_b"} <= papeis):
        avisos.append(
            "Sistema bicomponente sem os papéis Componente A (Base) e Componente B (Endurecedor) completos."
        )

    erro_integridade = autorref or possui_ciclo or (len(bases) > 1) or any(
        "faltante" in e.lower() or "inválida" in e.lower() for e in erros
    )

    return {
        "valida": len(erros) == 0,
        "tem_componentes": True,
        "erro_integridade": erro_integridade,
        "autorreferencia": autorref,
        "possui_ciclo": possui_ciclo,
        "pendente_densidade": pendente_densidade,
        "modo_base": modo_base,
        "erros": erros,
        "avisos": avisos,
    }


def _serializar_componente(*, material: Any, papel: str, partes: Decimal, soma: Decimal,
                           kg_total: Decimal, kg_margem: Decimal, origem: str,
                           embalagem_kg: Decimal | None = None, nome: str | None = None,
                           codigo: str | None = None, material_id: int | None = None,
                           base_proporcao: str = "peso", densidade_kg_m3: Decimal | None = None) -> dict:
    fracao = partes / soma if soma else Decimal("0")
    kg = kg_total * fracao
    kg_com_margem = kg_margem * fracao
    emb = embalagem_kg
    return {
        "material_id": material_id if material_id is not None else _attr(material, "pk", None) or _attr(material, "id", None),
        "codigo_material": codigo if codigo is not None else _attr(material, "codigo_material", None),
        "nome": nome or _nome_material(material),
        "papel": papel,
        "partes_peso": partes,
        "proporcao": partes,
        "base_proporcao": base_proporcao,
        "densidade_kg_m3": densidade_kg_m3,
        "percentual": fracao * Decimal("100"),
        "kg_total": kg,
        "kg_total_margem": kg_com_margem,
        "embalagem_kg": emb,
        "embalagens_total": _ceil_div(kg, emb) if emb else None,
        "embalagens_total_margem": _ceil_div(kg_com_margem, emb) if emb else None,
        "origem": origem,
    }


def explodir_componentes_quimico_detalhado(
    material: Any,
    kg_total: Decimal,
    kg_total_margem: Decimal,
    embalagem_padrao_kg: Decimal | None = None,
) -> dict[str, Any]:
    """
    Explode um sistema químico em seus componentes comerciais com validação de
    integridade (autorreferência, ciclo, componente faltante) e conversão de
    proporção por volume somente quando houver densidades confirmadas.
    """
    if material is None:
        return {
            "componentes": [],
            "valido": True,
            "componentes_pendentes": False,
            "erro_integridade": False,
            "pendente_densidade": False,
            "motivo_pendencia": None,
            "avisos": [],
            "origem": None,
        }

    validacao = validar_mistura_quimica(material)
    if validacao["tem_componentes"]:
        if not validacao["valida"]:
            return {
                "componentes": [],
                "valido": False,
                "componentes_pendentes": True,
                "erro_integridade": validacao["erro_integridade"],
                "pendente_densidade": validacao["pendente_densidade"],
                "motivo_pendencia": " ".join(validacao["erros"]),
                "avisos": validacao["avisos"],
                "origem": "componentes_mistura",
            }

        componentes_brutos = _coletar_componentes_brutos(material)
        modo_base = validacao["modo_base"]
        registrados: list[tuple[Any, Decimal, Decimal | None]] = []
        for item in componentes_brutos:
            prop = _dec_positivo(_attr(item, "proporcao", None))
            if prop is None:
                continue
            comp = _attr(item, "componente", None)
            if modo_base == "volume":
                dens = _dec_positivo(_attr(comp, "densidade_kg_m3", None))
                # Massa relativa = volume_partes * densidade
                peso_equivalente = prop * dens
                registrados.append((item, peso_equivalente, dens))
            else:
                registrados.append((item, prop, _dec_positivo(_attr(comp, "densidade_kg_m3", None))))

        soma = sum((valor for _, valor, _ in registrados), Decimal("0"))
        resultado = []
        for item, peso_equiv, dens in registrados:
            componente = _attr(item, "componente", None)
            try:
                papel = item.get_papel_display()
            except (AttributeError, TypeError):
                papel = str(_attr(item, "papel", "Componente"))
            embalagem = _attr(componente, "quantidade_embalagem", None) or embalagem_padrao_kg
            embalagem = _dec_positivo(embalagem)
            resultado.append(_serializar_componente(
                material=componente,
                papel=papel,
                partes=peso_equiv,
                soma=soma,
                kg_total=kg_total,
                kg_margem=kg_total_margem,
                origem="componentes_mistura",
                embalagem_kg=embalagem,
                base_proporcao=modo_base,
                densidade_kg_m3=dens,
            ))
        return {
            "componentes": resultado,
            "valido": True,
            "componentes_pendentes": False,
            "erro_integridade": False,
            "pendente_densidade": False,
            "motivo_pendencia": None,
            "avisos": validacao["avisos"],
            "origem": "componentes_mistura",
        }

    partes = parsear_proporcao_mistura(_attr(material, "proporcao_mistura", ""))
    if not partes:
        return {
            "componentes": [],
            "valido": True,
            "componentes_pendentes": False,
            "erro_integridade": False,
            "pendente_densidade": False,
            "motivo_pendencia": None,
            "avisos": [],
            "origem": None,
        }
    soma = sum(partes, Decimal("0"))
    nomes = _nome_material(material).split(" + ") if len(partes) == 2 else []
    papeis_fallback = ["resina", "endurecedor", "aditivo"]
    componentes_txt = [
        _serializar_componente(
            material=None,
            papel=papeis_fallback[min(i, len(papeis_fallback) - 1)],
            partes=valor,
            soma=soma,
            kg_total=kg_total,
            kg_margem=kg_total_margem,
            origem="proporcao_mistura",
            nome=nomes[i].strip() if i < len(nomes) else f"Componente {chr(65 + i)}",
            codigo=None,
            material_id=None,
        )
        for i, valor in enumerate(partes)
    ]
    return {
        "componentes": componentes_txt,
        "valido": True,
        "componentes_pendentes": False,
        "erro_integridade": False,
        "pendente_densidade": False,
        "motivo_pendencia": None,
        "avisos": [],
        "origem": "proporcao_mistura",
    }


def explodir_componentes_quimico(
    material: Any,
    kg_total: Decimal,
    kg_total_margem: Decimal,
    embalagem_padrao_kg: Decimal | None = None,
) -> list[dict]:
    """Return registered mixture parts or infer component shares from the ratio field."""
    return explodir_componentes_quimico_detalhado(
        material,
        kg_total,
        kg_total_margem,
        embalagem_padrao_kg=embalagem_padrao_kg,
    )["componentes"]
