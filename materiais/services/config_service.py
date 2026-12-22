"""
Serviço centralizado de leitura das tabelas de configuração técnica no banco de dados:
  - NormaTecnica
  - LigaMetalicaConfig
  - BitolaComercial
  - RegraCodificacaoMaterial

Usa cache em memória invalidado automaticamente via sinais `post_save`/`post_delete`
para evitar consultas repetidas durante a leitura de Listas de Materiais (BOM)
e manter alterações feitas no Admin efetivas imediatamente.
"""

from __future__ import annotations

import re
import unicodedata
from decimal import Decimal
from typing import Any

from django.db.models.signals import post_delete, post_save

_CACHE: dict[str, Any] = {}
_SINAIS_REGISTRADOS = False


def _sem_acentos_upper(texto: str) -> str:
    nfkd = unicodedata.normalize("NFKD", texto or "")
    return "".join(ch for ch in nfkd if not unicodedata.combining(ch)).upper().strip()


def _split_csv(texto: str) -> list[str]:
    return [
        _sem_acentos_upper(p)
        for p in (texto or "").split(",")
        if p and p.strip()
    ]


def invalidar_cache_configuracoes(*args, **kwargs) -> None:
    """Limpa o cache em memória das tabelas de configuração."""
    _CACHE.clear()


def registrar_sinais_cache_config() -> None:
    """Conecta os sinais de invalidação do cache aos 4 modelos de configuração."""
    global _SINAIS_REGISTRADOS
    if _SINAIS_REGISTRADOS:
        return
    from materiais.models.configuracoes import (
        BitolaComercial,
        LigaMetalicaConfig,
        NormaTecnica,
        OpcaoTecnicaMaterial,
        RegraCodificacaoMaterial,
    )

    for modelo in (
        NormaTecnica,
        LigaMetalicaConfig,
        BitolaComercial,
        RegraCodificacaoMaterial,
        OpcaoTecnicaMaterial,
    ):
        post_save.connect(invalidar_cache_configuracoes, sender=modelo, weak=False)
        post_delete.connect(invalidar_cache_configuracoes, sender=modelo, weak=False)
    _SINAIS_REGISTRADOS = True


# ---------------------------------------------------------------------------
# Carregadores cacheados (tolerantes caso a tabela ainda não exista na migration)
# ---------------------------------------------------------------------------

def _obter_ligas_cache() -> list[dict[str, Any]]:
    if "ligas" not in _CACHE:
        try:
            from materiais.models.configuracoes import LigaMetalicaConfig

            itens = []
            for obj in LigaMetalicaConfig.objects.filter(ativo=True).order_by("ordem", "nome"):
                aliases = _split_csv(obj.aliases)
                cod_up = _sem_acentos_upper(obj.codigo)
                if cod_up and cod_up not in aliases:
                    aliases.append(cod_up)
                itens.append(
                    {
                        "codigo": obj.codigo,
                        "nome": obj.nome,
                        "sigla_codigo": obj.sigla_codigo,
                        "densidade_kg_m3": obj.densidade_kg_m3,
                        "aliases": aliases,
                    }
                )
            _CACHE["ligas"] = itens
        except Exception:
            return []
    return _CACHE["ligas"]


def _obter_normas_cache() -> list[dict[str, Any]]:
    if "normas" not in _CACHE:
        try:
            from materiais.models.configuracoes import NormaTecnica

            itens = []
            for obj in NormaTecnica.objects.filter(ativo=True).order_by("orgao", "codigo"):
                cod_norm = _sem_acentos_upper(obj.codigo)
                cod_compacto = re.sub(r"\s+", "", cod_norm)
                m_num = re.search(r"(\d+)", cod_norm)
                itens.append(
                    {
                        "codigo": obj.codigo,
                        "codigo_norm": cod_norm,
                        "codigo_compacto": cod_compacto,
                        "numero": m_num.group(1) if m_num else "",
                        "orgao": obj.orgao,
                        "categoria_lm": obj.categoria_lm,
                        "tipo_fixador_padrao": obj.tipo_fixador_padrao,
                        "prefixo_codigo": obj.prefixo_codigo,
                        "sufixo_codigo": obj.sufixo_codigo,
                        "palavras_chave": _split_csv(obj.palavras_chave),
                        "descricao": obj.descricao,
                    }
                )
            _CACHE["normas"] = itens
        except Exception:
            return []
    return _CACHE["normas"]


def _obter_bitolas_cache() -> list[dict[str, Any]]:
    if "bitolas" not in _CACHE:
        try:
            from materiais.models.configuracoes import BitolaComercial

            itens = [
                {
                    "id": obj.id,
                    "tipo_material": obj.tipo_material,
                    "rotulo": obj.rotulo,
                    "formato": obj.formato or "",
                    "tipo_abas": obj.tipo_abas or "",
                    "espessura_mm": float(obj.espessura_mm) if obj.espessura_mm is not None else None,
                    "largura_mm": float(obj.largura_mm) if obj.largura_mm is not None else None,
                    "aba_b_mm": float(obj.aba_b_mm) if obj.aba_b_mm is not None else None,
                    "altura_mm": float(obj.altura_mm) if obj.altura_mm is not None else None,
                    "diametro_externo_mm": float(obj.diametro_externo_mm) if obj.diametro_externo_mm is not None else None,
                    "tolerancia_mm": float(obj.tolerancia_mm or Decimal("0.200")),
                }
                for obj in BitolaComercial.objects.filter(ativo=True).order_by(
                    "tipo_material", "formato", "tipo_abas", "largura_mm", "altura_mm", "diametro_externo_mm", "espessura_mm", "rotulo"
                )
            ]
            _CACHE["bitolas"] = itens
        except Exception:
            return []
    return _CACHE["bitolas"]


