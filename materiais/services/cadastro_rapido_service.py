"""
Serviço de cadastro rápido de materiais no catálogo (usado pelo pop-up da Lista de Materiais).
"""

from __future__ import annotations

from decimal import Decimal, InvalidOperation

from cadastros.models import Fornecedor, UnidadeMedida
from materiais.models import (
    BarraChata,
    Cantoneira,
    Chapa,
    Fixador,
    LigaMetalica,
    Material,
    MaterialAuxiliar,
    PrecoFornecedorMaterial,
    TransmissaoMovimentacao,
    TuboPerfil,
)


def _dec(val, default=None):
    s = str(val or "").strip().replace(",", ".")
    if not s:
        return default
    try:
        return Decimal(s)
    except InvalidOperation:
        return default


def criar_material_rapido(body: dict) -> tuple[bool, dict, int]:
    """
    Valida o payload JSON e cria rapidamente o material na subclasse apropriada.
    Retorna `(sucesso, payload_dict, http_status)`.
    """
    from materiais.services.config_service import (
        listar_ligas_choices,
        listar_opcoes_tecnicas,
        obter_densidade_liga,
    )

    tipo = (body.get("tipo") or "fixador").strip().lower()
    nome = (body.get("nome") or "").strip()[:150]
    codigo = (body.get("codigo_material") or "").strip().upper()[:150] or None
    descricao = (body.get("descricao") or "").strip()
    especificacao = (body.get("especificacao_tecnica") or "").strip()[:150]
    liga = (body.get("liga_metalica") or "").strip()
    ligas_validas = {c[0] for c in listar_ligas_choices()}
    if liga not in ligas_validas:
        liga = (
            LigaMetalica.LIGA_ACO
            if tipo in ("fixador", "transmissao_movimentacao")
            else LigaMetalica.AISI_1020
        )

    if especificacao and especificacao.lower() not in descricao.lower():
        descricao = f"{descricao} | Especificação: {especificacao}".strip(" |") if descricao else f"Especificação: {especificacao}"

    if not nome:
        return False, {"success": False, "error": "Informe o nome do material."}, 400
    if codigo and Material.objects.filter(codigo_material=codigo).exists():
        # Sugere código alternativo único para evitar colisão entre variantes da mesma liga
        base_cod = codigo[:135]
        idx = 2
        sugestao = f"{base_cod}-{idx}"
        while Material.objects.filter(codigo_material=sugestao).exists():
            idx += 1
            sugestao = f"{base_cod}-{idx}"
        return (
            False,
            {
                "success": False,
                "error": f"Já existe um material cadastrado com o código '{codigo}'. Use um código distinto (ex.: '{sugestao}').",
                "codigo_sugerido_alternativo": sugestao,
            },
            400,
        )

    densidade_informada = _dec(body.get("densidade_kg_m3"))
    densidade_padrao = obter_densidade_liga(liga)
    densidade_final = densidade_informada if (densidade_informada and densidade_informada > 0) else densidade_padrao

    un_kg = UnidadeMedida.objects.filter(simbolo__iexact="kg").first()
    un_un = UnidadeMedida.objects.filter(simbolo__iexact="un").first()
    unidade_padrao = un_un

    try:
        if tipo == "fixador":
            tipos_fix_validos = {
                c[0] for c in listar_opcoes_tecnicas("tipo_fixador", fallback=list(Fixador.TipoFixador.choices))
            }
            tipo_fix = (body.get("tipo_fixador") or Fixador.TipoFixador.PARAFUSO_ALLEN).strip()
            if tipo_fix not in tipos_fix_validos:
                tipo_fix = Fixador.TipoFixador.PARAFUSO_ALLEN
            obj = Fixador.objects.create(
                codigo_material=codigo,
                nome=nome,
                descricao=descricao,
                tipo_fixador=tipo_fix,
                norma=(body.get("norma") or "").strip()[:50],
                rosca_bitola=(body.get("rosca_bitola") or "—").strip()[:40],
                comprimento_mm=_dec(body.get("comprimento_mm")),
                liga_metalica=liga,
            )
            cat_lm = "fixador"
            unidade_padrao = un_un
        elif tipo == "transmissao_movimentacao":
            subtipos_tm_validos = {
                c[0]
                for c in listar_opcoes_tecnicas(
                    "subtipo_transmissao", fallback=list(TransmissaoMovimentacao.Subtipo.choices)
                )
            }
            sub = (body.get("subtipo") or TransmissaoMovimentacao.Subtipo.ROLAMENTO).strip()
            if sub not in subtipos_tm_validos:
                sub = TransmissaoMovimentacao.Subtipo.OUTRO
            obj = TransmissaoMovimentacao.objects.create(
                codigo_material=codigo,
                nome=nome,
                descricao=descricao,
                subtipo=sub,
                codigo_referencia=(body.get("codigo_referencia") or "").strip()[:80],
                fabricante_marca=(body.get("fabricante_marca") or "").strip()[:80],
                dimensoes_especificacao=(body.get("dimensoes_especificacao") or "").strip()[:150],
                liga_metalica=liga,
            )
            cat_lm = "transmissao"
            unidade_padrao = un_un
        elif tipo == "chapa":
            esp = _dec(body.get("espessura_mm"))
            if esp is None:
                return False, {"success": False, "error": "Informe a espessura (mm) da chapa."}, 400
            bitola = (body.get("bitola_comercial") or f"{esp} mm").strip()[:40]
            acab = (body.get("acabamento") or Chapa.Acabamento.LAMINADA_QUENTE).strip()
            if acab not in {c[0] for c in Chapa.Acabamento.choices}:
                acab = Chapa.Acabamento.LAMINADA_QUENTE
            peso_m2 = _dec(body.get("peso_especifico_kg_m2"))
            if peso_m2 is None and densidade_final and esp:
                peso_m2 = ((esp / Decimal("1000")) * densidade_final).quantize(Decimal("0.001"))
            obj = Chapa.objects.create(
                codigo_material=codigo,
                nome=nome,
                descricao=descricao,
                liga_metalica=liga,
                bitola_comercial=bitola,
                espessura_mm=esp,
                acabamento=acab,
                densidade_kg_m3=densidade_final,
                peso_especifico_kg_m2=peso_m2,
            )
            cat_lm = "estrutural"
            unidade_padrao = un_kg
        elif tipo == "barra_chata":
            esp = _dec(body.get("espessura_mm"))
            larg = _dec(body.get("largura_mm"))
            if esp is None or larg is None:
                return (
                    False,
                    {"success": False, "error": "Informe espessura e largura (mm) da barra chata."},
                    400,
                )
            obj = BarraChata.objects.create(
                codigo_material=codigo,
                nome=nome,
                descricao=descricao,
                liga_metalica=liga,
                bitola_comercial=(body.get("bitola_comercial") or "").strip()[:60],
                espessura_mm=esp,
                largura_mm=larg,
                densidade_kg_m3=densidade_final,
            )
            cat_lm = "estrutural"
            unidade_padrao = un_kg
        elif tipo == "cantoneira":
            aba = _dec(body.get("aba_a_mm"))
            esp = _dec(body.get("espessura_mm"))
            if aba is None or esp is None:
                return (
                    False,
                    {"success": False, "error": "Informe aba (mm) e espessura (mm) da cantoneira."},
                    400,
                )
            obj = Cantoneira.objects.create(
                codigo_material=codigo,
                nome=nome,
                descricao=descricao,
                liga_metalica=liga,
                bitola_comercial=(body.get("bitola_comercial") or "").strip()[:60],
                aba_a_mm=aba,
                aba_b_mm=aba,
                espessura_mm=esp,
                densidade_kg_m3=densidade_final,
            )
            cat_lm = "estrutural"
            unidade_padrao = un_kg
        elif tipo == "tubo_perfil":
            fmt = (body.get("formato") or TuboPerfil.Formato.TUBO_REDONDO).strip()
            if fmt not in {c[0] for c in TuboPerfil.Formato.choices}:
                fmt = TuboPerfil.Formato.OUTRO
            obj = TuboPerfil.objects.create(
                codigo_material=codigo,
                nome=nome,
                descricao=descricao,
                formato=fmt,
                liga_metalica=liga,
                bitola_comercial=(body.get("bitola_comercial") or "").strip()[:80],
                densidade_kg_m3=densidade_final,
            )
            cat_lm = "estrutural"
            unidade_padrao = un_kg
        else:
            obj = MaterialAuxiliar.objects.create(
                codigo_material=codigo,
                nome=nome,
                descricao=descricao,
                subtipo=MaterialAuxiliar.Subtipo.OUTRO,
                material_base="",
                especificacao_dimensional=(body.get("dimensoes_especificacao") or "").strip()[:150],
            )
            cat_lm = "materia_prima"
            unidade_padrao = un_un

        # Caso o payload informe dados comerciais opcionais, registra a cotação inicial
        fornecedor_id = body.get("fornecedor_id")
        preco_inicial = _dec(body.get("preco_unitario") or body.get("preco"))
        ref_forn = (body.get("referencia_fornecedor") or body.get("codigo_fornecedor") or "").strip()[:150]
        fornecedor_obj = (
            Fornecedor.objects.filter(pk=fornecedor_id).first()
            if fornecedor_id
            else None
        )
        if fornecedor_obj or preco_inicial is not None or ref_forn:
            PrecoFornecedorMaterial.objects.create(
                material=obj,
                fornecedor=fornecedor_obj,
                referencia_fornecedor=ref_forn,
                preco_unitario=preco_inicial,
                unidade_preco=unidade_padrao,
                prioridade=1,
                preferencial=True,
                ativo=True,
            )

        from organizador.identificador_mecanico import categoria_lm_para_tipo_catalogo

        cat_lm = categoria_lm_para_tipo_catalogo(obj.tipo_material) or cat_lm

        return (
            True,
            {
                "success": True,
                "item": {
                    "id": obj.id,
                    "codigo_material": obj.codigo_material or "",
                    "nome": obj.nome,
                    "tipo_material": obj.tipo_material,
                    "tipo_material_display": obj.get_tipo_material_display(),
                    "liga_metalica": getattr(obj, "liga_metalica", "") or "",
                    "norma": getattr(obj, "norma", "") or getattr(obj, "codigo_referencia", "") or "",
                    "categoria_item": cat_lm,
                },
            },
            200,
        )
    except Exception as exc:
        return False, {"success": False, "error": f"Erro ao cadastrar material: {exc}"}, 400
