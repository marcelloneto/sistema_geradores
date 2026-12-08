from __future__ import annotations

from decimal import Decimal
from typing import Any

from cadastros.models import CaboPeriferico, DadosPerifericos


def _serializar_cabos_perifericos(perif: DadosPerifericos) -> dict[str, list[dict[str, Any]]]:
    grupos = {"barra_terminal": [], "fora_carcaca": []}
    for cabo in perif.cabos.all():
        grupos[cabo.tipo].append({
            "numero": cabo.numero,
            "descricao": cabo.descricao,
            "comprimento": "" if cabo.comprimento is None else str(cabo.comprimento),
            "quantidade": cabo.quantidade,
        })
    return grupos


def _validar_cabos_perifericos(perif: DadosPerifericos, dados: Any):
    tipos = ("barra_terminal", "fora_carcaca")
    if not isinstance(dados, dict) or any(not isinstance(dados.get(tipo), list) for tipo in tipos):
        return None, {"cabos": ["Informe listas v?lidas para os dois grupos de cabos."]}

    perif = DadosPerifericos.objects.select_for_update().get(pk=perif.pk)
    existentes = {
        tipo: {c.numero: c for c in CaboPeriferico.objects.filter(dados_perifericos=perif, tipo=tipo)}
        for tipo in tipos
    }
    preparados: dict[str, list[dict[str, Any]]] = {}
    erros: dict[str, list[str]] = {}
    for tipo in tipos:
        preparados[tipo] = []
        usados: set[int] = set()
        proximo = max(existentes[tipo], default=0) + 1
        for indice, item in enumerate(dados[tipo], start=1):
            prefixo = f"cabos.{tipo}.{indice}"
            if not isinstance(item, dict):
                erros[prefixo] = ["Registro inv?lido."]
                continue
            numero_raw = item.get("numero")
            if numero_raw in ("", None):
                numero = proximo
                proximo += 1
            else:
                try:
                    numero = int(numero_raw)
                except (TypeError, ValueError):
                    erros[prefixo + ".numero"] = ["N?mero de registro inv?lido."]
                    continue
                if numero <= 0 or numero not in existentes[tipo]:
                    erros[prefixo + ".numero"] = ["Registro n?o encontrado."]
                    continue
            if numero in usados:
                erros[prefixo + ".numero"] = ["N?mero de registro repetido."]
                continue
            usados.add(numero)

            descricao = str(item.get("descricao") or "").strip()
            if len(descricao) > 150:
                erros[prefixo + ".descricao"] = ["A descri??o deve ter at? 150 caracteres."]
            comprimento_raw = item.get("comprimento")
            comprimento = None
            if comprimento_raw not in ("", None):
                try:
                    comprimento = Decimal(str(comprimento_raw).strip().replace(",", "."))
                    if (
                        not comprimento.is_finite()
                        or comprimento < 0
                        or comprimento.as_tuple().exponent < -2
                        or comprimento >= Decimal("100000000")
                    ):
                        raise ValueError
                except Exception:
                    erros[prefixo + ".comprimento"] = [
                        "Informe um comprimento v?lido, com at? duas casas decimais."
                    ]
            try:
                quantidade_raw = str(item.get("quantidade")).strip()
                quantidade = int(quantidade_raw)
                if quantidade_raw != str(quantidade) or quantidade <= 0:
                    raise ValueError
            except (TypeError, ValueError):
                erros[prefixo + ".quantidade"] = ["Informe uma quantidade inteira maior que zero."]
                quantidade = 1
            preparados[tipo].append({
                "numero": numero,
                "descricao": descricao,
                "comprimento": comprimento,
                "quantidade": quantidade,
            })
    return (None if erros else preparados), erros


def _salvar_cabos_perifericos(perif: DadosPerifericos, preparados: dict[str, list[dict[str, Any]]]) -> None:
    for tipo, linhas in preparados.items():
        numeros = {linha["numero"] for linha in linhas}
        CaboPeriferico.objects.filter(dados_perifericos=perif, tipo=tipo).exclude(numero__in=numeros).delete()
        atuais = {
            cabo.numero: cabo
            for cabo in CaboPeriferico.objects.filter(dados_perifericos=perif, tipo=tipo)
        }
        for linha in linhas:
            cabo = atuais.get(linha["numero"]) or CaboPeriferico(
                dados_perifericos=perif,
                tipo=tipo,
                numero=linha["numero"],
            )
            cabo.descricao = linha["descricao"]
            cabo.comprimento = linha["comprimento"]
            cabo.quantidade = linha["quantidade"]
            cabo.save()