def listar_bitolas_por_tipo(tipo_material: str) -> list[dict[str, Any]]:
    """Retorna todas as bitolas comerciais ativas para um tipo estrutural (chapa, barra_chata, cantoneira, tubo_perfil)."""
    return [it for it in _obter_bitolas_cache() if it["tipo_material"] == tipo_material]


def obter_mapa_densidades_ligas() -> dict[str, float]:
    """Retorna `{codigo_liga: densidade_kg_m3}` para autopreenchimento nos formulários."""
    return {it["codigo"]: float(it["densidade_kg_m3"]) for it in _obter_ligas_cache()}


def _obter_regras_cache() -> list[dict[str, Any]]:
    if "regras" not in _CACHE:
        try:
            from materiais.models.configuracoes import RegraCodificacaoMaterial

            itens = [
                {
                    "tipo_material": obj.tipo_material,
                    "subtipo": obj.subtipo,
                    "categoria_lm": obj.categoria_lm,
                    "prefixo": obj.prefixo,
                    "sufixo": obj.sufixo,
                    "palavras_chave": _split_csv(obj.palavras_chave),
                    "prioridade": obj.prioridade,
                    "descricao": obj.descricao,
                }
                for obj in RegraCodificacaoMaterial.objects.filter(ativo=True).order_by("prioridade", "id")
            ]
            _CACHE["regras"] = itens
        except Exception:
            return []
    return _CACHE["regras"]


# ---------------------------------------------------------------------------
# API de domínio consumida por materiais e organizador
# ---------------------------------------------------------------------------

def obter_densidade_liga(liga_codigo: str, default: Decimal = Decimal("7850.00")) -> Decimal:
    """Retorna a densidade (kg/m³) da liga configurada no banco."""
    cod = _sem_acentos_upper(liga_codigo)
    if not cod:
        return default
    for item in _obter_ligas_cache():
        if _sem_acentos_upper(item["codigo"]) == cod:
            return item["densidade_kg_m3"]
    return default


def obter_sigla_liga(liga_codigo: str, default: str = "GER") -> str:
    """Retorna a sigla curta da liga usada na codificação interna (ex.: 1020, A36, ALU)."""
    cod = _sem_acentos_upper(liga_codigo)
    if not cod:
        return default
    for item in _obter_ligas_cache():
        if _sem_acentos_upper(item["codigo"]) == cod:
            return item["sigla_codigo"] or default
    return default


def normalizar_liga_por_texto(texto_material: str) -> str:
    """Identifica o código de liga metálica a partir do texto livre de um desenho PDF."""
    t = _sem_acentos_upper(texto_material)
    if not t or t in ("-", "—"):
        return ""
    for item in _obter_ligas_cache():
        for alias in item["aliases"]:
            if not alias:
                continue
            if len(alias) <= 2:
                # Siglas curtas como "CU" exigem correspondência exata ou palavra isolada
                if t == alias or re.search(rf"\b{re.escape(alias)}\b", t):
                    return item["codigo"]
            elif alias in t:
                return item["codigo"]
    return ""


def listar_ligas_choices() -> list[tuple[str, str]]:
    """Retorna lista `(codigo, nome)` de ligas ativas no banco."""
    ligas = _obter_ligas_cache()
    if ligas:
        return [(it["codigo"], it["nome"]) for it in ligas]
    from materiais.models import LigaMetalica

    return list(LigaMetalica.choices)


def obter_bitola_chapa_por_espessura(esp_mm: Decimal | float) -> str | None:
    """Retorna o rótulo da bitola comercial mais próxima (dentro da tolerância configurada)."""
    val = float(esp_mm)
    melhor_rotulo: str | None = None
    melhor_diff = 999.0
    melhor_tol = 0.20

    for item in _obter_bitolas_cache():
        if item["tipo_material"] != "chapa" or item["espessura_mm"] is None:
            continue
        diff = abs(val - item["espessura_mm"])
        if diff < melhor_diff:
            melhor_diff = diff
            melhor_rotulo = item["rotulo"]
            melhor_tol = item["tolerancia_mm"]

    if melhor_rotulo is not None and melhor_diff <= melhor_tol:
        return melhor_rotulo
    return None


def obter_norma(codigo_norma: str) -> dict[str, Any] | None:
    """Busca uma NormaTecnica exata ou pelo código compactado (ex.: 'DIN912' -> 'DIN 912')."""
    alvo = _sem_acentos_upper(codigo_norma)
    if not alvo:
        return None
    alvo_compacto = re.sub(r"\s+", "", alvo)
    for item in _obter_normas_cache():
        if item["codigo_norm"] == alvo or item["codigo_compacto"] == alvo_compacto:
            return item
    return None


