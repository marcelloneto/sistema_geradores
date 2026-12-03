"""Views do Painel Lateral (Drawer) para visualização, criação e edição de materiais."""

from __future__ import annotations

import json

from django.db import transaction
from django.db.models import Prefetch
from django.shortcuts import get_object_or_404, render
from django.urls import reverse
from django.utils.decorators import method_decorator
from django.views import View
from django.views.decorators.csrf import ensure_csrf_cookie

from materiais.forms import (
    CONFIG_TIPOS_MATERIAL,
    ComponenteMisturaFormSet,
    obter_preco_fornecedor_formset,
)
from materiais.models import Material, PrecoFornecedorMaterial, ResinaVerniz
from materiais.services.config_service import (
    listar_bitolas_por_tipo,
    listar_normas_por_categoria,
    listar_opcoes_tecnicas,
    obter_densidade_liga,
    obter_mapa_densidades_ligas,
)
from materiais.services.resumo_service import obter_campos_tecnicos_exibicao


def _montar_config_mecanica_json(tipo_material: str) -> str:
    """Metadados dinâmicos (bitolas, densidades, siglas, roscas, normas, regras) para o drawer."""
    from materiais.models import LigaMetalicaConfig, RegraCodificacaoMaterial

    siglas_ligas = {
        cod: sigla
        for cod, sigla in LigaMetalicaConfig.objects.filter(ativo=True).values_list("codigo", "sigla_codigo")
    }
    regras_codificacao = list(
        RegraCodificacaoMaterial.objects.filter(ativo=True, tipo_material=tipo_material)
        .order_by("prioridade", "prefixo")
        .values("subtipo", "prefixo", "sufixo")
    )
    payload = {
        "tipo_material": tipo_material,
        "bitolas": listar_bitolas_por_tipo(tipo_material)
        if tipo_material in ("chapa", "barra_chata", "cantoneira", "tubo_perfil")
        else [],
        "densidades_ligas": obter_mapa_densidades_ligas(),
        "siglas_ligas": siglas_ligas,
        "regras_codificacao": regras_codificacao,
        "roscas_metricas": [nome for _, nome in listar_opcoes_tecnicas("rosca_metrica")]
        if tipo_material == "fixador"
        else [],
        "roscas_polegada": [nome for _, nome in listar_opcoes_tecnicas("rosca_polegada")]
        if tipo_material == "fixador"
        else [],
        "normas_fixador": [
            {
                "codigo": n["codigo"],
                "tipo_fixador_padrao": n["tipo_fixador_padrao"],
                "prefixo_codigo": n["prefixo_codigo"],
                "sufixo_codigo": n.get("sufixo_codigo", ""),
                "descricao": n["descricao"],
            }
            for n in listar_normas_por_categoria("fixador")
        ]
        if tipo_material == "fixador"
        else [],
        "url_criar_liga": reverse("materiais:api_criar_liga"),
        "url_criar_bitola": reverse("materiais:api_criar_bitola"),
        "url_criar_opcao_tecnica": reverse("materiais:api_criar_opcao_tecnica"),
        "url_criar_norma": reverse("materiais:api_criar_norma"),
    }
    return json.dumps(payload, ensure_ascii=False)


@method_decorator(ensure_csrf_cookie, name="dispatch")
class MaterialPainelView(View):
    """Renderiza e processa o parcial lateral para visualização e edição de um material."""

    template_name = "materiais/partials/detalhe_material.html"

    def _obter_material_e_form_cls(self, pk):
        precos_prefetch = Prefetch(
            "precos_fornecedores",
            queryset=PrecoFornecedorMaterial.objects.select_related(
                "fornecedor", "unidade_preco"
            ).order_by("-ativo", "-preferencial", "prioridade", "-data_cotacao", "id"),
        )
        base_obj = get_object_or_404(
            Material.objects.prefetch_related(precos_prefetch),
            pk=pk,
        )
        obj = base_obj.instancia_especifica
        config = CONFIG_TIPOS_MATERIAL.get(
            obj.tipo_material,
            CONFIG_TIPOS_MATERIAL[Material.TipoMaterial.AUXILIAR],
        )
        return obj, config["form"]

    def _carregar_precos_visualizacao(self, obj):
        return list(
            obj.precos_fornecedores.select_related("fornecedor", "unidade_preco")
            .order_by("-ativo", "-preferencial", "prioridade", "-data_cotacao", "id")
        )

    def get(self, request, pk):
        obj, form_cls = self._obter_material_e_form_cls(pk)
        modo = request.GET.get("modo", "visualizar")

        context = {
            "material": obj,
            "modo": modo,
            "tipo_label": obj.get_tipo_material_display(),
            "tipo_selecionado": obj.tipo_material,
        }

        if modo == "editar":
            context["form"] = form_cls(instance=obj)
            context["config_mecanica_json"] = _montar_config_mecanica_json(obj.tipo_material)
            context["preco_formset"] = obter_preco_fornecedor_formset(instance=obj, prefix="precos")
            if isinstance(obj, ResinaVerniz):
                context["mistura_formset"] = ComponenteMisturaFormSet(instance=obj, prefix="mistura")
        else:
            context["especificacoes"] = obter_campos_tecnicos_exibicao(obj)
            context["precos_fornecedores"] = self._carregar_precos_visualizacao(obj)
            if isinstance(obj, ResinaVerniz):
                context["componentes_mistura"] = obj.componentes_mistura.select_related("componente").all()

        return render(request, self.template_name, context)

    def post(self, request, pk):
        obj, form_cls = self._obter_material_e_form_cls(pk)
        form = form_cls(request.POST, instance=obj)
        preco_formset = obter_preco_fornecedor_formset(request.POST, instance=obj, prefix="precos")
        is_resina = isinstance(obj, ResinaVerniz)
        mistura_formset = (
            ComponenteMisturaFormSet(request.POST, instance=obj, prefix="mistura")
            if is_resina else None
        )

        form_valido = form.is_valid()
        precos_valido = preco_formset.is_valid()
        formset_valido = mistura_formset.is_valid() if mistura_formset is not None else True

        if form_valido and precos_valido and formset_valido:
            with transaction.atomic():
                obj = form.save()
                preco_formset.instance = obj
                preco_formset.save()
                if mistura_formset is not None:
                    mistura_formset.save()

            # Recarrega instância limpa para refletir cotações atualizadas
            obj, _ = self._obter_material_e_form_cls(obj.pk)
            context = {
                "material": obj,
                "modo": "visualizar",
                "tipo_label": obj.get_tipo_material_display(),
                "especificacoes": obter_campos_tecnicos_exibicao(obj),
                "precos_fornecedores": self._carregar_precos_visualizacao(obj),
                "salvo_sucesso": "Alterações salvas com sucesso.",
            }
            if is_resina:
                context["componentes_mistura"] = obj.componentes_mistura.select_related("componente").all()

            response = render(request, self.template_name, context)
            response["X-Material-Salvo"] = "1"
            return response

        return render(
            request,
            self.template_name,
            {
                "material": obj,
                "modo": "editar",
                "tipo_label": obj.get_tipo_material_display(),
                "tipo_selecionado": obj.tipo_material,
                "form": form,
                "config_mecanica_json": _montar_config_mecanica_json(obj.tipo_material),
                "preco_formset": preco_formset,
                "mistura_formset": mistura_formset,
            },
        )


