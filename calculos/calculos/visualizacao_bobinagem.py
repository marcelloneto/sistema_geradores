from __future__ import annotations

from decimal import Decimal, InvalidOperation
from typing import Any

from .perfis_ranhura import (
    construir_perfil_ranhura_tipo_1,
    construir_perfil_ranhura_tipo_2,
    eh_ranhura_tipo_1,
    eh_ranhura_tipo_2,
    tem_cota_f_ranhura_tipo_1,
    verificar_interferencia_cunha_tipo_1,
    verificar_interferencia_cunha_tipo_2,
)


def _attr(obj: Any, name: str, default=None):
    if obj is None:
        return default
    if isinstance(obj, dict):
        return obj.get(name, default)
    return getattr(obj, name, default)


def _float(value: Any) -> float:
    try:
        number = float(Decimal(str(value or 0)))
        return number if number == number and abs(number) != float("inf") else 0.0
    except (InvalidOperation, TypeError, ValueError):
        return 0.0


def _condutor_dims(condutor: Any) -> tuple[str, float, float, float, float] | None:
    forma = str(_attr(condutor, "forma", ""))
    if forma == "quadrado":
        nu = _float(_attr(condutor, "lado_mm"))
        isolado = _float(_attr(condutor, "lado_isolacao_mm"))
        if nu <= 0 or isolado <= 0:
            return None
        return forma, nu, nu, isolado, isolado
    if forma == "retangular":
        largura_nua = _float(_attr(condutor, "largura_mm"))
        altura_nua = _float(_attr(condutor, "altura_mm"))
        largura_iso = _float(_attr(condutor, "largura_isolacao_mm"))
        altura_iso = _float(_attr(condutor, "altura_isolacao_mm"))
        if min(largura_nua, altura_nua, largura_iso, altura_iso) <= 0:
            return None
        if largura_nua > largura_iso or altura_nua > altura_iso:
            return None
        return forma, largura_nua, altura_nua, largura_iso, altura_iso
    return None


def _condutor_info(condutor: Any, dims: tuple[str, float, float, float, float]) -> dict:
    forma, nude_w, nude_h, insulated_w, insulated_h = dims
    return {
        "codigo": str(_attr(condutor, "codigo_material", _attr(condutor, "codigo", "")) or ""),
        "nome": str(_attr(condutor, "nome", _attr(condutor, "descricao", "")) or ""),
        "forma": forma,
        "largura_nua_mm": nude_w,
        "altura_nua_mm": nude_h,
        "largura_isolada_mm": insulated_w,
        "altura_isolada_mm": insulated_h,
    }


def _cell(x: float, y: float, dims: tuple[str, float, float, float, float]) -> dict:
    _, nude_w, nude_h, insulated_w, insulated_h = dims
    return {
        "x": x,
        "y": y,
        "width": insulated_w,
        "height": insulated_h,
        "copper_x": x + (insulated_w - nude_w) / 2,
        "copper_y": y + (insulated_h - nude_h) / 2,
        "copper_width": nude_w,
        "copper_height": nude_h,
    }


def _empty_section(position: str, reason: str) -> dict:
    return {
        "posicao": position,
        "valido": False,
        "aviso": reason,
        "largura_mm": 0,
        "altura_mm": 0,
        "paredes_mm": 0,
        "condutores": [],
        "isolacoes": [],
    }


