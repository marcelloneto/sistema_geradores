"""
Normalização de cabeçalhos, aliases, tipos de documento, revisão, disciplina,
status, datas, códigos de segmentos e responsáveis para importação Excel.
"""

from __future__ import annotations

import re
import unicodedata
from datetime import date, datetime

from ..models import (
    Conjunto,
    OrdemServico,
    STATUS_DOCUMENTO_CHOICES,
    TIPO_DOCUMENTO_CHOICES,
    TIPOS_DOCUMENTO_GERAIS,
)


def _norm(texto) -> str:
    """Remove acentos, quebras de linha e pontuação leve para comparação robusta."""
    s = str(texto or "").replace("\r", " ").replace("\n", " ").strip()
    s = unicodedata.normalize("NFD", s)
    s = "".join(ch for ch in s if unicodedata.category(ch) != "Mn")
    s = s.replace("°", " ").replace("º", " ")
    s = re.sub(r"\s+", " ", s).strip().lower()
    return s


_CODIGOS_TIPO_VALIDOS = {cod.upper(): cod for cod, _ in TIPO_DOCUMENTO_CHOICES}
_NOMES_TIPO_PARA_COD = {_norm(nome): cod for cod, nome in TIPO_DOCUMENTO_CHOICES}
_STATUS_POR_NORM = {_norm(st): st for st, _ in STATUS_DOCUMENTO_CHOICES}

_DISCIPLINA_ALIAS = {
    "ger": "GER",
    "geral": "GER",
    "mec": "MEC",
    "mecanica": "MEC",
    "ele": "ELE",
    "eletrica": "ELE",
}


def _resolver_aliases_header() -> dict[str, list[str]]:
    return {
        "filtro_ped": ["filtro ped", "filtro"],
        "empresa": ["empresa autora do projeto", "empresa autora", "empresa"],
        "disciplina": ["disciplina"],
        "titulo_1": ["titulo 1"],
        "titulo_2": ["titulo 2"],
        "titulo_3": ["titulo 3"],
        "titulo_4": ["titulo 4"],
        "tipo_documento": ["tipo de documento", "tipo documento", "tipo doc"],
        "os_codigo": ["os", "numero os", "n os"],
        "num_conjunto": [
            "n do conjunto",
            "numero do conjunto",
            "conjunto",
            "n do componente",
            "numero do componente",
            "componente",
        ],
        "num_subconjunto": [
            "n do subconjunto",
            "numero do subconjunto",
            "subconjunto",
        ],
        "num_item": ["n do item", "numero do item", "item"],
        "codigo_completo": ["codigo completo", "codigo"],
        "revisao": ["revisao", "rev"],
        "titulo_completo": ["titulo"],
        "data_cronograma": [
            "data cronograma",
            "data prevista final",
            "data entrega",
            "prazo final",
        ],
        "data_emissao_inicial": [
            "data prevista para emissao inicial",
            "data emissao inicial",
            "data inicial",
        ],
        "responsavel": ["elaborador", "responsavel"],
        "status": ["status", "etapa"],
    }


def _mapear_cabecalho(row_values: list) -> dict[str, int]:
    aliases = _resolver_aliases_header()
    mapa: dict[str, int] = {}
    norm_cells = [_norm(v) for v in row_values]

    for campo, candidatos in aliases.items():
        for idx, cell_norm in enumerate(norm_cells):
            if not cell_norm:
                continue
            if cell_norm in candidatos:
                mapa[campo] = idx
                break
        if campo in mapa:
            continue
        if campo == "titulo_completo":
            continue
        for idx, cell_norm in enumerate(norm_cells):
            if not cell_norm:
                continue
            if any(cand in cell_norm for cand in candidatos):
                mapa[campo] = idx
                break
    return mapa


def _normalizar_tipo_documento(valor_tipo, valor_t4, codigo_completo: str) -> str:
    if valor_tipo:
        cod = str(valor_tipo).strip().upper()
        if cod in _CODIGOS_TIPO_VALIDOS:
            return _CODIGOS_TIPO_VALIDOS[cod]
    if valor_t4:
        t4_norm = _norm(valor_t4)
        if t4_norm in _NOMES_TIPO_PARA_COD:
            return _NOMES_TIPO_PARA_COD[t4_norm]
    if codigo_completo:
        up = codigo_completo.strip().upper()
        for prefix in ("PO.PRO.", "IT.PRO."):
            if up.startswith(prefix):
                return prefix.rstrip(".")
        primeiro = up.split(".")[0]
        if primeiro in _CODIGOS_TIPO_VALIDOS:
            return _CODIGOS_TIPO_VALIDOS[primeiro]
    return ""


def _normalizar_revisao(valor) -> str:
    if valor is None or str(valor).strip() == "":
        return "R00"
    s = str(valor).strip().upper()
    if re.fullmatch(r"R\d{2}", s):
        num = int(s[1:])
        if 0 <= num <= 9:
            return s
        return "R09"
    dig = re.sub(r"\D", "", s)
    if dig:
        num = int(dig)
        if 0 <= num <= 9:
            return f"R{num:02d}"
        if num > 9:
            return "R09"
    return "R00"


