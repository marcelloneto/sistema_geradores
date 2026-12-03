"""Views do Catálogo principal de Materiais (shell React + APIs JSON)."""

from __future__ import annotations

import json

from django.contrib import messages
from django.http import JsonResponse
from django.middleware.csrf import get_token
from django.shortcuts import render
from django.urls import reverse
from django.utils.decorators import method_decorator
from django.views import View
from django.views.decorators.csrf import ensure_csrf_cookie

from cadastros.models import Fornecedor
from materiais.models import Material
from materiais.services.catalogo_service import (
    executar_acao_lote_materiais,
    serializar_materiais_queryset,
)


@method_decorator(ensure_csrf_cookie, name="dispatch")
class MaterialListView(View):
    def get(self, request):
        materiais_data = serializar_materiais_queryset()
        fornecedores_data = list(
            Fornecedor.objects.filter(ativo=True).order_by("nome").values("id", "nome")
        )
        mensagens_flash = [
            {"tags": m.tags or "info", "text": str(m)}
            for m in messages.get_messages(request)
        ]

        initial_data = {
            "materiais": materiais_data,
            "fornecedores": fornecedores_data,
            "familias": [
                {"codigo": codigo, "label": label}
                for codigo, label in Material.TipoMaterial.choices
            ],
            "grupos_materiais": [
                {"codigo": codigo, "label": label}
                for codigo, label in Material.GrupoMaterial.choices
            ],
            "filtros_iniciais": {
                "tipo": request.GET.get("tipo", "").strip(),
                "fornecedor": request.GET.get("fornecedor", "").strip(),
                "status": request.GET.get("status", "").strip(),
                "q": request.GET.get("q", "").strip(),
            },
            "urls": {
                "portal_home": reverse("portal:home"),
                "novo_painel": reverse("materiais:material_novo_painel"),
                "api_lista": reverse("materiais:api_lista"),
                "api_lote": reverse("materiais:api_lote"),
                "api_configuracoes": reverse("materiais:api_configuracoes"),
            },
            "mensagens": mensagens_flash,
            "csrf_token": get_token(request),
        }

        return render(request, "materiais/lista.html", {"initial_data": initial_data})


class MaterialApiListView(View):
    def get(self, request):
        return JsonResponse({"materiais": serializar_materiais_queryset()})


class MaterialApiLoteView(View):
    def post(self, request):
        try:
            body = json.loads(request.body.decode("utf-8") or "{}")
        except (ValueError, UnicodeDecodeError):
            return JsonResponse({"error": "Payload inválido."}, status=400)

        ids = body.get("ids") or []
        acao = body.get("acao", "excluir")
        if not ids:
            return JsonResponse({"error": "Nenhum material selecionado."}, status=400)

        resultado = executar_acao_lote_materiais(ids=ids, acao=acao)
        return JsonResponse(
            {
                "materiais": serializar_materiais_queryset(),
                "mensagem": resultado["mensagem"],
                "tipo": resultado["tipo"],
            }
        )


