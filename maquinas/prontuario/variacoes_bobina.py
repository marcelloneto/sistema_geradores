from __future__ import annotations

from decimal import Decimal, InvalidOperation
from typing import Any

from cadastros.models import BobinaVariacaoEstator, DadosConstrutivosBobina, DadosEstator


CAMPOS_MEDIDAS = (
    "parte_reta_mm",
    "cabeceira_a_mm",
    "cabeceira_b_mm",
    "raio_cabeceira_mm",
    "ponta_mm",
)


def _decimal_texto(valor: Any) -> str:
    return "" if valor in (None, "") else str(valor)


def _medida(valor: Any, campo: str, prefixo: str, erros: dict[str, list[str]], *, zero_permitido: bool) -> Decimal | None:
    if valor in (None, ""):
        return None
    try:
        numero = Decimal(str(valor).strip().replace(",", "."))
        if not numero.is_finite() or numero < 0 or (numero == 0 and not zero_permitido):
            raise InvalidOperation
        if numero.as_tuple().exponent < -2 or numero >= Decimal("100000000"):
            raise InvalidOperation
        return numero
    except (InvalidOperation, ValueError, TypeError):
        regra = "não negativo" if zero_permitido else "maior que zero"
        erros[f"{prefixo}.{campo}"] = [f"Informe uma medida {regra}, com até duas casas decimais."]
        return None


def _valores_legados(estator: DadosEstator, tipo_bobinado: str) -> dict[str, Decimal | None]:
    bobina = DadosConstrutivosBobina.objects.filter(maquina_id=estator.maquina_id).first()
    if bobina is None:
        return {}
    j = bobina.croqui_j or Decimal("0")
    l = bobina.croqui_l or Decimal("0")
    # Na Cavalete, J e L legados compõem a cabeceira.
    cab_a, cab_b = (j + l, None) if tipo_bobinado == "cavalete" else (j, l)
    medidas = {
        "parte_reta_mm": bobina.croqui_k,
        "cabeceira_a_mm": cab_a,
        "cabeceira_b_mm": cab_b,
        "ponta_mm": bobina.croqui_ponta,
    }
    if tipo_bobinado == "cavalete":
        medidas["raio_cabeceira_mm"] = bobina.raio_cabeceira_cavalete_mm
    return {
        campo: _medida(valor, campo, "croqui", {}, zero_permitido=campo in {"ponta_mm", "raio_cabeceira_mm"})
        for campo, valor in medidas.items()
    }


def serializar_variacoes_bobina(estator: DadosEstator | None) -> list[dict[str, Any]]:
    if estator is None:
        return []
    salvas = list(estator.variacoes_bobinas.all())
    if salvas:
        return [
            {
                "id": item.pk,
                "ordem": item.ordem,
                "passo": item.passo or "",
                "quantidade": str(item.quantidade),
                **{campo: _decimal_texto(getattr(item, campo)) for campo in CAMPOS_MEDIDAS},
            }
            for item in salvas
        ]
    legado = _valores_legados(estator, estator.tipo_bobinado)
    return [{
        "id": None,
        "ordem": 1,
        "passo": str(estator.passo or ""),
        "quantidade": str(estator.numero_bobinas or ""),
        **{campo: _decimal_texto(legado.get(campo)) for campo in CAMPOS_MEDIDAS},
    }]