@method_decorator(ensure_csrf_cookie, name="dispatch")
class MaterialNovoPainelView(View):
    """Renderiza e processa o parcial lateral para cadastro de um novo material."""

    template_name = "materiais/partials/detalhe_material.html"

    def _obter_tipo(self, request):
        tipo = (
            request.POST.get("tipo_material_escolhido")
            or request.GET.get("tipo")
            or Material.TipoMaterial.CONDUTOR
        )
        if tipo not in CONFIG_TIPOS_MATERIAL:
            tipo = Material.TipoMaterial.CONDUTOR
        return tipo

    def _tipos_disponiveis(self):
        return [
            {"codigo": k, "label": v["label"]}
            for k, v in CONFIG_TIPOS_MATERIAL.items()
        ]

    def get(self, request):
        tipo = self._obter_tipo(request)
        config = CONFIG_TIPOS_MATERIAL[tipo]
        initial = {}
        if tipo in Material.GRUPO_PADRAO_POR_TIPO:
            initial["grupo_material"] = Material.GRUPO_PADRAO_POR_TIPO[tipo]
        form_cls = config["form"]
        if "densidade_kg_m3" in form_cls.base_fields and "liga_metalica" in form_cls.base_fields:
            liga_def = form_cls._meta.model._meta.get_field("liga_metalica").default
            if liga_def:
                initial["densidade_kg_m3"] = obter_densidade_liga(str(liga_def))
        context = {
            "material": None,
            "modo": "criar",
            "tipo_selecionado": tipo,
            "tipo_label": config["label"],
            "tipos_disponiveis": self._tipos_disponiveis(),
            "form": form_cls(initial=initial),
            "config_mecanica_json": _montar_config_mecanica_json(tipo),
            "preco_formset": obter_preco_fornecedor_formset(prefix="precos"),
        }
        if tipo == Material.TipoMaterial.RESINA_VERNIZ:
            context["mistura_formset"] = ComponenteMisturaFormSet(prefix="mistura")

        return render(request, self.template_name, context)

    def post(self, request):
        tipo = self._obter_tipo(request)
        config = CONFIG_TIPOS_MATERIAL[tipo]
        form = config["form"](request.POST)
        preco_formset = obter_preco_fornecedor_formset(request.POST, prefix="precos")
        is_resina = tipo == Material.TipoMaterial.RESINA_VERNIZ
        mistura_formset = (
            ComponenteMisturaFormSet(request.POST, prefix="mistura")
            if is_resina else None
        )

        form_valido = form.is_valid()
        precos_valido = preco_formset.is_valid()
        formset_valido = mistura_formset.is_valid() if mistura_formset is not None else True

        if form_valido and precos_valido and formset_valido:
            with transaction.atomic():
                obj = form.save()
                preco_formset.instance = obj
                preco_formset.save()
                if mistura_formset is not None:
                    mistura_formset.instance = obj
                    mistura_formset.save()

            precos_lista = list(
                obj.precos_fornecedores.select_related("fornecedor", "unidade_preco")
                .order_by("-ativo", "-preferencial", "prioridade", "-data_cotacao", "id")
            )
            context = {
                "material": obj,
                "modo": "visualizar",
                "tipo_label": obj.get_tipo_material_display(),
                "especificacoes": obter_campos_tecnicos_exibicao(obj),
                "precos_fornecedores": precos_lista,
                "salvo_sucesso": f"Material '{obj.nome}' cadastrado com sucesso.",
            }
            if is_resina:
                context["componentes_mistura"] = obj.componentes_mistura.select_related("componente").all()

            response = render(request, self.template_name, context)
            response["X-Material-Salvo"] = "1"
            return response

        return render(
            request,
            self.template_name,
            {
                "material": None,
                "modo": "criar",
                "tipo_selecionado": tipo,
                "tipo_label": config["label"],
                "tipos_disponiveis": self._tipos_disponiveis(),
                "form": form,
                "config_mecanica_json": _montar_config_mecanica_json(tipo),
                "preco_formset": preco_formset,
                "mistura_formset": mistura_formset,
            },
        )
