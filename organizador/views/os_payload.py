"""Leitura, normalização e validação dos payloads JSON do formulário de OS."""

from __future__ import annotations

import json

from ..models import DISCIPLINA_CHOICES, TIPO_DOCUMENTO_CHOICES

MAX_LEN_ACRONIMO = 10
MAX_LEN_TITULO = 150
MAX_LEN_RESPONSAVEL = 100


def _parse_hierarquia_os_payload(raw_payload: str, eh_modelo_2: bool) -> tuple[list[dict], list[str]]:
    """Valida e normaliza a árvore opcional (Conjunto/Componente -> Subconjunto -> Item) na criação da OS."""
    texto = (raw_payload or "").strip()
    if not texto:
        return [], []
    try:
        dados = json.loads(texto)
    except (TypeError, ValueError):
        return [], ["Os dados da hierarquia inicial estão em formato JSON inválido."]
    if not isinstance(dados, list):
        return [], ["Estrutura inválida para a hierarquia inicial da OS."]

    disciplinas_validas = {cod for cod, _ in DISCIPLINA_CHOICES}
    tipos_doc_validos = {cod for cod, _ in TIPO_DOCUMENTO_CHOICES}
    rotulo_conj = "Componente (VVV)" if eh_modelo_2 else "Conjunto (VV)"

    def _normalizar_tipos_doc(raw_tipos, contexto_err: str) -> list[str]:
        if not isinstance(raw_tipos, list):
            return []
        out: list[str] = []
        for t in raw_tipos:
            cod_t = str(t or "").strip()
            if not cod_t:
                continue
            if cod_t not in tipos_doc_validos:
                erros.append(f"{contexto_err}: tipo de documento '{cod_t}' inválido.")
            elif cod_t not in out:
                out.append(cod_t)
        return out

    arvore: list[dict] = []
    erros: list[str] = []
    vv_vistos: set[str] = set()
    t1_vistos: set[str] = set()

    for idx_c, raw_c in enumerate(dados, start=1):
        if not isinstance(raw_c, dict):
            continue
        acronimo_vv = str(raw_c.get("acronimo_vv") or "").strip()
        titulo_1 = str(raw_c.get("titulo_1") or "").strip()
        disciplina = str(raw_c.get("disciplina") or "MEC").strip() or "MEC"
        if disciplina not in disciplinas_validas:
            disciplina = "MEC"

        raw_subs = raw_c.get("subconjuntos") if isinstance(raw_c.get("subconjuntos"), list) else []
        raw_itens_m2 = raw_c.get("itens") if isinstance(raw_c.get("itens"), list) else []

        if not acronimo_vv and not titulo_1 and not raw_subs and not raw_itens_m2:
            continue

        if not acronimo_vv:
            erros.append(f"{rotulo_conj} #{idx_c}: informe o número.")
        else:
            if len(acronimo_vv) > MAX_LEN_ACRONIMO:
                erros.append(
                    f"{rotulo_conj} '{acronimo_vv}': o número pode ter no máximo {MAX_LEN_ACRONIMO} caracteres."
                )
            chave_vv = acronimo_vv.casefold()
            if chave_vv in vv_vistos:
                erros.append(f"{rotulo_conj} '{acronimo_vv}': número duplicado na hierarquia.")
            vv_vistos.add(chave_vv)

        if titulo_1:
            if len(titulo_1) > MAX_LEN_TITULO:
                erros.append(
                    f"{rotulo_conj} '{acronimo_vv or idx_c}': o nome pode ter no máximo {MAX_LEN_TITULO} caracteres."
                )
            chave_t1 = titulo_1.casefold()
            if chave_t1 in t1_vistos:
                erros.append(f"{rotulo_conj} '{titulo_1}': nome duplicado na hierarquia.")
            t1_vistos.add(chave_t1)

        if eh_modelo_2:
            itens_norm: list[dict] = []
            tt_vistos: set[str] = set()
            t3_vistos: set[str] = set()
            for idx_i, raw_i in enumerate(raw_itens_m2, start=1):
                if not isinstance(raw_i, dict):
                    continue
                acronimo_tt = str(raw_i.get("acronimo_tt") or "").strip()
                titulo_3 = str(raw_i.get("titulo_3") or "").strip()
                tipos_doc_i = _normalizar_tipos_doc(
                    raw_i.get("tipos_doc"),
                    f"{rotulo_conj} '{acronimo_vv or idx_c}' — Item '{acronimo_tt or idx_i}'",
                )
                if not acronimo_tt and not titulo_3 and not tipos_doc_i:
                    continue
                if not acronimo_tt:
                    erros.append(f"{rotulo_conj} '{acronimo_vv or idx_c}' — Item #{idx_i}: informe o número (TTT).")
                else:
                    if len(acronimo_tt) > MAX_LEN_ACRONIMO:
                        erros.append(
                            f"{rotulo_conj} '{acronimo_vv or idx_c}' — Item '{acronimo_tt}': o número pode ter no máximo {MAX_LEN_ACRONIMO} caracteres."
                        )
                    chave_tt = acronimo_tt.casefold()
                    if chave_tt in tt_vistos:
                        erros.append(f"{rotulo_conj} '{acronimo_vv or idx_c}': Item '{acronimo_tt}' duplicado.")
                    tt_vistos.add(chave_tt)
                if titulo_3:
                    if len(titulo_3) > MAX_LEN_TITULO:
                        erros.append(
                            f"{rotulo_conj} '{acronimo_vv or idx_c}' — Item '{acronimo_tt or idx_i}': o nome pode ter no máximo {MAX_LEN_TITULO} caracteres."
                        )
                    chave_t3 = titulo_3.casefold()
                    if chave_t3 in t3_vistos:
                        erros.append(f"{rotulo_conj} '{acronimo_vv or idx_c}': nome de Item '{titulo_3}' duplicado.")
                    t3_vistos.add(chave_t3)
                itens_norm.append({"acronimo_tt": acronimo_tt, "titulo_3": titulo_3, "tipos_doc": tipos_doc_i})

            arvore.append({
                "acronimo_vv": acronimo_vv,
                "titulo_1": titulo_1,
                "disciplina": disciplina,
                "itens": itens_norm,
            })
        else:
            subs_norm: list[dict] = []
            uu_vistos: set[str] = set()
            t2_vistos: set[str] = set()
            for idx_s, raw_s in enumerate(raw_subs, start=1):
                if not isinstance(raw_s, dict):
                    continue
                acronimo_uu = str(raw_s.get("acronimo_uu") or "").strip()
                titulo_2 = str(raw_s.get("titulo_2") or "").strip()
                raw_itens_s = raw_s.get("itens") if isinstance(raw_s.get("itens"), list) else []
                if not acronimo_uu and not titulo_2 and not raw_itens_s:
                    continue
                if not acronimo_uu:
                    erros.append(f"Conjunto '{acronimo_vv or idx_c}' — Subconjunto #{idx_s}: informe o número (UU).")
                else:
                    if len(acronimo_uu) > MAX_LEN_ACRONIMO:
                        erros.append(
                            f"Conjunto '{acronimo_vv or idx_c}' — Subconjunto '{acronimo_uu}': o número pode ter no máximo {MAX_LEN_ACRONIMO} caracteres."
                        )
                    if acronimo_uu == "000":
                        erros.append(f"Conjunto '{acronimo_vv or idx_c}': código '000' é reservado para Modelo 2.")
                    chave_uu = acronimo_uu.casefold()
                    if chave_uu in uu_vistos:
                        erros.append(f"Conjunto '{acronimo_vv or idx_c}': Subconjunto '{acronimo_uu}' duplicado.")
                    uu_vistos.add(chave_uu)
                if titulo_2:
                    if len(titulo_2) > MAX_LEN_TITULO:
                        erros.append(
                            f"Conjunto '{acronimo_vv or idx_c}' — Subconjunto '{acronimo_uu or idx_s}': o nome pode ter no máximo {MAX_LEN_TITULO} caracteres."
                        )
                    chave_t2 = titulo_2.casefold()
                    if chave_t2 in t2_vistos:
                        erros.append(f"Conjunto '{acronimo_vv or idx_c}': nome de Subconjunto '{titulo_2}' duplicado.")
                    t2_vistos.add(chave_t2)

                itens_norm = []
                tt_vistos = set()
                t3_vistos = set()
                for idx_i, raw_i in enumerate(raw_itens_s, start=1):
                    if not isinstance(raw_i, dict):
                        continue
                    acronimo_tt = str(raw_i.get("acronimo_tt") or "").strip()
                    titulo_3 = str(raw_i.get("titulo_3") or "").strip()
                    tipos_doc_i = _normalizar_tipos_doc(
                        raw_i.get("tipos_doc"),
                        f"Conjunto '{acronimo_vv or idx_c}' / Subconjunto '{acronimo_uu or idx_s}' — Item '{acronimo_tt or idx_i}'",
                    )
                    if not acronimo_tt and not titulo_3 and not tipos_doc_i:
                        continue
                    if not acronimo_tt:
                        erros.append(
                            f"Conjunto '{acronimo_vv or idx_c}' / Subconjunto '{acronimo_uu or idx_s}' — Item #{idx_i}: informe o número (TT)."
                        )
                    else:
                        if len(acronimo_tt) > MAX_LEN_ACRONIMO:
                            erros.append(
                                f"Conjunto '{acronimo_vv or idx_c}' / Subconjunto '{acronimo_uu or idx_s}' — Item '{acronimo_tt}': o número pode ter no máximo {MAX_LEN_ACRONIMO} caracteres."
                            )
                        chave_tt = acronimo_tt.casefold()
                        if chave_tt in tt_vistos:
                            erros.append(
                                f"Conjunto '{acronimo_vv or idx_c}' / Subconjunto '{acronimo_uu or idx_s}': Item '{acronimo_tt}' duplicado."
                            )
                        tt_vistos.add(chave_tt)
                    if titulo_3:
                        if len(titulo_3) > MAX_LEN_TITULO:
                            erros.append(
                                f"Conjunto '{acronimo_vv or idx_c}' / Subconjunto '{acronimo_uu or idx_s}' — Item '{acronimo_tt or idx_i}': o nome pode ter no máximo {MAX_LEN_TITULO} caracteres."
                            )
                        chave_t3 = titulo_3.casefold()
                        if chave_t3 in t3_vistos:
                            erros.append(
                                f"Conjunto '{acronimo_vv or idx_c}' / Subconjunto '{acronimo_uu or idx_s}': nome de Item '{titulo_3}' duplicado."
                            )
                        t3_vistos.add(chave_t3)
                    itens_norm.append({"acronimo_tt": acronimo_tt, "titulo_3": titulo_3, "tipos_doc": tipos_doc_i})

                subs_norm.append({
                    "acronimo_uu": acronimo_uu,
                    "titulo_2": titulo_2,
                    "itens": itens_norm,
                })

            arvore.append({
                "acronimo_vv": acronimo_vv,
                "titulo_1": titulo_1,
                "disciplina": disciplina,
                "subconjuntos": subs_norm,
            })

    return arvore, erros


