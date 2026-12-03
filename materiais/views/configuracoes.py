"""APIs JSON para gerenciamento das tabelas de configuração técnica de materiais."""

from __future__ import annotations

import json
import re
import unicodedata
from decimal import Decimal, InvalidOperation

from django.db.models import ProtectedError
from django.http import JsonResponse
from django.views import View

from materiais.models import (
    BitolaComercial,
    Cantoneira,
    Fixador,
    LigaMetalicaConfig,
    Material,
    MaterialAuxiliar,
    NormaTecnica,
    OpcaoTecnicaMaterial,
    RegraCodificacaoMaterial,
    TransmissaoMovimentacao,
    TuboPerfil,
)
from materiais.services.config_service import listar_opcoes_tecnicas


def _dec(val, permitir_zero: bool = False):
    raw = str(val if val is not None else "").strip().replace(",", ".")
    if not raw:
        return None
    try:
        num = Decimal(raw)
        if not permitir_zero and num <= 0:
            return None
        if permitir_zero and num < 0:
            return None
        return num
    except InvalidOperation:
        return None


def _int(val, default: int = 50) -> int:
    try:
        return max(0, int(str(val).strip()))
    except (TypeError, ValueError):
        return default


def _bool(val, default: bool = True) -> bool:
    if isinstance(val, bool):
        return val
    if val is None:
        return default
    return str(val).strip().lower() in ("1", "true", "sim", "on", "yes")


def _fmt_mm(val) -> str:
    if val is None:
        return ""
    return f"{val:f}".rstrip("0").rstrip(".").replace(".", ",")


def _ser_liga(obj: LigaMetalicaConfig) -> dict:
    return {
        "id": obj.id,
        "codigo": obj.codigo,
        "nome": obj.nome,
        "sigla_codigo": obj.sigla_codigo,
        "densidade_kg_m3": float(obj.densidade_kg_m3),
        "aliases": obj.aliases or "",
        "ordem": obj.ordem,
        "ativo": obj.ativo,
    }


def _ser_bitola(obj: BitolaComercial) -> dict:
    return {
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
        "tolerancia_mm": float(obj.tolerancia_mm) if obj.tolerancia_mm is not None else 0.2,
        "ativo": obj.ativo,
    }


def _ser_norma(obj: NormaTecnica) -> dict:
    return {
        "id": obj.id,
        "codigo": obj.codigo,
        "orgao": obj.orgao,
        "categoria_lm": obj.categoria_lm,
        "tipo_fixador_padrao": obj.tipo_fixador_padrao or "",
        "prefixo_codigo": obj.prefixo_codigo or "",
        "sufixo_codigo": obj.sufixo_codigo or "",
        "palavras_chave": obj.palavras_chave or "",
        "descricao": obj.descricao or "",
        "ativo": obj.ativo,
    }


def _ser_opcao(obj: OpcaoTecnicaMaterial) -> dict:
    return {
        "id": obj.id,
        "grupo": obj.grupo,
        "codigo": obj.codigo,
        "nome": obj.nome,
        "ordem": obj.ordem,
        "ativo": obj.ativo,
    }


def _ser_regra(obj: RegraCodificacaoMaterial) -> dict:
    return {
        "id": obj.id,
        "tipo_material": obj.tipo_material,
        "subtipo": obj.subtipo or "",
        "categoria_lm": obj.categoria_lm,
        "prefixo": obj.prefixo,
        "sufixo": obj.sufixo or "",
        "palavras_chave": obj.palavras_chave or "",
        "prioridade": obj.prioridade,
        "descricao": obj.descricao or "",
        "ativo": obj.ativo,
    }