class LigaApiCriarView(View):
    """Cria rapidamente uma nova liga metálica em LigaMetalicaConfig sem sair do drawer."""

    def post(self, request):
        from decimal import Decimal, InvalidOperation
        from materiais.models import LigaMetalicaConfig

        try:
            body = json.loads(request.body.decode("utf-8") or "{}")
        except (ValueError, UnicodeDecodeError):
            return JsonResponse({"success": False, "error": "Payload JSON inválido."}, status=400)

        codigo = " ".join((body.get("codigo") or "").strip().upper().split())[:40]
        nome = (body.get("nome") or "").strip()[:120]
        sigla = (body.get("sigla_codigo") or "").strip().upper()[:16]
        aliases = (body.get("aliases") or "").strip()[:255]
        dens_raw = str(body.get("densidade_kg_m3") or "").strip().replace(",", ".")

        if not codigo:
            return JsonResponse({"success": False, "error": "Informe o código da liga (ex.: AISI 410)."}, status=400)
        if not nome:
            nome = codigo
        if not sigla:
            sigla = codigo.split()[-1][:10]

        try:
            densidade = Decimal(dens_raw) if dens_raw else Decimal("7850.00")
            if densidade <= 0:
                raise InvalidOperation()
        except InvalidOperation:
            return JsonResponse({"success": False, "error": "Informe uma densidade válida em kg/m³."}, status=400)

        if LigaMetalicaConfig.objects.filter(codigo__iexact=codigo).exists():
            return JsonResponse(
                {"success": False, "error": f"Já existe uma liga cadastrada com o código '{codigo}'."},
                status=400,
            )

        obj = LigaMetalicaConfig.objects.create(
            codigo=codigo,
            nome=nome,
            sigla_codigo=sigla,
            densidade_kg_m3=densidade,
            aliases=aliases or codigo,
            ordem=80,
            ativo=True,
        )
        return JsonResponse(
            {
                "success": True,
                "liga": {
                    "codigo": obj.codigo,
                    "nome": obj.nome,
                    "sigla_codigo": obj.sigla_codigo,
                    "densidade_kg_m3": float(obj.densidade_kg_m3),
                },
            }
        )


def _dec_opcional(val):
    from decimal import Decimal, InvalidOperation

    raw = str(val if val is not None else "").strip().replace(",", ".")
    if not raw:
        return None
    try:
        num = Decimal(raw)
        if num <= 0:
            return None
        return num
    except InvalidOperation:
        return None


def _fmt_mm_rotulo(val) -> str:
    if val is None:
        return ""
    return f"{val:f}".rstrip("0").rstrip(".").replace(".", ",")


