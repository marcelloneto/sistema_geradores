"""
Validação e geração de perfis geométricos parametrizados de ranhura em milímetros.

Os perfis Tipo 1 e Tipo 2 compartilham a validação entre o motor de visualização
e o cadastro geométrico do Prontuário de Máquinas.
"""

from __future__ import annotations

from decimal import Decimal, InvalidOperation
from math import hypot
from typing import Any

TOLERANCIA_RANHURA_MM = Decimal("0.01")


def eh_ranhura_tipo_1(tipo_ranhura: Any) -> bool:
    return str(tipo_ranhura or "").strip().lower() in ("", "ranhura1", "1")


def tem_cota_f_ranhura_tipo_1(valor: Any) -> bool:
    medida, invalida = _parse_medida_opcional(valor)
    return invalida or medida not in (None, 0)


def eh_ranhura_tipo_2(tipo_ranhura: Any) -> bool:
    return str(tipo_ranhura or "").strip().lower() in ("ranhura2", "2")


def _parse_medida_opcional(valor: Any) -> tuple[Decimal | None, bool]:
    """
    Converte uma medida opcional em `Decimal` finito.
    Retorna `(valor, invalido)` diferenciando ausência `(None, False)` de erro
    de formato/não finito `(None, True)` e de zero explícito `(Decimal("0"), False)`.
    """
    if valor is None:
        return None, False
    if isinstance(valor, bool):
        return None, True
    if isinstance(valor, Decimal):
        return (valor, False) if valor.is_finite() else (None, True)
    texto = str(valor).strip().replace(",", ".")
    if not texto:
        return None, False
    try:
        numero = Decimal(texto)
    except (InvalidOperation, TypeError, ValueError):
        return None, True
    if not numero.is_finite():
        return None, True
    return numero, False


def _add_err(erros: dict[str, list[str]], campo: str, msg: str) -> None:
    erros.setdefault(campo, []).append(msg)


def _validar_corpo_ranhura(
    ranhura_a: Any, ranhura_b: Any, ranhura_c: Any, *,
    tipo: int, exigir_obrigatorios: bool,
) -> tuple[dict[str, list[str]], Decimal | None, Decimal | None, Decimal | None]:
    erros: dict[str, list[str]] = {}
    a, a_inv = _parse_medida_opcional(ranhura_a)
    b, b_inv = _parse_medida_opcional(ranhura_b)
    c, c_inv = _parse_medida_opcional(ranhura_c)
    for campo, val, inv, rotulo in (
        ("ranhura_a", a, a_inv, "A altura total (A)"),
        ("ranhura_b", b, b_inv, "A largura do corpo (B)"),
        ("ranhura_c", c, c_inv, "A altura útil (C)"),
    ):
        if inv:
            _add_err(erros, campo, f"{rotulo} deve ser um número finito válido.")
        elif val is None:
            if exigir_obrigatorios:
                _add_err(erros, campo, f"Informe {rotulo.lower()} para o Tipo {tipo}.")
        elif val <= 0:
            _add_err(erros, campo, f"{rotulo} deve ser maior que zero.")
    if a is not None and c is not None and a > 0 and c > 0 and a <= c:
        _add_err(erros, "ranhura_a", "A altura total (A) deve ser maior que a altura útil (C).")
    return erros, a, b, c