def _montar_subtipos_por_tipo() -> dict[str, list[dict]]:
    """Retorna os subtipos permitidos para RegraCodificacaoMaterial agrupados por tipo_material."""
    fix_opcoes = list(listar_opcoes_tecnicas("tipo_fixador", fallback=list(Fixador.TipoFixador.choices)))
    fix_extras = [
        ("parafuso_sem_cabeca", "Parafuso Allen Sem Cabeça (DIN 916)"),
        ("anel_elastico", "Anel Elástico (DIN 471 / 472)"),
        ("chaveta", "Chaveta (DIN 6885)"),
    ]
    fix_map = {k: v for k, v in fix_opcoes}
    for k, v in fix_extras:
        fix_map.setdefault(k, v)

    tm_opcoes = list(
        listar_opcoes_tecnicas("subtipo_transmissao", fallback=list(TransmissaoMovimentacao.Subtipo.choices))
    )
    tubo_map = {k: v for k, v in TuboPerfil.Formato.choices}
    tubo_map.setdefault("metalon", "Metalon (Quadrado / Retangular)")

    return {
        Material.TipoMaterial.FIXADOR: [{"value": k, "label": v} for k, v in fix_map.items()],
        Material.TipoMaterial.TRANSMISSAO_MOVIMENTACAO: [{"value": k, "label": v} for k, v in tm_opcoes],
        Material.TipoMaterial.TUBO_PERFIL: [{"value": k, "label": v} for k, v in tubo_map.items()],
        Material.TipoMaterial.CANTONEIRA: [{"value": k, "label": v} for k, v in Cantoneira.TipoAbas.choices],
        Material.TipoMaterial.AUXILIAR: [{"value": k, "label": v} for k, v in MaterialAuxiliar.Subtipo.choices],
    }


class ConfiguracoesMateriaisApiView(View):
    """Lista todas as tabelas de configuração técnica de materiais para o modal React."""

    def get(self, request):
        pode_editar = bool(request.user.is_authenticated and request.user.is_superuser)
        return JsonResponse(
            {
                "pode_editar": pode_editar,
                "ligas": [_ser_liga(x) for x in LigaMetalicaConfig.objects.all()],
                "bitolas": [_ser_bitola(x) for x in BitolaComercial.objects.all()],
                "normas": [_ser_norma(x) for x in NormaTecnica.objects.all()],
                "opcoes": [_ser_opcao(x) for x in OpcaoTecnicaMaterial.objects.all()],
                "regras": [_ser_regra(x) for x in RegraCodificacaoMaterial.objects.all()],
                "choices": {
                    "formatos_tubo": [
                        {"value": v, "label": l} for v, l in TuboPerfil.Formato.choices
                    ],
                    "tipos_abas": [
                        {"value": v, "label": l} for v, l in Cantoneira.TipoAbas.choices
                    ],
                    "orgaos_norma": [
                        {"value": v, "label": l} for v, l in NormaTecnica.Orgao.choices
                    ],
                    "categorias_lm_norma": [
                        {"value": v, "label": l} for v, l in NormaTecnica.CategoriaLM.choices
                    ],
                    "categorias_lm_regra": [
                        {"value": v, "label": l} for v, l in RegraCodificacaoMaterial.CategoriaLM.choices
                    ],
                    "grupos_opcoes": [
                        {"value": v, "label": l} for v, l in OpcaoTecnicaMaterial.Grupo.choices
                    ],
                    "tipos_material": [
                        {"value": v, "label": l} for v, l in Material.TipoMaterial.choices
                    ],
                    "subtipos_por_tipo": _montar_subtipos_por_tipo(),
                },
            }
        )