class BitolaApiCriarView(View):
    """Cria rapidamente uma nova BitolaComercial sem sair do drawer."""

    def post(self, request):
        from materiais.models import BitolaComercial

        try:
            body = json.loads(request.body.decode("utf-8") or "{}")
        except (ValueError, UnicodeDecodeError):
            return JsonResponse({"success": False, "error": "Payload JSON inválido."}, status=400)

        tipo = (body.get("tipo_material") or "").strip().lower()
        tipos_validos = {c[0] for c in BitolaComercial.TipoEstrutural.choices}
        if tipo not in tipos_validos:
            return JsonResponse({"success": False, "error": "Tipo estrutural inválido."}, status=400)

        formato = (body.get("formato") or "").strip().lower()[:30]
        tipo_abas = (body.get("tipo_abas") or "").strip().lower()[:15]
        esp = _dec_opcional(body.get("espessura_mm"))
        larg = _dec_opcional(body.get("largura_mm"))
        aba_b = _dec_opcional(body.get("aba_b_mm"))
        alt = _dec_opcional(body.get("altura_mm"))
        diam = _dec_opcional(body.get("diametro_externo_mm"))
        rotulo = (body.get("rotulo") or "").strip()[:100]

        if tipo == "chapa":
            if esp is None:
                return JsonResponse({"success": False, "error": "Informe a espessura (mm) da chapa."}, status=400)
            if not rotulo:
                rotulo = f"{_fmt_mm_rotulo(esp)} mm"
        elif tipo == "barra_chata":
            if larg is None or esp is None:
                return JsonResponse(
                    {"success": False, "error": "Informe a largura e a espessura (mm) da barra chata."},
                    status=400,
                )
            if not rotulo:
                rotulo = f"{_fmt_mm_rotulo(larg)} × {_fmt_mm_rotulo(esp)} mm"
        elif tipo == "cantoneira":
            if tipo_abas not in ("iguais", "desiguais"):
                tipo_abas = "iguais"
            if larg is None or esp is None:
                return JsonResponse(
                    {"success": False, "error": "Informe a aba (mm) e a espessura (mm) da cantoneira."},
                    status=400,
                )
            if tipo_abas == "iguais":
                aba_b = larg
            elif aba_b is None:
                return JsonResponse(
                    {"success": False, "error": "Informe a Aba B (mm) para cantoneira de abas desiguais."},
                    status=400,
                )
            if not rotulo:
                if tipo_abas == "desiguais":
                    rotulo = f"{_fmt_mm_rotulo(larg)} × {_fmt_mm_rotulo(aba_b)} × {_fmt_mm_rotulo(esp)} mm"
                else:
                    rotulo = f"{_fmt_mm_rotulo(larg)} × {_fmt_mm_rotulo(esp)} mm"
        elif tipo == "tubo_perfil":
            if formato in ("tubo_quadrado", "barra_quadrada") and alt is not None:
                larg = alt
            if formato == "barra_redonda" and diam is None:
                return JsonResponse({"success": False, "error": "Informe o diâmetro externo (mm)."}, status=400)
            if formato == "tubo_redondo" and (diam is None or esp is None):
                return JsonResponse(
                    {"success": False, "error": "Informe diâmetro externo e espessura da parede (mm)."},
                    status=400,
                )
            if formato == "barra_quadrada" and alt is None:
                return JsonResponse({"success": False, "error": "Informe o lado (mm)."}, status=400)
            if formato == "tubo_quadrado" and (alt is None or esp is None):
                return JsonResponse(
                    {"success": False, "error": "Informe o lado e a espessura da parede (mm)."},
                    status=400,
                )
            if formato in ("tubo_retangular", "perfil_u", "perfil_i") and (
                alt is None or larg is None or esp is None
            ):
                return JsonResponse(
                    {"success": False, "error": "Informe altura, largura e espessura da parede (mm)."},
                    status=400,
                )
            if not rotulo:
                if diam and esp:
                    rotulo = f"Ø {_fmt_mm_rotulo(diam)} × {_fmt_mm_rotulo(esp)} mm"
                elif diam:
                    rotulo = f"Ø {_fmt_mm_rotulo(diam)} mm"
                elif alt and larg and esp:
                    rotulo = f"{_fmt_mm_rotulo(alt)} × {_fmt_mm_rotulo(larg)} × {_fmt_mm_rotulo(esp)} mm"
                elif alt and larg:
                    rotulo = f"{_fmt_mm_rotulo(alt)} × {_fmt_mm_rotulo(larg)} mm"
                else:
                    return JsonResponse({"success": False, "error": "Informe o rótulo da bitola."}, status=400)

        if BitolaComercial.objects.filter(tipo_material=tipo, rotulo__iexact=rotulo).exists():
            return JsonResponse(
                {"success": False, "error": f"Já existe uma bitola cadastrada com o rótulo '{rotulo}'."},
                status=400,
            )

        obj = BitolaComercial.objects.create(
            tipo_material=tipo,
            rotulo=rotulo,
            formato=formato if tipo == "tubo_perfil" else "",
            tipo_abas=tipo_abas if tipo == "cantoneira" else "",
            espessura_mm=esp,
            largura_mm=larg,
            aba_b_mm=aba_b,
            altura_mm=alt,
            diametro_externo_mm=diam,
            ativo=True,
        )
        return JsonResponse(
            {
                "success": True,
                "bitola": {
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
                },
            }
        )