def _parse_responsaveis_docs_payload(raw_payload: str) -> tuple[dict[str, str], list[str]]:
    """Valida e normaliza o mapa JSON `{ 'vv|uu|tt::TIPO': 'Responsavel' }`."""
    texto = (raw_payload or "").strip()
    if not texto:
        return {}, []
    try:
        dados = json.loads(texto)
    except (TypeError, ValueError):
        return {}, ["Os dados de responsáveis por documento estão em formato JSON inválido."]
    if not isinstance(dados, dict):
        return {}, ["Estrutura inválida para os responsáveis por documento."]
    mapa: dict[str, str] = {}
    erros: list[str] = []
    for k, v in dados.items():
        chave = str(k or "").strip()
        resp = str(v or "").strip()
        if chave and resp:
            if len(resp) > MAX_LEN_RESPONSAVEL:
                erros.append(
                    f"Responsável '{resp[:30]}...': o nome pode ter no máximo {MAX_LEN_RESPONSAVEL} caracteres."
                )
            else:
                mapa[chave] = resp
    return mapa, erros


def _parse_disciplinas_docs_payload(raw_payload: str) -> tuple[dict[str, str], list[str]]:
    """Valida e normaliza o mapa JSON `{ 'vv|uu|tt::TIPO': 'MEC'|'ELE'|'GER' }`."""
    texto = (raw_payload or "").strip()
    if not texto:
        return {}, []
    try:
        dados = json.loads(texto)
    except (TypeError, ValueError):
        return {}, ["Os dados de disciplinas por documento estão em formato JSON inválido."]
    if not isinstance(dados, dict):
        return {}, ["Estrutura inválida para as disciplinas por documento."]
    validas = {cod for cod, _ in DISCIPLINA_CHOICES}
    mapa: dict[str, str] = {}
    for k, v in dados.items():
        chave = str(k or "").strip()
        disc = str(v or "").strip().upper()
        if chave and disc in validas:
            mapa[chave] = disc
    return mapa, []
