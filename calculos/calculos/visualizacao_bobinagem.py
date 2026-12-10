from __future__ import annotations

from decimal import Decimal, InvalidOperation
from typing import Any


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