def buscar_norma_por_texto(texto: str, categoria_lm: str | None = None) -> dict[str, Any] | None:
    """Localiza a primeira NormaTecnica mencionada em um texto de linha BOM."""
    t = _sem_acentos_upper(texto)
    if not t:
        return None
    t_compacto = re.sub(r"\s+", "", t)

    # 1) Match direto por código da norma (ex.: DIN 912, ISO 10642)
    for item in _obter_normas_cache():
        if categoria_lm and item["categoria_lm"] != categoria_lm:
            continue
        if item["codigo_norm"] in t or item["codigo_compacto"] in t_compacto:
            return item

    # 2) Match secundário pelas palavras-chave da norma
    for item in _obter_normas_cache():
        if categoria_lm and item["categoria_lm"] != categoria_lm:
            continue
        for kw in item["palavras_chave"]:
            if kw and kw in t:
                return item
    return None


def listar_normas_por_categoria(categoria_lm: str) -> list[dict[str, Any]]:
    return [it for it in _obter_normas_cache() if it["categoria_lm"] == categoria_lm]


def obter_regras_codificacao(tipo_material: str | None = None, categoria_lm: str | None = None) -> list[dict[str, Any]]:
    regras = _obter_regras_cache()
    if tipo_material:
        regras = [r for r in regras if r["tipo_material"] == tipo_material]
    if categoria_lm:
        regras = [r for r in regras if r["categoria_lm"] == categoria_lm]
    return regras


def identificar_regra_por_texto(
    texto: str,
    tipo_material: str | None = None,
    categoria_lm: str | None = None,
) -> dict[str, Any] | None:
    """Encontra a regra de codificação/classificação de maior prioridade que casa com `texto`."""
    t = _sem_acentos_upper(texto)
    if not t:
        return None
    for regra in obter_regras_codificacao(tipo_material=tipo_material, categoria_lm=categoria_lm):
        for kw in regra["palavras_chave"]:
            if kw and kw in t:
                return regra
    return None


def obter_regra_por_subtipo(tipo_material: str, subtipo: str) -> dict[str, Any] | None:
    sub = (subtipo or "").strip().lower()
    for regra in obter_regras_codificacao(tipo_material=tipo_material):
        if regra["subtipo"] == sub:
            return regra
    return None


def _obter_opcoes_tecnicas_cache() -> dict[str, list[tuple[str, str]]]:
    if "opcoes_tecnicas" not in _CACHE:
        try:
            from materiais.models.configuracoes import OpcaoTecnicaMaterial

            por_grupo: dict[str, list[tuple[str, str]]] = {}
            cadastradas_por_grupo: dict[str, set[str]] = {}
            for obj in OpcaoTecnicaMaterial.objects.all().order_by("grupo", "ordem", "nome"):
                cadastradas_por_grupo.setdefault(obj.grupo, set()).add(obj.codigo)
                if obj.ativo:
                    por_grupo.setdefault(obj.grupo, []).append((obj.codigo, obj.nome))
            _CACHE["opcoes_tecnicas"] = por_grupo
            _CACHE["opcoes_tecnicas_cadastradas"] = cadastradas_por_grupo
        except Exception:
            return {}
    return _CACHE["opcoes_tecnicas"]


def listar_opcoes_tecnicas(
    grupo: str,
    fallback: list[tuple[str, str]] | None = None,
    incluir_vazio: bool = False,
) -> list[tuple[str, str]]:
    """
    Retorna choices `(codigo, nome)` do grupo na tabela OpcaoTecnicaMaterial.
    Inclui automaticamente opções canônicas do `fallback` que ainda não existem
    cadastradas na tabela (respeitando opções explicitamente desativadas no banco).
    """
    cache_ativas = _obter_opcoes_tecnicas_cache()
    itens = list(cache_ativas.get(grupo, []))
    cadastradas = _CACHE.get("opcoes_tecnicas_cadastradas", {}).get(grupo, set())
    if not itens and fallback:
        itens = list(fallback)
    elif fallback:
        for codigo, nome in fallback:
            if codigo and codigo not in cadastradas:
                itens.append((codigo, nome))
    if incluir_vazio:
        return [("", "---------")] + itens
    return itens


def obter_label_opcao_tecnica(
    grupo: str,
    codigo: str,
    fallback: list[tuple[str, str]] | None = None,
) -> str:
    """Resolve o rótulo amigável de uma opção técnica a partir do banco."""
    if not codigo:
        return ""
    mapa = dict(listar_opcoes_tecnicas(grupo, fallback=fallback))
    return mapa.get(codigo, codigo)


def obter_nome_liga(codigo_liga: str) -> str:
    """Resolve o nome amigável de uma liga metálica a partir de LigaMetalicaConfig."""
    if not codigo_liga:
        return ""
    mapa = dict(listar_ligas_choices())
    return mapa.get(codigo_liga, codigo_liga)