def validar_cotas_ranhura_tipo_1(
    *,
    ranhura_a: Any = None,
    ranhura_b: Any = None,
    ranhura_c: Any = None,
    ranhura_d: Any = None,
    ranhura_e: Any = None,
    ranhura_f: Any = None,
    exigir_obrigatorios: bool = True,
) -> dict[str, list[str]]:
    """Valida o perfil Tipo 1 com ombros. E e D podem ser inferidas de B e A − C."""
    erros, a, b, c = _validar_corpo_ranhura(
        ranhura_a, ranhura_b, ranhura_c, tipo=1, exigir_obrigatorios=exigir_obrigatorios,
    )
    d, d_inv = _parse_medida_opcional(ranhura_d)
    e, e_inv = _parse_medida_opcional(ranhura_e)
    f, f_inv = _parse_medida_opcional(ranhura_f)

    if e_inv or (e is not None and e < 0):
        _add_err(erros, "ranhura_e", "Informe uma largura da boca (E) positiva ou deixe vazia para usar B.")
    if d_inv or (d is not None and d < 0):
        _add_err(erros, "ranhura_d", "Informe uma altura do encaixe (D) positiva ou deixe vazia para usar A − C.")
    elif d and a is not None and c is not None and a > c > 0:
        if abs(d - (a - c)) > TOLERANCIA_RANHURA_MM:
            _add_err(erros, "ranhura_d", "A altura do encaixe (D) deve ser igual a A − C (tolerância de 0,01 mm).")
    if f_inv or (f is not None and f < 0):
        _add_err(erros, "ranhura_f", "A largura do encaixe (F) deve ser um número positivo.")
    elif not f:
        if exigir_obrigatorios:
            _add_err(erros, "ranhura_f", "Informe a largura do encaixe (F) para o Tipo 1.")
    elif f <= max(b or 0, e or 0):
        _add_err(erros, "ranhura_f", "A largura do encaixe (F) deve ser maior que B e E no Tipo 1.")
    return erros


def construir_perfil_ranhura_tipo_1(
    *,
    ranhura_a: Any,
    ranhura_b: Any,
    ranhura_c: Any,
    ranhura_d: Any = None,
    ranhura_e: Any = None,
    ranhura_f: Any = None,
) -> dict[str, Any]:
    erros = validar_cotas_ranhura_tipo_1(
        ranhura_a=ranhura_a, ranhura_b=ranhura_b, ranhura_c=ranhura_c,
        ranhura_d=ranhura_d, ranhura_e=ranhura_e, ranhura_f=ranhura_f,
    )
    if erros:
        return _perfil_invalido(erros)

    a, _ = _parse_medida_opcional(ranhura_a)
    b, _ = _parse_medida_opcional(ranhura_b)
    c, _ = _parse_medida_opcional(ranhura_c)
    d, _ = _parse_medida_opcional(ranhura_d)
    e, _ = _parse_medida_opcional(ranhura_e)
    f, _ = _parse_medida_opcional(ranhura_f)
    assert a is not None and b is not None and c is not None and f is not None
    e = e or b
    h = a - c
    # A boca fica em y = 0; os dois degraus F → B ficam no início da altura útil C.
    contorno = (
        ((b - e) / 2, 0), ((b - f) / 2, h), (0, h), (0, a),
        (b, a), (b, h), ((b + f) / 2, h), ((b + e) / 2, 0),
    )
    return {
        "valido": True,
        "aviso": None,
        "erros": {},
        "altura_total_mm": float(a),
        "largura_mm": float(b),
        "altura_util_mm": float(c),
        "altura_ombro_mm": float(h),
        "inicio_util_y_mm": float(h),
        "largura_boca_mm": float(e),
        "largura_encaixe_mm": float(f),
        "abertura_mm": float(d or h),
        "contorno_ranhura": [{"x": float(x), "y": float(y)} for x, y in contorno],
    }


def verificar_interferencia_cunha_tipo_1(
    cunha: dict[str, Any], *, largura_b: float, altura_encaixe: float,
    largura_boca_e: float, largura_encaixe_f: float,
) -> str | None:
    """Compara a cunha centralizada e apoiada nos ombros com as rampas E → F."""
    tol = float(TOLERANCIA_RANHURA_MM)
    y_topo = cunha["y_mm"]
    if y_topo < -tol:
        return "A cunha ultrapassa o plano superior da boca da ranhura Tipo 1."

    inclinacao = (largura_encaixe_f - largura_boca_e) / (2 * altura_encaixe)
    if cunha["pontos"]:
        centro = largura_b / 2
        alcance = max(abs(p["x"] - centro) - inclinacao * p["y"] for p in cunha["pontos"])
    else:
        # O oblongo é um retângulo de cantos arredondados. A projeção na normal
        # da rampa soma o alcance do retângulo interno e o raio projetado.
        raio = cunha["raio_mm"]
        alcance = (
            cunha["largura_mm"] / 2 - raio
            - inclinacao * (y_topo + raio)
            + raio * hypot(1, inclinacao)
        )
    if alcance > largura_boca_e / 2 + tol:
        return "A cunha interfere nas rampas inclinadas da ranhura Tipo 1."
    return None