class OpcaoTecnicaApiCriarView(View):
    """Cria rapidamente uma opção técnica em OpcaoTecnicaMaterial (roscas, substratos, bases, subtipos)."""

    def post(self, request):
        import re
        import unicodedata
        from materiais.models import OpcaoTecnicaMaterial

        try:
            body = json.loads(request.body.decode("utf-8") or "{}")
        except (ValueError, UnicodeDecodeError):
            return JsonResponse({"success": False, "error": "Payload JSON inválido."}, status=400)

        grupo = (body.get("grupo") or "").strip().lower()
        grupos_validos = {c[0] for c in OpcaoTecnicaMaterial.Grupo.choices}
        if grupo not in grupos_validos:
            return JsonResponse({"success": False, "error": "Grupo de opção técnica inválido."}, status=400)

        nome = (body.get("nome") or "").strip()[:120]
        codigo = (body.get("codigo") or "").strip()[:40]
        if not nome:
            return JsonResponse({"success": False, "error": "Informe o nome / valor da nova opção."}, status=400)

        if not codigo:
            if grupo in ("rosca_metrica", "rosca_polegada"):
                codigo = nome.lower().replace(" ", "_")[:40]
            else:
                norm = unicodedata.normalize("NFKD", nome).encode("ascii", "ignore").decode("ascii")
                codigo = re.sub(r"[^a-z0-9]+", "_", norm.lower()).strip("_")[:40]
        else:
            codigo = codigo.lower()

        if not codigo:
            return JsonResponse({"success": False, "error": "Não foi possível gerar um código válido."}, status=400)

        if OpcaoTecnicaMaterial.objects.filter(grupo=grupo, codigo__iexact=codigo).exists():
            return JsonResponse(
                {"success": False, "error": f"Já existe uma opção cadastrada com o código '{codigo}' neste grupo."},
                status=400,
            )
        if OpcaoTecnicaMaterial.objects.filter(grupo=grupo, nome__iexact=nome).exists():
            return JsonResponse(
                {"success": False, "error": f"A opção '{nome}' já está cadastrada."},
                status=400,
            )

        obj = OpcaoTecnicaMaterial.objects.create(
            grupo=grupo,
            codigo=codigo,
            nome=nome,
            ordem=80,
            ativo=True,
        )
        return JsonResponse(
            {
                "success": True,
                "opcao": {
                    "grupo": obj.grupo,
                    "codigo": obj.codigo,
                    "nome": obj.nome,
                },
            }
        )


class NormaTecnicaApiCriarView(View):
    """Cria rapidamente uma nova NormaTecnica (ex.: DIN 912, ISO 4017) sem sair do drawer."""

    def post(self, request):
        from materiais.models import NormaTecnica

        try:
            body = json.loads(request.body.decode("utf-8") or "{}")
        except (ValueError, UnicodeDecodeError):
            return JsonResponse({"success": False, "error": "Payload JSON inválido."}, status=400)

        codigo = " ".join((body.get("codigo") or "").strip().upper().split())[:40]
        orgao = (body.get("orgao") or "").strip().upper()
        categoria_lm = (body.get("categoria_lm") or NormaTecnica.CategoriaLM.FIXADOR).strip().lower()
        tipo_fixador_padrao = (body.get("tipo_fixador_padrao") or "").strip().lower()[:30]
        prefixo_codigo = (body.get("prefixo_codigo") or "").strip().upper()[:20]
        descricao = (body.get("descricao") or "").strip()[:255]

        if not codigo:
            return JsonResponse({"success": False, "error": "Informe o código da norma (ex.: DIN 912)."}, status=400)

        orgaos_validos = {c[0] for c in NormaTecnica.Orgao.choices}
        if orgao not in orgaos_validos:
            prefixo_norma = codigo.split()[0]
            orgao = prefixo_norma if prefixo_norma in orgaos_validos else NormaTecnica.Orgao.OUTRO

        cats_validas = {c[0] for c in NormaTecnica.CategoriaLM.choices}
        if categoria_lm not in cats_validas:
            categoria_lm = NormaTecnica.CategoriaLM.FIXADOR

        if NormaTecnica.objects.filter(codigo__iexact=codigo).exists():
            return JsonResponse(
                {"success": False, "error": f"A norma '{codigo}' já está cadastrada."},
                status=400,
            )

        obj = NormaTecnica.objects.create(
            codigo=codigo,
            orgao=orgao,
            categoria_lm=categoria_lm,
            tipo_fixador_padrao=tipo_fixador_padrao,
            prefixo_codigo=prefixo_codigo,
            descricao=descricao,
            ativo=True,
        )
        return JsonResponse(
            {
                "success": True,
                "norma": {
                    "codigo": obj.codigo,
                    "orgao": obj.orgao,
                    "tipo_fixador_padrao": obj.tipo_fixador_padrao,
                    "prefixo_codigo": obj.prefixo_codigo,
                    "descricao": obj.descricao,
                },
            }
        )