def validar_variacoes_bobina(
    estator: DadosEstator,
    dados: Any,
    total_bobinas: Any,
    *,
    tipo_bobinado: str | None = None,
    exigir_medidas: bool = False,
) -> tuple[list[dict[str, Any]] | None, dict[str, list[str]]]:
    erros: dict[str, list[str]] = {}
    if not isinstance(dados, list) or not dados or len(dados) > 100:
        return None, {"variacoes_bobina": ["Informe de 1 a 100 tamanhos de bobina."]}
    try:
        total = int(str(total_bobinas).strip())
        if total <= 0:
            raise ValueError
    except (TypeError, ValueError):
        return None, {"numero_bobinas": ["Informe a quantidade total de bobinas antes de cadastrar os tamanhos."]}

    registros_existentes = {item.pk: item for item in estator.variacoes_bobinas.all()}
    ids_recebidos: set[int] = set()
    preparados: list[dict[str, Any]] = []
    soma = 0
    tipo = tipo_bobinado or estator.tipo_bobinado
    obrigatorias = {"parte_reta_mm", "cabeceira_a_mm"}
    if tipo != "cavalete":
        obrigatorias.add("cabeceira_b_mm")
    opcionais = {"ponta_mm", "raio_cabeceira_mm"} if tipo == "cavalete" else {"ponta_mm"}
    editaveis = obrigatorias | opcionais
    legado = _valores_legados(estator, tipo) if not registros_existentes and not exigir_medidas else {}
    for indice, bruto in enumerate(dados, start=1):
        prefixo = f"variacoes_bobina.{indice}"
        if not isinstance(bruto, dict):
            erros[prefixo] = ["Registro inválido."]
            continue
        try:
            pk = int(bruto["id"]) if bruto.get("id") not in (None, "") else None
        except (TypeError, ValueError):
            pk = None
            erros[f"{prefixo}.id"] = ["Identificador de bobina inválido."]
        existente = registros_existentes.get(pk) if pk else None
        if pk and pk in ids_recebidos:
            erros[f"{prefixo}.id"] = ["A mesma bobina foi enviada mais de uma vez."]
        if pk:
            ids_recebidos.add(pk)
        if pk and existente is None:
            erros[f"{prefixo}.id"] = ["A bobina informada não pertence a este estator."]
        passo = str(bruto.get("passo") or "").strip()
        if not passo or len(passo) > 30:
            erros[f"{prefixo}.passo"] = ["Informe um passo com até 30 caracteres."]
        try:
            qtd_raw = str(bruto.get("quantidade", "")).strip()
            quantidade = int(qtd_raw)
            if quantidade <= 0 or quantidade > 1000000 or str(quantidade) != qtd_raw:
                raise ValueError
        except (TypeError, ValueError):
            quantidade = 0
            erros[f"{prefixo}.quantidade"] = ["Informe uma quantidade inteira maior que zero."]
        soma += quantidade

        medidas = {campo: getattr(existente, campo, None) for campo in CAMPOS_MEDIDAS}
        if exigir_medidas:
            for campo in CAMPOS_MEDIDAS:
                if campo not in editaveis:
                    continue
                medidas[campo] = _medida(
                    bruto.get(campo, medidas[campo]), campo, prefixo, erros, zero_permitido=campo in opcionais,
                )
                chave = f"{prefixo}.{campo}"
                if campo in obrigatorias and medidas[campo] is None and chave not in erros:
                    erros[chave] = ["Informe esta medida para calcular a bobina."]
        elif indice == 1:
            medidas.update(legado)

        preparados.append({
            "id": pk,
            "ordem": indice,
            "passo": passo,
            "quantidade": quantidade,
            **medidas,
        })

    if soma != total:
        erros["variacoes_bobina.quantidade"] = [
            f"A soma das quantidades ({soma}) deve ser igual ao total de bobinas ({total})."
        ]
    return (None if erros else preparados), erros


def salvar_variacoes_bobina(estator: DadosEstator, preparados: list[dict[str, Any]]) -> None:
    ids_enviados = {dados["id"] for dados in preparados if dados.get("id")}
    estator.variacoes_bobinas.exclude(pk__in=ids_enviados).delete()
    existentes = {item.pk: item for item in estator.variacoes_bobinas.all()}
    for item in existentes.values():
        item.ordem += 1000
        item.save(update_fields=["ordem"])
    mantidos: set[int] = set()
    for dados in preparados:
        item = existentes.get(dados.get("id"))
        if item is None:
            item = BobinaVariacaoEstator(dados_estator=estator)
        item.ordem = dados["ordem"]
        item.passo = dados["passo"]
        item.quantidade = dados["quantidade"]
        for campo in CAMPOS_MEDIDAS:
            setattr(item, campo, dados[campo])
        item.save()
        mantidos.add(item.pk)
    estator.variacoes_bobinas.exclude(pk__in=mantidos).delete()


def sincronizar_croqui_legado(estator: DadosEstator) -> None:
    primeira = estator.variacoes_bobinas.order_by("ordem", "id").first()
    bobina = DadosConstrutivosBobina.objects.filter(maquina_id=estator.maquina_id).first()
    if primeira is None or bobina is None:
        return
    bobina.croqui_k = primeira.parte_reta_mm
    bobina.croqui_j = primeira.cabeceira_a_mm
    bobina.croqui_l = None if estator.tipo_bobinado == "cavalete" else primeira.cabeceira_b_mm
    bobina.croqui_ponta = primeira.ponta_mm
    campos = ["croqui_k", "croqui_j", "croqui_l", "croqui_ponta"]
    if estator.tipo_bobinado == "cavalete":
        bobina.raio_cabeceira_cavalete_mm = primeira.raio_cabeceira_mm
        campos.append("raio_cabeceira_cavalete_mm")
    bobina.save(update_fields=campos)