def validar_cotas_ranhura_tipo_2(
    *,
    ranhura_a: Any = None,
    ranhura_b: Any = None,
    ranhura_c: Any = None,
    ranhura_d: Any = None,
    ranhura_e: Any = None,
    exigir_obrigatorios: bool = True,
) -> dict[str, list[str]]:
    """
    Valida as cotas A, B, C, D (opcional) e E da Ranhura Tipo 2.

    - Quando `exigir_obrigatorios=True` (renderização/exportação do enchimento):
      exige A, B, C > 0, A > C, E preenchida com 0 < E < B, e D (quando informada)
      positiva e compatível com A − C (tolerância de 0,01 mm).
    - Quando `exigir_obrigatorios=False` (salvamento parcial por seção):
      permite conservar campos ainda em branco, mas rejeita valores negativos/zero
      e quaisquer medidas informadas que conflitem entre si.
    """
    erros, a, b, c = _validar_corpo_ranhura(
        ranhura_a, ranhura_b, ranhura_c, tipo=2, exigir_obrigatorios=exigir_obrigatorios,
    )
    d, d_inv = _parse_medida_opcional(ranhura_d)
    e, e_inv = _parse_medida_opcional(ranhura_e)

    # Largura da boca E (0 < E < B; obrigatória na visualização do Tipo 2)
    if e_inv:
        _add_err(erros, "ranhura_e", "A largura da boca (E) deve ser um número finito válido.")
    elif e is None:
        if exigir_obrigatorios:
            _add_err(erros, "ranhura_e", "Informe a largura da boca (E) para o Tipo 2.")
    elif e <= 0:
        _add_err(erros, "ranhura_e", "A largura da boca (E) deve ser maior que zero para o Tipo 2.")
    elif b is not None and b > 0 and e >= b:
        _add_err(
            erros,
            "ranhura_e",
            "A largura da boca (E) deve ser menor que a largura do corpo (B) no Tipo 2.",
        )

    # Altura das rampas D (opcional; quando informada deve ser > 0 e igual a A − C ± 0,01 mm)
    if d_inv:
        _add_err(erros, "ranhura_d", "A altura das rampas (D) deve ser um número finito válido.")
    elif d is not None:
        if d <= 0:
            _add_err(
                erros,
                "ranhura_d",
                "A altura das rampas (D) deve ser maior que zero quando informada (ou deixe vazia para usar A − C).",
            )
        elif a is not None and c is not None and a > 0 and c > 0 and a > c:
            esperado = a - c
            if abs(d - esperado) > TOLERANCIA_RANHURA_MM:
                _add_err(
                    erros,
                    "ranhura_d",
                    f"A altura das rampas (D = {d:f} mm) é incompatível com A − C ({esperado:f} mm, tolerância de 0,01 mm).",
                )

    return erros


def validar_salvamento_cotas_ranhura(
    tipo_ranhura: Any, *, ranhura_f: Any = None, **cotas: Any,
) -> dict[str, list[str]]:
    if eh_ranhura_tipo_2(tipo_ranhura):
        return validar_cotas_ranhura_tipo_2(**cotas, exigir_obrigatorios=False)
    if eh_ranhura_tipo_1(tipo_ranhura) and tem_cota_f_ranhura_tipo_1(ranhura_f):
        return validar_cotas_ranhura_tipo_1(
            **cotas, ranhura_f=ranhura_f, exigir_obrigatorios=False,
        )
    return {}


def _perfil_invalido(erros: dict[str, list[str]]) -> dict[str, Any]:
    return {
        "valido": False,
        "aviso": " ".join(msg for lista in erros.values() for msg in lista),
        "erros": erros,
    }