def _normalizar_disciplina(valor) -> str:
    n = _norm(valor)
    return _DISCIPLINA_ALIAS.get(n, "MEC")


def _normalizar_status(valor_status, valor_filtro_ped) -> str:
    if _norm(valor_filtro_ped) == "cancelado":
        if not valor_status or _norm(valor_status) in ("", "nao iniciado"):
            return "Cancelado"
    if valor_status:
        st_norm = _norm(valor_status)
        if st_norm in _STATUS_POR_NORM:
            return _STATUS_POR_NORM[st_norm]
    if _norm(valor_filtro_ped) == "cancelado":
        return "Cancelado"
    return "Não iniciado"


def _normalizar_data(valor) -> date | None:
    if valor is None or valor == "":
        return None
    if isinstance(valor, datetime):
        return valor.date()
    if isinstance(valor, date):
        return valor
    s = str(valor).strip()
    if not s or s == "-":
        return None
    for fmt in ("%d/%m/%Y", "%Y-%m-%d", "%d-%m-%Y", "%d/%m/%y"):
        try:
            return datetime.strptime(s[:10], fmt).date()
        except ValueError:
            continue
    return None


def _extrair_codigo_segmentos(tipo_doc: str, cod_comp: str, num_conj, num_sub, num_item):
    """
    Detecta se a linha pertence ao Modelo 1 (`VV.UU.TT`) ou Modelo 2 (`VVV.TTT`)
    e normaliza os acrônimos de Conjunto/Componente, Subconjunto e Item.
    """
    conj_str = str(num_conj).strip() if num_conj not in (None, "", "-") else ""
    sub_str = str(num_sub).strip() if num_sub not in (None, "", "-") else ""
    item_str = str(num_item).strip() if num_item not in (None, "", "-") else ""

    if cod_comp:
        partes = [p.strip() for p in str(cod_comp).strip().split(".") if p.strip()]
        cod_up = str(cod_comp).strip().upper()
        if cod_up.startswith(("PO.PRO.", "IT.PRO.")) and len(partes) >= 3:
            resto = partes[2:]
        elif len(partes) >= 2:
            resto = partes[1:]
        else:
            resto = []

        if len(resto) == 4:
            return (
                Conjunto.MODELO_1,
                conj_str or resto[1],
                sub_str or resto[2],
                item_str or resto[3],
            )
        if len(resto) == 3:
            return (
                Conjunto.MODELO_2,
                conj_str or resto[1],
                "000",
                item_str or resto[2],
            )

    if sub_str:
        if conj_str.isdigit() and len(conj_str) <= 2:
            conj_str = f"{int(conj_str):02d}"
        if sub_str.isdigit() and len(sub_str) <= 2:
            sub_str = f"{int(sub_str):02d}"
        if item_str.isdigit() and len(item_str) <= 2:
            item_str = f"{int(item_str):02d}"
        return Conjunto.MODELO_1, conj_str or "01", sub_str, item_str or "01"

    if conj_str.isdigit():
        conj_str = f"{int(conj_str):03d}" if len(conj_str) <= 3 else conj_str
    if item_str.isdigit():
        item_str = f"{int(item_str):03d}" if len(item_str) <= 3 else item_str
    return Conjunto.MODELO_2, conj_str or "001", "000", item_str or "001"


def _resolver_responsavel(valor, opcoes_validas: list[str]) -> str | None:
    if not valor:
        return None
    s = str(valor).strip()
    if not s or s == "-":
        return None
    s_norm = _norm(s)
    for op in opcoes_validas:
        if _norm(op) == s_norm:
            return op
    return None


def _simular_titulo_formatado(
    os_obj: OrdemServico,
    modelo: str,
    conj_cod: str,
    titulo_conj: str,
    sub_cod: str,
    titulo_sub: str,
    item_titulo: str,
    tipo_doc: str,
    esconder_t2: bool,
    esconder_t3: bool,
    titulo_3_custom: str,
) -> str:
    dict_docs = dict(TIPO_DOCUMENTO_CHOICES)
    t_tipo = dict_docs.get(tipo_doc, tipo_doc)
    eh_conj_geral = conj_cod in ("01", "001", "1")
    eh_sub_geral = True if modelo == Conjunto.MODELO_2 else (sub_cod in ("01", "001", "1"))

    t_conj = "" if (esconder_t2 or eh_conj_geral) else titulo_conj
    t_sub = "" if (esconder_t2 or modelo == Conjunto.MODELO_2 or eh_sub_geral) else titulo_sub

    t_item = ""
    if not esconder_t3:
        if titulo_3_custom:
            t_item = titulo_3_custom
        else:
            eh_doc_geral = tipo_doc in TIPOS_DOCUMENTO_GERAIS and eh_conj_geral and eh_sub_geral
            if not eh_doc_geral and item_titulo.lower() not in ("geral", "item principal", "arquivos gerais"):
                t_item = item_titulo

    partes = [str(p).strip() for p in [os_obj.titulo_documentos, t_conj, t_sub, t_item, t_tipo] if p and str(p).strip()]
    return " - ".join(partes).upper()