def _multiespiras(calc: Any) -> dict:
    position = "unica"
    if not getattr(calc, "geometria_valida", False):
        return _empty_section(position, getattr(calc, "motivo_geometria_invalida", None) or "Geometria da bobina incompleta.")
    dims = _condutor_dims(getattr(calc, "condutor", None))
    if dims is None:
        return _empty_section(position, "A secao do condutor redondo ou sem dimensoes completas nao pode ser desenhada.")
    n_cond = int(getattr(calc, "n_condutores_espira", 0) or 0)
    n_cols = int(getattr(calc, "n_colunas", 0) or 0)
    n_turns = int(getattr(calc, "n_espiras_bobina", 0) or 0)
    if n_cond <= 0 or n_cols <= 0 or n_turns <= 0 or n_cond % n_cols:
        return _empty_section(position, "A distribuicao calculada nao forma um numero inteiro de linhas por espira.")
    rows_per_turn = n_cond // n_cols
    _, _, cond_h, cond_w_iso, cond_h_iso = dims
    width = _float(getattr(calc, "largura_barra_isolada_mm", 0))
    height = _float(getattr(calc, "altura_barra_isolada_reta_mm", 0))
    wall = _float(getattr(calc, "parede_isolacao_mm", 0))
    iso_espiras = getattr(calc, "iso_espiras", None)
    gap = _float(_attr(iso_espiras, "espessura_mm"))
    if n_turns > 1 and iso_espiras is not None and gap <= 0:
        return _empty_section(position, "O material entre espiras selecionado precisa ter espessura positiva cadastrada.")
    inner_w = _float(getattr(calc, "largura_feixe_mm", 0))
    if min(width, height, inner_w, cond_w_iso, cond_h_iso) <= 0:
        return _empty_section(position, "As dimensoes calculadas da secao sao insuficientes para desenhar.")
    cells = []
    isolations = []
    y = wall
    for turn in range(n_turns):
        for row in range(rows_per_turn):
            for col in range(n_cols):
                cells.append(_cell(wall + col * cond_w_iso, y + row * cond_h_iso, dims))
        y += rows_per_turn * cond_h_iso
        if turn < n_turns - 1 and gap > 0:
            isolations.append({"tipo": "entre_espiras", "x": wall, "y": y, "width": inner_w, "height": gap})
            y += gap
    return {
        "posicao": position,
        "valido": True,
        "aviso": None,
        "tipo_construcao": "multiespiras",
        "condutor": _condutor_info(getattr(calc, "condutor", None), dims),
        "espiras": n_turns,
        "n_condutores": n_cond * n_turns,
        "largura_mm": width,
        "altura_mm": height,
        "paredes_mm": wall,
        "isolacao_principal": getattr(calc, "iso_principal", None) is not None,
        "condutores": cells,
        "isolacoes": isolations,
        "envelope": {
            "x": 0,
            "y": 0,
            "width": width,
            "height": height,
            "inner_x": wall,
            "inner_y": wall,
            "inner_width": inner_w,
            "inner_height": _float(getattr(calc, "altura_feixe_reta_mm", 0)),
        },
        "resumo": {
            "espiras": n_turns,
            "condutores_por_espira": n_cond,
            "colunas": n_cols,
            "linhas_por_espira": rows_per_turn,
            "largura_secao_mm": width,
            "altura_secao_mm": height,
        },
    }