def construir_perfil_ranhura_tipo_2(
    *,
    ranhura_a: Any,
    ranhura_b: Any,
    ranhura_c: Any,
    ranhura_d: Any = None,
    ranhura_e: Any = None,
) -> dict[str, Any]:
    """
    Valida as medidas do Tipo 2 e gera o contorno aberto em milímetros no sistema
    de coordenadas do DTO (`y = 0` no plano da boca, `y = A` no fundo):

        (x_esq, 0) → (0, y_rampa) → (0, A) → (B, A) → (B, y_rampa) → (x_dir, 0)

    onde `x_esq = (B - E) / 2`, `x_dir = (B + E) / 2` e `y_rampa = A - C`.
    """
    erros = validar_cotas_ranhura_tipo_2(
        ranhura_a=ranhura_a,
        ranhura_b=ranhura_b,
        ranhura_c=ranhura_c,
        ranhura_d=ranhura_d,
        ranhura_e=ranhura_e,
        exigir_obrigatorios=True,
    )
    if erros:
        return _perfil_invalido(erros)

    a, _ = _parse_medida_opcional(ranhura_a)
    b, _ = _parse_medida_opcional(ranhura_b)
    c, _ = _parse_medida_opcional(ranhura_c)
    d, _ = _parse_medida_opcional(ranhura_d)
    e, _ = _parse_medida_opcional(ranhura_e)
    assert a is not None and b is not None and c is not None and e is not None

    y_rampa = a - c
    x_esq = (b - e) / Decimal("2")
    x_dir = (b + e) / Decimal("2")

    contorno = [
        {"x": float(x_esq), "y": 0.0},
        {"x": 0.0, "y": float(y_rampa)},
        {"x": 0.0, "y": float(a)},
        {"x": float(b), "y": float(a)},
        {"x": float(b), "y": float(y_rampa)},
        {"x": float(x_dir), "y": 0.0},
    ]

    return {
        "valido": True,
        "aviso": None,
        "erros": {},
        "altura_total_mm": float(a),
        "largura_mm": float(b),
        "altura_util_mm": float(c),
        "altura_ombro_mm": float(y_rampa),
        "inicio_util_y_mm": float(y_rampa),
        "largura_boca_mm": float(e),
        "abertura_mm": float(d) if d is not None else float(y_rampa),
        "contorno_ranhura": contorno,
    }


def verificar_interferencia_cunha_tipo_2(
    cunha: dict[str, Any],
    *,
    largura_b: float,
    altura_rampas: float,
    largura_boca_e: float,
) -> str | None:
    """
    Verifica se a cunha cadastrada interfere nas rampas inclinadas, na boca
    superior ou nas paredes laterais da Ranhura Tipo 2, sem alterar suas medidas.
    """
    tol = 0.01
    pontos_check: list[tuple[float, float]] = []
    if cunha.get("pontos"):
        pontos_check = [(float(p["x"]), float(p["y"])) for p in cunha["pontos"]]
    else:
        x0 = float(cunha.get("x_mm", 0.0))
        y0 = float(cunha.get("y_mm", 0.0))
        w = float(cunha.get("largura_mm", 0.0))
        h = float(cunha.get("altura_mm", 0.0))
        pontos_check = [
            (x0, y0),
            (x0 + w, y0),
            (x0 + w, y0 + h),
            (x0, y0 + h),
        ]

    excede_topo = False
    interfere_rampa = False
    excede_largura = False

    for px, py in pontos_check:
        if py < -tol:
            excede_topo = True
        elif py <= altura_rampas + tol and altura_rampas > 0:
            frac = max(0.0, min(1.0, py / altura_rampas))
            x_min = ((largura_b - largura_boca_e) / 2.0) * (1.0 - frac)
            x_max = largura_b - x_min
            if px < x_min - tol or px > x_max + tol:
                interfere_rampa = True
        else:
            if px < -tol or px > largura_b + tol:
                excede_largura = True

    if excede_topo:
        return "A cunha ultrapassa o plano superior da boca da ranhura Tipo 2; a geometria cadastrada foi mantida."
    if interfere_rampa:
        return "A cunha interfere nas rampas inclinadas da ranhura Tipo 2; a geometria cadastrada foi mantida."
    if excede_largura:
        return "A cunha ultrapassa a largura B da ranhura; a geometria cadastrada foi mantida."
    return None