class ConfiguracoesMateriaisMutacaoApiView(View):
    """Cria, edita, alterna status ativo ou exclui registros das tabelas de configuração (somente superuser)."""

    def post(self, request, entidade: str):
        if not (request.user.is_authenticated and request.user.is_superuser):
            return JsonResponse(
                {
                    "success": False,
                    "error": "Permissão negada. Apenas superusuários podem alterar as configurações de materiais.",
                },
                status=403,
            )

        try:
            body = json.loads(request.body.decode("utf-8") or "{}")
        except (ValueError, UnicodeDecodeError):
            return JsonResponse({"success": False, "error": "Payload JSON inválido."}, status=400)

        acao = (body.get("acao") or "criar").strip().lower()
        handlers = {
            "liga": self._handle_liga,
            "bitola": self._handle_bitola,
            "norma": self._handle_norma,
            "opcao": self._handle_opcao,
            "regra": self._handle_regra,
        }
        handler = handlers.get(entidade)
        if not handler:
            return JsonResponse({"success": False, "error": "Entidade de configuração inválida."}, status=400)

        return handler(acao, body)

    def _toggle_ou_excluir(self, model_cls, serializer, acao: str, body: dict):
        if acao not in ("toggle_ativo", "excluir"):
            return None
        pk = body.get("id")
        obj = model_cls.objects.filter(pk=pk).first()
        if not obj:
            return JsonResponse({"success": False, "error": "Registro não encontrado."}, status=404)

        if acao == "toggle_ativo":
            obj.ativo = not obj.ativo
            obj.save(update_fields=["ativo"])
            return JsonResponse({"success": True, "item": serializer(obj)})

        if acao == "excluir":
            try:
                obj.delete()
                return JsonResponse({"success": True, "deleted_id": pk})
            except ProtectedError:
                return JsonResponse(
                    {
                        "success": False,
                        "error": "Este registro está em uso e não pode ser excluído (inative-o).",
                    },
                    status=400,
                )

        return None

    def _handle_liga(self, acao: str, body: dict):
        resp = self._toggle_ou_excluir(LigaMetalicaConfig, _ser_liga, acao, body)
        if resp is not None:
            return resp

        pk = body.get("id") if acao == "editar" else None
        obj = LigaMetalicaConfig.objects.filter(pk=pk).first() if pk else None
        if acao == "editar" and not obj:
            return JsonResponse({"success": False, "error": "Liga não encontrada."}, status=404)

        codigo = " ".join((body.get("codigo") or "").strip().upper().split())[:40]
        nome = (body.get("nome") or "").strip()[:120] or codigo
        sigla = (body.get("sigla_codigo") or "").strip().upper()[:16] or (codigo.split()[-1][:10] if codigo else "")
        densidade = _dec(body.get("densidade_kg_m3"))
        aliases = (body.get("aliases") or "").strip()[:255]
        ordem = _int(body.get("ordem"), 50)
        ativo = _bool(body.get("ativo"), True)

        if not codigo:
            return JsonResponse({"success": False, "error": "Informe o código da liga."}, status=400)
        if densidade is None:
            return JsonResponse({"success": False, "error": "Informe uma densidade válida (kg/m³)."}, status=400)

        dup = LigaMetalicaConfig.objects.filter(codigo__iexact=codigo)
        if obj:
            dup = dup.exclude(pk=obj.pk)
        if dup.exists():
            return JsonResponse({"success": False, "error": f"A liga '{codigo}' já está cadastrada."}, status=400)

        if obj:
            obj.codigo = codigo
            obj.nome = nome
            obj.sigla_codigo = sigla
            obj.densidade_kg_m3 = densidade
            obj.aliases = aliases
            obj.ordem = ordem
            obj.ativo = ativo
            obj.save()
        else:
            obj = LigaMetalicaConfig.objects.create(
                codigo=codigo,
                nome=nome,
                sigla_codigo=sigla,
                densidade_kg_m3=densidade,
                aliases=aliases or codigo,
                ordem=ordem,
                ativo=ativo,
            )
        return JsonResponse({"success": True, "item": _ser_liga(obj)})

    def _handle_bitola(self, acao: str, body: dict):
        resp = self._toggle_ou_excluir(BitolaComercial, _ser_bitola, acao, body)
        if resp is not None:
            return resp

        pk = body.get("id") if acao == "editar" else None
        obj = BitolaComercial.objects.filter(pk=pk).first() if pk else None
        if acao == "editar" and not obj:
            return JsonResponse({"success": False, "error": "Bitola não encontrada."}, status=404)

        tipo = (body.get("tipo_material") or (obj.tipo_material if obj else "")).strip().lower()
        tipos_validos = {c[0] for c in BitolaComercial.TipoEstrutural.choices}
        if tipo not in tipos_validos:
            return JsonResponse({"success": False, "error": "Tipo estrutural inválido."}, status=400)

        formato = (body.get("formato") or "").strip().lower()[:30] if tipo == "tubo_perfil" else ""
        tipo_abas = (body.get("tipo_abas") or "iguais").strip().lower()[:15] if tipo == "cantoneira" else ""
        esp = _dec(body.get("espessura_mm"))
        larg = _dec(body.get("largura_mm"))
        aba_b = _dec(body.get("aba_b_mm"))
        alt = _dec(body.get("altura_mm"))
        diam = _dec(body.get("diametro_externo_mm"))
        tol = _dec(body.get("tolerancia_mm"), permitir_zero=True)
        if tol is None:
            tol = Decimal("0.200")
        ativo = _bool(body.get("ativo"), True)
        rotulo = (body.get("rotulo") or "").strip()[:100]

        if tipo == "chapa":
            if esp is None:
                return JsonResponse({"success": False, "error": "Informe a espessura (mm)."}, status=400)
            if not rotulo:
                rotulo = f"{_fmt_mm(esp)} mm"
        elif tipo == "barra_chata":
            if larg is None or esp is None:
                return JsonResponse({"success": False, "error": "Informe largura e espessura (mm)."}, status=400)
            if not rotulo:
                rotulo = f"{_fmt_mm(larg)} × {_fmt_mm(esp)} mm"
        elif tipo == "cantoneira":
            if tipo_abas not in ("iguais", "desiguais"):
                tipo_abas = "iguais"
            if larg is None or esp is None:
                return JsonResponse({"success": False, "error": "Informe aba e espessura (mm)."}, status=400)
            if tipo_abas == "iguais":
                aba_b = larg
            elif aba_b is None:
                return JsonResponse({"success": False, "error": "Informe a Aba B (mm)."}, status=400)
            if not rotulo:
                rotulo = (
                    f"{_fmt_mm(larg)} × {_fmt_mm(aba_b)} × {_fmt_mm(esp)} mm"
                    if tipo_abas == "desiguais"
                    else f"{_fmt_mm(larg)} × {_fmt_mm(esp)} mm"
                )
        elif tipo == "tubo_perfil":
            if formato in ("tubo_quadrado", "barra_quadrada") and alt is not None:
                larg = alt
            if not rotulo:
                if diam and esp:
                    rotulo = f"Ø {_fmt_mm(diam)} × {_fmt_mm(esp)} mm"
                elif diam:
                    rotulo = f"Ø {_fmt_mm(diam)} mm"
                elif alt and larg and esp:
                    rotulo = f"{_fmt_mm(alt)} × {_fmt_mm(larg)} × {_fmt_mm(esp)} mm"
                elif alt and larg:
                    rotulo = f"{_fmt_mm(alt)} × {_fmt_mm(larg)} mm"
                else:
                    return JsonResponse({"success": False, "error": "Informe o rótulo ou dimensões válidas."}, status=400)

        dup = BitolaComercial.objects.filter(tipo_material=tipo, rotulo__iexact=rotulo)
        if obj:
            dup = dup.exclude(pk=obj.pk)
        if dup.exists():
            return JsonResponse({"success": False, "error": f"Já existe a bitola '{rotulo}' neste tipo."}, status=400)

        if obj:
            obj.tipo_material = tipo
            obj.rotulo = rotulo
            obj.formato = formato
            obj.tipo_abas = tipo_abas
            obj.espessura_mm = esp
            obj.largura_mm = larg
            obj.aba_b_mm = aba_b
            obj.altura_mm = alt
            obj.diametro_externo_mm = diam
            obj.tolerancia_mm = tol
            obj.ativo = ativo
            obj.save()
        else:
            obj = BitolaComercial.objects.create(
                tipo_material=tipo,
                rotulo=rotulo,
                formato=formato,
                tipo_abas=tipo_abas,
                espessura_mm=esp,
                largura_mm=larg,
                aba_b_mm=aba_b,
                altura_mm=alt,
                diametro_externo_mm=diam,
                tolerancia_mm=tol,
                ativo=ativo,
            )
        return JsonResponse({"success": True, "item": _ser_bitola(obj)})

    def _handle_norma(self, acao: str, body: dict):
        resp = self._toggle_ou_excluir(NormaTecnica, _ser_norma, acao, body)
        if resp is not None:
            return resp

        pk = body.get("id") if acao == "editar" else None
        obj = NormaTecnica.objects.filter(pk=pk).first() if pk else None
        if acao == "editar" and not obj:
            return JsonResponse({"success": False, "error": "Norma não encontrada."}, status=404)

        codigo = " ".join((body.get("codigo") or "").strip().upper().split())[:40]
        if not codigo:
            return JsonResponse({"success": False, "error": "Informe o código da norma."}, status=400)

        orgao = (body.get("orgao") or "").strip().upper()
        if orgao not in {c[0] for c in NormaTecnica.Orgao.choices}:
            orgao = NormaTecnica.Orgao.DIN

        categoria_lm = (body.get("categoria_lm") or NormaTecnica.CategoriaLM.FIXADOR).strip().lower()
        if categoria_lm not in {c[0] for c in NormaTecnica.CategoriaLM.choices}:
            categoria_lm = NormaTecnica.CategoriaLM.FIXADOR

        dup = NormaTecnica.objects.filter(codigo__iexact=codigo)
        if obj:
            dup = dup.exclude(pk=obj.pk)
        if dup.exists():
            return JsonResponse({"success": False, "error": f"A norma '{codigo}' já existe."}, status=400)

        campos = {
            "codigo": codigo,
            "orgao": orgao,
            "categoria_lm": categoria_lm,
            "tipo_fixador_padrao": (body.get("tipo_fixador_padrao") or "").strip().lower()[:30],
            "prefixo_codigo": (body.get("prefixo_codigo") or "").strip().upper()[:20],
            "sufixo_codigo": (body.get("sufixo_codigo") or "").strip().upper()[:20],
            "palavras_chave": (body.get("palavras_chave") or "").strip()[:255],
            "descricao": (body.get("descricao") or "").strip()[:255],
            "ativo": _bool(body.get("ativo"), True),
        }
        if obj:
            for k, v in campos.items():
                setattr(obj, k, v)
            obj.save()
        else:
            obj = NormaTecnica.objects.create(**campos)
        return JsonResponse({"success": True, "item": _ser_norma(obj)})

    def _handle_opcao(self, acao: str, body: dict):
        resp = self._toggle_ou_excluir(OpcaoTecnicaMaterial, _ser_opcao, acao, body)
        if resp is not None:
            return resp

        pk = body.get("id") if acao == "editar" else None
        obj = OpcaoTecnicaMaterial.objects.filter(pk=pk).first() if pk else None
        if acao == "editar" and not obj:
            return JsonResponse({"success": False, "error": "Opção técnica não encontrada."}, status=404)

        grupo = (body.get("grupo") or (obj.grupo if obj else "")).strip().lower()
        if grupo not in {c[0] for c in OpcaoTecnicaMaterial.Grupo.choices}:
            return JsonResponse({"success": False, "error": "Grupo de opção técnica inválido."}, status=400)

        nome = (body.get("nome") or "").strip()[:120]
        if not nome:
            return JsonResponse({"success": False, "error": "Informe o nome da opção."}, status=400)

        codigo = (body.get("codigo") or "").strip().lower()[:40]
        if not codigo:
            if grupo in ("rosca_metrica", "rosca_polegada"):
                codigo = nome.lower().replace(" ", "_")[:40]
            else:
                norm = unicodedata.normalize("NFKD", nome).encode("ascii", "ignore").decode("ascii")
                codigo = re.sub(r"[^a-z0-9]+", "_", norm.lower()).strip("_")[:40]
        if not codigo:
            return JsonResponse({"success": False, "error": "Código inválido."}, status=400)

        dup = OpcaoTecnicaMaterial.objects.filter(grupo=grupo, codigo__iexact=codigo)
        if obj:
            dup = dup.exclude(pk=obj.pk)
        if dup.exists():
            return JsonResponse({"success": False, "error": f"Já existe o código '{codigo}' neste grupo."}, status=400)

        ordem = _int(body.get("ordem"), 50)
        ativo = _bool(body.get("ativo"), True)
        if obj:
            obj.grupo = grupo
            obj.codigo = codigo
            obj.nome = nome
            obj.ordem = ordem
            obj.ativo = ativo
            obj.save()
        else:
            obj = OpcaoTecnicaMaterial.objects.create(
                grupo=grupo, codigo=codigo, nome=nome, ordem=ordem, ativo=ativo
            )
        return JsonResponse({"success": True, "item": _ser_opcao(obj)})

    def _handle_regra(self, acao: str, body: dict):
        resp = self._toggle_ou_excluir(RegraCodificacaoMaterial, _ser_regra, acao, body)
        if resp is not None:
            return resp

        pk = body.get("id") if acao == "editar" else None
        obj = RegraCodificacaoMaterial.objects.filter(pk=pk).first() if pk else None
        if acao == "editar" and not obj:
            return JsonResponse({"success": False, "error": "Regra não encontrada."}, status=404)

        tipo_material = (body.get("tipo_material") or "").strip().lower()[:30]
        subtipo = (body.get("subtipo") or "").strip().lower()[:50]
        prefixo = (body.get("prefixo") or "").strip().upper()[:24]
        if not tipo_material or not prefixo:
            return JsonResponse(
                {"success": False, "error": "Informe o tipo de material e o prefixo do código."},
                status=400,
            )

        subtipos_validos = {
            c["value"] for c in _montar_subtipos_por_tipo().get(tipo_material, [])
        }
        if subtipo and subtipos_validos and subtipo not in subtipos_validos:
            return JsonResponse(
                {"success": False, "error": f"Subtipo '{subtipo}' não é válido para o tipo selecionado."},
                status=400,
            )

        categoria_lm = (body.get("categoria_lm") or RegraCodificacaoMaterial.CategoriaLM.ESTRUTURAL).strip().lower()
        if categoria_lm not in {c[0] for c in RegraCodificacaoMaterial.CategoriaLM.choices}:
            categoria_lm = RegraCodificacaoMaterial.CategoriaLM.ESTRUTURAL

        dup = RegraCodificacaoMaterial.objects.filter(
            tipo_material__iexact=tipo_material,
            subtipo__iexact=subtipo,
            prefixo__iexact=prefixo,
        )
        if obj:
            dup = dup.exclude(pk=obj.pk)
        if dup.exists():
            return JsonResponse(
                {"success": False, "error": f"Já existe regra para {tipo_material}/{subtipo or 'padrao'} ({prefixo})."},
                status=400,
            )

        campos = {
            "tipo_material": tipo_material,
            "subtipo": subtipo,
            "categoria_lm": categoria_lm,
            "prefixo": prefixo,
            "sufixo": (body.get("sufixo") or "").strip().upper()[:20],
            "palavras_chave": (body.get("palavras_chave") or "").strip()[:350],
            "prioridade": _int(body.get("prioridade"), 50),
            "descricao": (body.get("descricao") or "").strip()[:200],
            "ativo": _bool(body.get("ativo"), True),
        }
        if obj:
            for k, v in campos.items():
                setattr(obj, k, v)
            obj.save()
        else:
            obj = RegraCodificacaoMaterial.objects.create(**campos)
        return JsonResponse({"success": True, "item": _ser_regra(obj)})