def _roebel(calc: Any, position: str) -> dict:
    if not getattr(calc, "geometria_valida", False):
        return _empty_section(position, getattr(calc, "motivo_geometria_invalida", None) or "Geometria Roebel incompleta.")
    dims = _condutor_dims(getattr(calc, "condutor", None))
    if dims is None:
        return _empty_section(position, "A secao do condutor redondo ou sem dimensoes completas nao pode ser desenhada.")
    n = int(getattr(calc, "n_condutores", 0) or 0)
    construction = getattr(calc, "tipo_construcao", "simples")
    if n < (4 if construction == "dupla" else 2) or n % 2:
        return _empty_section(position, "Roebel simples requer N par >= 2; Roebel dupla requer N par >= 4.")
    wall = _float(getattr(calc, "parede_isolacao_mm", 0))
    width = _float(getattr(calc, "largura_barra_isolada_mm", 0))
    height = _float(getattr(calc, "altura_barra_isolada_reta_mm", 0))
    body_width = _float(getattr(calc, "largura_feixe_mm", 0))
    b = _float(getattr(calc, "largura_condutor_isolado_mm", 0))
    h = _float(getattr(calc, "altura_condutor_isolado_mm", 0))
    t = _float(getattr(calc, "espessura_transposicao_mm", 0))
    col_t = _float(getattr(calc, "espessura_entre_colunas_mm", 0))
    if min(width, height, body_width, b, h) <= 0:
        return _empty_section(position, "As dimensoes calculadas da secao sao insuficientes para desenhar.")

    cells = []
    isolations = []
    y = wall
    end_count = 1 if construction == "simples" else 2
    body_levels = n // 2 - end_count
    x_left = wall
    x_right = wall + b + col_t

    def add_one(x, top):
        cells.append(_cell(x, top, dims))

    def add_pair(top):
        add_one(x_left, top)
        add_one(x_right, top)

    # Upper endpoint group: one conductor in simple; two stacked conductors in double.
    for index in range(end_count):
        add_one(wall + (body_width - b) / 2, y)
        y += h
        if index < end_count - 1:
            if t > 0:
                isolations.append({"tipo": "transposicao", "x": wall, "y": y, "width": body_width, "height": t})
            y += t
    if t > 0:
        isolations.append({"tipo": "transposicao", "x": wall, "y": y, "width": body_width, "height": t})
    y += t

    if col_t > 0:
        isolations.append({
            "tipo": "entre_colunas",
            "x": x_left + b,
            "y": wall,
            "width": col_t,
            "height": height - (2 * wall),
        })
    for _ in range(body_levels):
        add_pair(y)
        y += h

    if t > 0:
        isolations.append({"tipo": "transposicao", "x": wall, "y": y, "width": body_width, "height": t})
    y += t
    for index in range(end_count):
        add_one(wall + (body_width - b) / 2, y)
        y += h
        if index < end_count - 1:
            if t > 0:
                isolations.append({"tipo": "transposicao", "x": wall, "y": y, "width": body_width, "height": t})
            y += t

    if len(cells) != n:
        return _empty_section(position, "A distribuicao Roebel calculada nao corresponde ao total de condutores.")
    if abs(y - (wall + _float(getattr(calc, "altura_feixe_reta_mm", 0))) ) > 0.02:
        return _empty_section(position, "A distribuicao Roebel nao fecha com a altura reta calculada.")

    return {
        "posicao": position,
        "valido": True,
        "aviso": None,
        "tipo_construcao": construction,
        "condutor": _condutor_info(getattr(calc, "condutor", None), dims),
        "espiras": 1,
        "n_condutores": n,
        "largura_mm": width,
        "altura_mm": height,
        "paredes_mm": wall,
        "isolacao_principal": getattr(calc, "iso_principal", None) is not None,
        "condutores": cells,
        "isolacoes": isolations,
        "envelope": {
            "x": 0,
            "y": 0,
            "width": width,
            "height": height,
            "inner_x": wall,
            "inner_y": wall,
            "inner_width": body_width,
            "inner_height": _float(getattr(calc, "altura_feixe_reta_mm", 0)),
        },
        "resumo": {
            "espiras": 1,
            "condutores": n,
            "variante": construction,
            "largura_secao_mm": width,
            "altura_secao_reta_mm": _float(getattr(calc, "altura_feixe_reta_mm", 0)),
            "espessura_transposicao_mm": t,
            "espessura_entre_colunas_mm": col_t,
        },
    }


def construir_visualizacao_bobinagem(calculos: dict) -> dict:
    if not calculos or calculos.get("status") != "ok":
        return {"valido": False, "aviso": "Preencha os dados de bobinagem para gerar a secao.", "secoes": []}
    if calculos.get("is_multiespira"):
        calc = calculos.get("fundo") or calculos.get("topo")
        sec = _multiespiras(calc) if calc is not None else _empty_section("unica", "Dados da bobina ausentes.")
        return {"tipo": "multiespiras", "valido": sec["valido"], "espiras": sec.get("espiras", 0), "aviso": sec.get("aviso"), "secoes": [sec]}

    fundo, topo = calculos.get("fundo"), calculos.get("topo")
    if calculos.get("barras_iguais") and (fundo or topo):
        candidates = [("compartilhada", fundo or topo)]
    else:
        candidates = [(pos, calc) for pos, calc in (("fundo", fundo), ("topo", topo)) if calc is not None]
    sections = [_roebel(calc, pos) for pos, calc in candidates]
    valid = bool(sections) and all(sec["valido"] for sec in sections)
    warnings = [sec["aviso"] for sec in sections if sec.get("aviso")]
    return {
        "tipo": "roebel",
        "valido": valid,
        "espiras": 1,
        "aviso": " ".join(warnings) if warnings else None,
        "secoes": sections,
    }


def _ler_atributo_numerico(obj: Any, name: str) -> float:
    return _float(_attr(obj, name))


def _agrupamento_calcos(perifericos: Any) -> dict[str, list[dict]]:
    grupos: dict[str, list[dict]] = {"fundo": [], "meio": [], "topo": []}
    if perifericos is None:
        return grupos
    manager = _attr(perifericos, "calcos_ranhura")
    if manager is None:
        return grupos
    try:
        registros = manager.all()
    except Exception:
        registros = manager if isinstance(manager, (list, tuple)) else []
    for item in registros:
        posicao = str(_attr(item, "posicao", ""))
        if posicao not in grupos:
            continue
        espessura = _ler_atributo_numerico(item, "espessura_mm")
        quantidade = int(_float(_attr(item, "quantidade", 1)))
        grupos[posicao].append({
            "id": _attr(item, "pk", _attr(item, "id")),
            "posicao": posicao,
            "ordem": int(_float(_attr(item, "ordem", 0))),
            "espessura_mm": espessura,
            "quantidade": quantidade,
            "total_mm": espessura * quantidade,
        })
    for itens in grupos.values():
        itens.sort(key=lambda item: (item["ordem"], item["id"] or 0))
    return grupos


def _definir_cunha(geo: Any, slot_top_y: float, largura_slot: float) -> dict | None:
    tipo = str(_attr(geo, "tipo_calco", "") or "")
    tipo = {
        "calco1": "trapezoidal",
        "calco2": "hexagonal",
        "calco3": "retangular",
        "calco4": "oblongo",
    }.get(tipo, tipo)
    a = _ler_atributo_numerico(geo, "calco_a")
    b = _ler_atributo_numerico(geo, "calco_b")
    c = _ler_atributo_numerico(geo, "calco_c")
    comprimento = _ler_atributo_numerico(geo, "calco_d")
    centro = largura_slot / 2

    if tipo == "trapezoidal":
        largura_base, largura_topo, altura = a, b, c
        if min(largura_base, largura_topo, altura) <= 0:
            return None
        y = slot_top_y - altura
        pontos = [
            {"x": centro - largura_topo / 2, "y": y},
            {"x": centro + largura_topo / 2, "y": y},
            {"x": centro + largura_base / 2, "y": slot_top_y},
            {"x": centro - largura_base / 2, "y": slot_top_y},
        ]
        largura = max(largura_base, largura_topo)
    elif tipo == "hexagonal":
        largura_maxima, largura_faces, altura = a, b, c
        if min(largura_maxima, largura_faces, altura) <= 0 or largura_faces > largura_maxima:
            return None
        y = slot_top_y - altura
        meio = y + altura / 2
        pontos = [
            {"x": centro - largura_faces / 2, "y": y},
            {"x": centro + largura_faces / 2, "y": y},
            {"x": centro + largura_maxima / 2, "y": meio},
            {"x": centro + largura_faces / 2, "y": slot_top_y},
            {"x": centro - largura_faces / 2, "y": slot_top_y},
            {"x": centro - largura_maxima / 2, "y": meio},
        ]
        largura = largura_maxima
    elif tipo == "retangular":
        largura, altura = a, b
        if min(largura, altura) <= 0:
            return None
        y = slot_top_y - altura
        pontos = [
            {"x": centro - largura / 2, "y": y},
            {"x": centro + largura / 2, "y": y},
            {"x": centro + largura / 2, "y": slot_top_y},
            {"x": centro - largura / 2, "y": slot_top_y},
        ]
    elif tipo == "oblongo":
        largura, altura, raio = a, b, c
        if min(largura, altura, raio) <= 0 or raio > min(largura / 2, altura / 2):
            return None
        y = slot_top_y - altura
        pontos = []
    else:
        return None

    return {
        "tipo": tipo,
        "largura_mm": largura,
        "altura_mm": altura,
        "comprimento_mm": comprimento,
        "raio_mm": c if tipo == "oblongo" else 0,
        "x_mm": centro - largura / 2,
        "y_mm": y,
        "pontos": pontos,
        "base_mm": a,
        "topo_mm": b,
    }


def anexar_enchimento_ranhura(
    visualizacao: dict | None,
    geometria: Any,
    perifericos: Any = None,
) -> dict | None:
    if not isinstance(visualizacao, dict):
        return visualizacao
    resultado = dict(visualizacao)
    if geometria is None:
        resultado["enchimento_ranhura"] = {
            "valido": False,
            "aviso": "Cadastre a geometria da ranhura e a cunha na m\u00e1quina.",
        }
        return resultado

    tipo_canal = str(_attr(geometria, "tipo_canal", "duplo") or "duplo")
    tipo_ranhura = str(_attr(geometria, "tipo_ranhura", "") or "ranhura1")
    secoes = resultado.get("secoes") or []

    eh_tipo_1 = eh_ranhura_tipo_1(tipo_ranhura)
    eh_tipo_2 = eh_ranhura_tipo_2(tipo_ranhura)
    cota_f = _attr(geometria, "ranhura_f")
    tipo_1_com_encaixe = eh_tipo_1 and tem_cota_f_ranhura_tipo_1(cota_f)
    contorno_ranhura = None
    largura_encaixe = None

    if eh_tipo_2 or tipo_1_com_encaixe:
        cotas = {
            campo: _attr(geometria, campo)
            for campo in ("ranhura_a", "ranhura_b", "ranhura_c", "ranhura_d", "ranhura_e")
        }
        perfil = (
            construir_perfil_ranhura_tipo_1(**cotas, ranhura_f=cota_f)
            if tipo_1_com_encaixe
            else construir_perfil_ranhura_tipo_2(**cotas)
        )
        if not perfil["valido"]:
            resultado["enchimento_ranhura"] = {
                "valido": False,
                "aviso": perfil["aviso"],
                "tipo_ranhura": tipo_ranhura,
            }
            return resultado
        if tipo_canal not in ("cheia", "duplo"):
            resultado["enchimento_ranhura"] = {
                "valido": False,
                "aviso": "Selecione canal cheio ou duplo na geometria da m\u00e1quina.",
                "tipo_ranhura": tipo_ranhura,
            }
            return resultado
        altura_total = perfil["altura_total_mm"]
        largura = perfil["largura_mm"]
        altura_util = perfil["altura_util_mm"]
        altura_ombro = perfil["altura_ombro_mm"]
        largura_boca = perfil["largura_boca_mm"]
        altura_ombro_cadastrada = perfil["abertura_mm"]
        inicio_util_y = perfil["inicio_util_y_mm"]
        largura_encaixe = perfil.get("largura_encaixe_mm")
        contorno_ranhura = perfil["contorno_ranhura"]
    else:
        altura_total = _ler_atributo_numerico(geometria, "ranhura_a")
        largura = _ler_atributo_numerico(geometria, "ranhura_b")
        altura_util = _ler_atributo_numerico(geometria, "ranhura_c")
        altura_ombro_cadastrada = _ler_atributo_numerico(geometria, "ranhura_d")
        largura_boca_cadastrada = _ler_atributo_numerico(geometria, "ranhura_e")
        if min(altura_total, largura, altura_util) <= 0 or altura_total <= altura_util:
            resultado["enchimento_ranhura"] = {
                "valido": False,
                "aviso": "Informe A, B e C da ranhura; A deve ser maior que C.",
            }
            return resultado
        if tipo_canal not in ("cheia", "duplo"):
            resultado["enchimento_ranhura"] = {"valido": False, "aviso": "Selecione canal cheio ou duplo na geometria da m\u00e1quina."}
            return resultado
        if altura_ombro_cadastrada < 0 or altura_ombro_cadastrada > altura_total:
            resultado["enchimento_ranhura"] = {
                "valido": False,
                "aviso": "A medida D do ressalto deve estar entre zero e A.",
            }
            return resultado
        if largura_boca_cadastrada < 0:
            resultado["enchimento_ranhura"] = {
                "valido": False,
                "aviso": "A largura E da boca da ranhura deve ser positiva ou ficar vazia.",
            }
            return resultado
        altura_ombro = altura_ombro_cadastrada if altura_ombro_cadastrada > 0 else altura_total - altura_util
        largura_boca = largura_boca_cadastrada if largura_boca_cadastrada > 0 else largura
        inicio_util_y = altura_total - altura_util

    cunha = _definir_cunha(geometria, altura_ombro, largura)
    if cunha is None:
        resultado["enchimento_ranhura"] = {
            "valido": False,
            "aviso": "Preencha o formato e as dimens\u00f5es da cunha na aba Geom\u00e9tricos.",
            "tipo_ranhura": tipo_ranhura,
        }
        return resultado

    por_posicao = {str(sec.get("posicao")): sec for sec in secoes}
    secao_base = (
        por_posicao.get("unica")
        or por_posicao.get("compartilhada")
        or (secoes[0] if secoes else None)
    )
    if tipo_canal == "cheia":
        pernas_secoes = [("unica", por_posicao.get("fundo") or por_posicao.get("topo") or secao_base)]
    else:
        topo_secao = por_posicao.get("topo") or por_posicao.get("compartilhada") or secao_base
        fundo_secao = por_posicao.get("fundo") or por_posicao.get("compartilhada") or secao_base
        pernas_secoes = [("superior", topo_secao), ("inferior", fundo_secao)]

    if not pernas_secoes or any(not sec or not sec.get("valido") or not sec.get("envelope") for _, sec in pernas_secoes):
        resultado["enchimento_ranhura"] = {
            "valido": False,
            "aviso": "A secao calculada da bobina ou barra esta incompleta.",
        }
        return resultado

    grupos = _agrupamento_calcos(perifericos)
    alturas = {
        pos: sum(item["total_mm"] for item in itens)
        for pos, itens in grupos.items()
    }
    altura_pernas = [float(sec.get("altura_mm", 0)) for _, sec in pernas_secoes]
    altura_empilhada = sum(altura_pernas) + alturas["fundo"] + alturas["topo"]
    if tipo_canal == "duplo":
        altura_empilhada += alturas["meio"]
    alturas_livres = altura_util - altura_empilhada

    componentes: list[dict] = []
    cursor = altura_total

    def add_calcos(posicao: str) -> None:
        nonlocal cursor
        for item in grupos[posicao]:
            cursor -= item["total_mm"]
            componentes.append({
                "tipo": "calco",
                **item,
                "x_mm": 0,
                "y_mm": cursor,
                "largura_mm": largura,
                "altura_desenho_mm": item["total_mm"],
            })

    def add_perna(label: str, secao: dict) -> None:
        nonlocal cursor
        leg_w = float(secao.get("largura_mm", 0))
        leg_h = float(secao.get("altura_mm", 0))
        cursor -= leg_h
        componentes.append({
            "tipo": "perna",
            "posicao": label,
            "x_mm": (largura - leg_w) / 2,
            "y_mm": cursor,
            "largura_mm": leg_w,
            "altura_desenho_mm": leg_h,
            "secao": secao,
        })

    add_calcos("fundo")
    if len(pernas_secoes) == 1:
        add_perna(pernas_secoes[0][0], pernas_secoes[0][1])
    else:
        add_perna("inferior", pernas_secoes[1][1])
        add_calcos("meio")
        add_perna("superior", pernas_secoes[0][1])
    add_calcos("topo")

    avisos = []
    if alturas_livres < -0.01:
        avisos.append("Bobinas, barras e cal\u00e7os excedem a altura \u00fatil C.")
    elif alturas_livres > 0.01:
        avisos.append("H\u00e1 altura \u00fatil C sem componentes informados.")
    if tipo_canal == "cheia" and grupos["meio"]:
        avisos.append("Cal\u00e7os de meio est\u00e3o cadastrados, mas o canal cheio possui uma \u00fanica perna.")
    if eh_tipo_2:
        aviso_cunha_t2 = verificar_interferencia_cunha_tipo_2(
            cunha,
            largura_b=largura,
            altura_rampas=altura_ombro,
            largura_boca_e=largura_boca,
        )
        if aviso_cunha_t2:
            avisos.append(aviso_cunha_t2)
    elif largura_encaixe is not None:
        aviso_cunha = verificar_interferencia_cunha_tipo_1(
            cunha, largura_b=largura, altura_encaixe=altura_ombro,
            largura_boca_e=largura_boca, largura_encaixe_f=largura_encaixe,
        )
        if aviso_cunha:
            avisos.append(aviso_cunha)
    elif cunha["largura_mm"] > largura:
        avisos.append("A cunha ultrapassa a largura B da ranhura; a geometria foi mantida.")
    larguras_pernas = [float(sec.get("largura_mm", 0)) for _, sec in pernas_secoes]
    if any(largura_perna > largura + 0.01 for largura_perna in larguras_pernas):
        avisos.append("A largura externa isolada da bobina/barra excede B.")
    elif any(largura_perna >= largura - 0.01 for largura_perna in larguras_pernas):
        avisos.append("A bobina/barra ocupa praticamente toda a largura B; não há folga lateral visível.")
    if not eh_tipo_2 and not tipo_1_com_encaixe and altura_ombro_cadastrada > 0 and abs(altura_ombro_cadastrada - (altura_total - altura_util)) > 0.01:
        avisos.append("A medida D difere de A - C; confira a altura do ressalto superior.")
    if abs(cunha["altura_mm"] - (altura_total - altura_util)) > 0.01:
        avisos.append("A altura da cunha difere do acrescimo A - C da ranhura.")
    if cunha["comprimento_mm"] <= 0:
        avisos.append("Informe L, comprimento da cunha; ele n\u00e3o altera o corte transversal.")

    if eh_tipo_1 and not tipo_1_com_encaixe:
        avisos.append("Informe a largura do encaixe (F) para desenhar as rampas e os ombros do Tipo 1.")
        x_boca_esquerda = (largura - largura_boca) / 2
        x_boca_direita = (largura + largura_boca) / 2
        contorno_ranhura = [
            {"x": x_boca_esquerda, "y": 0},
            {"x": 0, "y": altura_ombro},
            {"x": 0, "y": altura_total},
            {"x": largura, "y": altura_total},
            {"x": largura, "y": altura_ombro},
            {"x": x_boca_direita, "y": 0},
        ]

    maquina_obj = _attr(geometria, "maquina", None)
    maquina_nome = (
        str(_attr(maquina_obj, "numero_serie", "") or "").strip()
        or (str(maquina_obj).strip() if maquina_obj is not None else "")
        or None
    )

    resultado["enchimento_ranhura"] = {
        "valido": True,
        "aviso": " ".join(avisos) if avisos else None,
        "maquina_nome": maquina_nome,
        "tipo_ranhura": tipo_ranhura,
        "tipo_canal": tipo_canal,
        "altura_total_mm": altura_total,
        "largura_mm": largura,
        "altura_util_mm": altura_util,
        "abertura_mm": altura_ombro_cadastrada,
        "altura_ombro_mm": altura_ombro,
        "largura_boca_mm": largura_boca,
        **({"largura_encaixe_mm": largura_encaixe} if largura_encaixe is not None else {}),
        "inicio_util_y_mm": inicio_util_y,
        "altura_livre_mm": alturas_livres,
        "altura_empilhada_mm": altura_empilhada,
        "cunha": cunha,
        "contorno_ranhura": contorno_ranhura,
        "grupos_calcos": grupos,
        "componentes": componentes,
    }
    return resultado
