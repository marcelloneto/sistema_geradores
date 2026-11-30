import json
from decimal import Decimal
from django.contrib import messages
from django.db import transaction
from django.db.models import Count, ProtectedError, Q
from django.http import HttpResponseRedirect, JsonResponse
from django.middleware.csrf import get_token
from django.shortcuts import get_object_or_404, render
from django.urls import reverse, reverse_lazy
from django.views import View
from django.views.generic import CreateView, DeleteView, ListView, UpdateView
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import ensure_csrf_cookie

from cadastros.models import Fornecedor
from .forms import CONFIG_TIPOS_MATERIAL, ComponenteMisturaFormSet
from .models import (
    Calco,
    Condutor,
    CordaoPavio,
    Cunha,
    Fita,
    Isolacao,
    Material,
    MaterialAuxiliar,
    MaterialSolda,
    ResinaVerniz,
    SensorTemperatura,
    Termorretratil,
)

CAMPOS_BASE_IGNORAR = {
    "id",
    "material_ptr",
    "codigo_material",
    "ncm",
    "grupo_sankhya",
    "codigo_fornecedor",
    "nome",
    "tipo_material",
    "descricao",
    "fornecedor",
    "prioridade",
    "preco",
    "unidade_preco",
    "data_atualizacao_preco",
    "ativo",
    "data_registro",
    "data_atualizacao",
    "requer_mistura",
}


def _fmt_num(valor):
    if valor is None:
        return None
    return f"{valor:f}".rstrip("0").rstrip(".").replace(".", ",")


def gerar_resumo_tecnico(material_base):
    obj = material_base.instancia_especifica

    if isinstance(obj, Condutor):
        partes = [obj.get_material_condutor_display()]
        if obj.forma == Condutor.Forma.REDONDO and obj.diametro_mm:
            partes.append(f"Ø {_fmt_num(obj.diametro_mm)} mm")
        elif obj.forma == Condutor.Forma.QUADRADO and obj.lado_mm:
            partes.append(f"Lado {_fmt_num(obj.lado_mm)} mm")
        elif obj.largura_mm and obj.altura_mm:
            partes.append(f"{_fmt_num(obj.largura_mm)} × {_fmt_num(obj.altura_mm)} mm")
        if obj.tipo_isolacao:
            partes.append(obj.tipo_isolacao)
        if obj.classe_termica:
            partes.append(f"Classe {obj.classe_termica}")
        return " • ".join(partes) or obj.get_forma_display()

    if isinstance(obj, Isolacao):
        partes = [obj.get_categoria_display()]
        if obj.finalidades_texto:
            partes.append(obj.finalidades_texto)
        elif obj.aplicacao:
            partes.append(obj.get_aplicacao_display())
        if obj.substrato:
            partes.append(obj.get_substrato_display())
        if obj.adesivado:
            partes.append(f"Adesivado ({obj.get_tipo_adesivo_display()})")
        if obj.espessura_mm and obj.largura_mm:
            partes.append(f"{_fmt_num(obj.espessura_mm)} × {_fmt_num(obj.largura_mm)} mm")
        elif obj.espessura_mm:
            partes.append(f"Esp. {_fmt_num(obj.espessura_mm)} mm")
        if obj.comprimento_rolo_m:
            partes.append(f"Rolo {_fmt_num(obj.comprimento_rolo_m)} m")
        return " • ".join(partes)
    
    if isinstance(obj, Fita):
        partes = [obj.get_categoria_display()]
        if obj.finalidades_texto:
            partes.append(obj.finalidades_texto)
        if obj.substrato:
            partes.append(obj.get_substrato_display())
        if obj.adesivada:
            partes.append("Adesivada")
        if obj.espessura_mm and obj.largura_mm:
            partes.append(f"{_fmt_num(obj.espessura_mm)} × {_fmt_num(obj.largura_mm)} mm")
        elif obj.largura_mm:
            partes.append(f"Larg. {_fmt_num(obj.largura_mm)} mm")
        if obj.comprimento_rolo_m:
            partes.append(f"Rolo {_fmt_num(obj.comprimento_rolo_m)} m")
        return " • ".join(partes)

    if isinstance(obj, Termorretratil):
        partes = [
            obj.get_propriedade_eletrica_display(),
            obj.get_material_polimero_display(),
            obj.razao_contracao,
        ]
        if obj.diametro_fornecido_mm:
            diam = f"Ø {_fmt_num(obj.diametro_fornecido_mm)}"
            if obj.diametro_contraido_mm:
                diam += f" → {_fmt_num(obj.diametro_contraido_mm)}"
            partes.append(f"{diam} mm")
        if obj.cor:
            partes.append(obj.cor)
        return " • ".join(partes)

    if isinstance(obj, ResinaVerniz):
        finalidades_str = obj.finalidades_texto
        cabecalho = (
            f"{obj.get_categoria_quimica_display()} ({finalidades_str})"
            if finalidades_str
            else obj.get_categoria_quimica_display()
        )
        partes = [
            cabecalho,
            obj.get_sistema_componentes_display(),
        ]
        if obj.cor:
            partes.append(obj.cor)
        if obj.quantidade_embalagem:
            partes.append(f"Emb. {_fmt_num(obj.quantidade_embalagem)} kg/L")
        return " • ".join(partes)

    if isinstance(obj, MaterialSolda):
        partes = [obj.get_familia_liga_display()]
        if obj.norma_aws:
            partes.append(obj.norma_aws)
        if obj.teor_prata_pct:
            partes.append(f"{_fmt_num(obj.teor_prata_pct)}% Ag")
        if obj.espessura_mm and obj.largura_mm:
            partes.append(f"{_fmt_num(obj.espessura_mm)} × {_fmt_num(obj.largura_mm)} mm")
        elif obj.espessura_mm:
            partes.append(f"Ø {_fmt_num(obj.espessura_mm)} mm")
        return " • ".join(partes)

    if isinstance(obj, CordaoPavio):
        partes = [obj.get_tipo_display(), obj.get_propriedade_eletrica_display()]
        if obj.diametro_mm:
            partes.append(f"Ø {_fmt_num(obj.diametro_mm)} mm")
        return " • ".join(partes)

    if isinstance(obj, (Calco, Cunha)):
        partes = [obj.material_base] if obj.material_base else []
        dims = [_fmt_num(d) for d in (obj.espessura_mm, obj.largura_mm, obj.comprimento_mm) if d]
        if dims:
            partes.append(" × ".join(dims) + " mm")
        return " • ".join(partes) or "-"

    if isinstance(obj, SensorTemperatura):
        return f"{obj.get_tipo_sensor_display()} ({obj.get_configuracao_display()}) • {obj.numero_fios} fios"

    if isinstance(obj, MaterialAuxiliar):
        return obj.especificacao_dimensional or obj.get_subtipo_display()

    return "-"


def obter_campos_tecnicos_exibicao(material_obj):
    """Extrai todos os campos específicos da subclasse com rótulo e valor formatado."""
    obj = material_obj.instancia_especifica
    itens = []

    campos_ocultar = set()
    if isinstance(obj, Condutor):
        if obj.forma == Condutor.Forma.REDONDO:
            campos_ocultar = {
                "largura_mm", "altura_mm", "largura_isolacao_mm", "altura_isolacao_mm",
                "lado_mm", "lado_isolacao_mm",
            }
        elif obj.forma == Condutor.Forma.QUADRADO:
            campos_ocultar = {
                "largura_mm", "altura_mm", "largura_isolacao_mm", "altura_isolacao_mm",
                "diametro_mm", "diametro_isolacao_mm",
            }
        else:
            campos_ocultar = {
                "diametro_mm", "diametro_isolacao_mm",
                "lado_mm", "lado_isolacao_mm",
            }

    for field in obj._meta.fields:
        if field.name in CAMPOS_BASE_IGNORAR or field.name in campos_ocultar:
            continue

        if field.choices:
            valor = getattr(obj, f"get_{field.name}_display")()
        else:
            valor = getattr(obj, field.name)

        if field.name in ("finalidade", "aplicacao"):
            continue

        if field.name == "finalidades" and hasattr(obj, "finalidades_display"):
            itens.append({
                "label": str(field.verbose_name),
                "tipo": "badges",
                "valores": obj.finalidades_display,
                "valor": obj.finalidades_texto or "—",
            })
            continue

        if isinstance(valor, bool):
            valor_fmt = "Sim" if valor else "Não"
        elif isinstance(valor, Decimal):
            valor_fmt = _fmt_num(valor)
        elif isinstance(valor, list):
            valor_fmt = ", ".join(str(v) for v in valor) if valor else "—"
        elif valor is None or str(valor).strip() == "":
            valor_fmt = "—"
        else:
            valor_fmt = str(valor)

        itens.append({
            "label": str(field.verbose_name),
            "tipo": "texto",
            "valor": valor_fmt,
        })

    return itens

def _serializar_materiais_queryset():
    queryset = (
        Material.objects.select_related(
            "fornecedor",
            "unidade_preco",
            "condutor",
            "isolacao",
            "fita",
            "termorretratil",
            "resinaverniz",
            "materialsolda",
            "cordaopavio",
            "calco",
            "cunha",
            "sensortemperatura",
            "materialauxiliar",
        )
        .all()
        .order_by("-ativo", "tipo_material", "prioridade", "nome")
    )

    lista = []
    for m in queryset:
        lista.append(
            {
                "id": m.id,
                "codigo_material": m.codigo_material or "",
                "ncm": m.ncm or "",
                "grupo_sankhya": m.grupo_sankhya or "",
                "grupo_sankhya_display": m.get_grupo_sankhya_display() if m.grupo_sankhya else "",
                "codigo_fornecedor": m.codigo_fornecedor or "",
                "nome": m.nome,
                "descricao": m.descricao or "",
                "tipo_material": m.tipo_material,
                "tipo_display": m.get_tipo_material_display(),
                "resumo_tecnico": gerar_resumo_tecnico(m),
                "fornecedor_id": m.fornecedor_id,
                "fornecedor_nome": m.fornecedor.nome if m.fornecedor else "",
                "preco": float(m.preco) if m.preco is not None else None,
                "unidade_preco": m.unidade_preco.simbolo if m.unidade_preco else "",
                "prioridade": m.prioridade,
                "ativo": m.ativo,
                "painel_url": reverse("materiais:material_painel", args=[m.id]),
                "editar_painel_url": f"{reverse('materiais:material_painel', args=[m.id])}?modo=editar",
                "remover_url": reverse("materiais:material_remover", args=[m.id]),
            }
        )
    return lista


@method_decorator(ensure_csrf_cookie, name="dispatch")
class MaterialListView(View):
    def get(self, request):
        materiais_data = _serializar_materiais_queryset()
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
            "grupos_sankhya": [
                {"codigo": codigo, "label": label}
                for codigo, label in Material.GrupoSankhya.choices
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
            },
            "mensagens": mensagens_flash,
            "csrf_token": get_token(request),
        }

        return render(request, "materiais/lista.html", {"initial_data": initial_data})


class MaterialApiListView(View):
    def get(self, request):
        return JsonResponse({"materiais": _serializar_materiais_queryset()})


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

        qs = Material.objects.filter(id__in=ids)

        if acao == "inativar":
            atualizados = qs.update(ativo=False)
            return JsonResponse(
                {
                    "materiais": _serializar_materiais_queryset(),
                    "mensagem": f"{atualizados} material(is) marcado(s) como inativo(s).",
                    "tipo": "success",
                }
            )

        excluidos = 0
        bloqueados = 0
        for mat in qs:
            try:
                mat.delete()
                excluidos += 1
            except ProtectedError:
                bloqueados += 1

        partes = []
        if excluidos:
            partes.append(f"{excluidos} material(is) excluído(s).")
        if bloqueados:
            partes.append(
                f"{bloqueados} não puderam ser excluídos por vínculo com máquinas ou orçamentos (use 'Inativar')."
            )

        return JsonResponse(
            {
                "materiais": _serializar_materiais_queryset(),
                "mensagem": " ".join(partes) or "Nenhuma alteração realizada.",
                "tipo": "warning" if bloqueados else "success",
            }
        )

@method_decorator(ensure_csrf_cookie, name="dispatch")
class MaterialPainelView(View):
    """Renderiza e processa o parcial lateral para visualização e edição de um material."""

    template_name = "materiais/partials/detalhe_material.html"

    def _obter_material_e_form_cls(self, pk):
        base_obj = get_object_or_404(
            Material.objects.select_related("fornecedor", "unidade_preco"),
            pk=pk,
        )
        obj = base_obj.instancia_especifica
        config = CONFIG_TIPOS_MATERIAL.get(
            obj.tipo_material,
            CONFIG_TIPOS_MATERIAL[Material.TipoMaterial.AUXILIAR],
        )
        return obj, config["form"]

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
            if isinstance(obj, ResinaVerniz):
                context["mistura_formset"] = ComponenteMisturaFormSet(instance=obj, prefix="mistura")
        else:
            context["especificacoes"] = obter_campos_tecnicos_exibicao(obj)
            if isinstance(obj, ResinaVerniz):
                context["componentes_mistura"] = obj.componentes_mistura.select_related("componente").all()

        return render(request, self.template_name, context)

    def post(self, request, pk):
        obj, form_cls = self._obter_material_e_form_cls(pk)
        form = form_cls(request.POST, instance=obj)
        is_resina = isinstance(obj, ResinaVerniz)
        mistura_formset = (
            ComponenteMisturaFormSet(request.POST, instance=obj, prefix="mistura")
            if is_resina else None
        )

        form_valido = form.is_valid()
        formset_valido = mistura_formset.is_valid() if mistura_formset is not None else True

        if form_valido and formset_valido:
            with transaction.atomic():
                obj = form.save()
                if mistura_formset is not None:
                    mistura_formset.save()

            context = {
                "material": obj,
                "modo": "visualizar",
                "tipo_label": obj.get_tipo_material_display(),
                "especificacoes": obter_campos_tecnicos_exibicao(obj),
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
        context = {
            "material": None,
            "modo": "criar",
            "tipo_selecionado": tipo,
            "tipo_label": config["label"],
            "tipos_disponiveis": self._tipos_disponiveis(),
            "form": config["form"](),
        }
        if tipo == Material.TipoMaterial.RESINA_VERNIZ:
            context["mistura_formset"] = ComponenteMisturaFormSet(prefix="mistura")

        return render(request, self.template_name, context)

    def post(self, request):
        tipo = self._obter_tipo(request)
        config = CONFIG_TIPOS_MATERIAL[tipo]
        form = config["form"](request.POST)
        is_resina = tipo == Material.TipoMaterial.RESINA_VERNIZ
        mistura_formset = (
            ComponenteMisturaFormSet(request.POST, prefix="mistura")
            if is_resina else None
        )

        form_valido = form.is_valid()
        formset_valido = mistura_formset.is_valid() if mistura_formset is not None else True

        if form_valido and formset_valido:
            with transaction.atomic():
                obj = form.save()
                if mistura_formset is not None:
                    mistura_formset.instance = obj
                    mistura_formset.save()

            context = {
                "material": obj,
                "modo": "visualizar",
                "tipo_label": obj.get_tipo_material_display(),
                "especificacoes": obter_campos_tecnicos_exibicao(obj),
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
                "mistura_formset": mistura_formset,
            },
        )


class MaterialCreateView(CreateView):
    template_name = "materiais/material_form.html"

    def _obter_tipo_selecionado(self):
        tipo = (
            self.request.POST.get("tipo_material_escolhido")
            or self.request.GET.get("tipo")
            or Material.TipoMaterial.CONDUTOR
        )
        if tipo not in CONFIG_TIPOS_MATERIAL:
            tipo = Material.TipoMaterial.CONDUTOR
        return tipo

    def get_form_class(self):
        tipo = self._obter_tipo_selecionado()
        return CONFIG_TIPOS_MATERIAL[tipo]["form"]

    def get_queryset(self):
        tipo = self._obter_tipo_selecionado()
        return CONFIG_TIPOS_MATERIAL[tipo]["model"].objects.all()

    def get_success_url(self):
        return reverse("materiais:lista_materiais")

    def form_valid(self, form):
        response = super().form_valid(form)
        messages.success(self.request, f"Material '{self.object.nome}' cadastrado com sucesso.")
        return response

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        tipo_atual = self._obter_tipo_selecionado()
        context["tipo_selecionado"] = tipo_atual
        context["tipo_label"] = CONFIG_TIPOS_MATERIAL[tipo_atual]["label"]
        context["tipos_disponiveis"] = [
            {"codigo": k, "label": v["label"]}
            for k, v in CONFIG_TIPOS_MATERIAL.items()
        ]
        return context


class MaterialUpdateView(UpdateView):
    template_name = "materiais/material_form.html"

    def get_object(self, queryset=None):
        base_obj = get_object_or_404(Material, pk=self.kwargs["pk"])
        return base_obj.instancia_especifica

    def get_form_class(self):
        tipo = self.object.tipo_material
        config = CONFIG_TIPOS_MATERIAL.get(tipo)
        return config["form"] if config else CONFIG_TIPOS_MATERIAL[Material.TipoMaterial.AUXILIAR]["form"]

    def get_success_url(self):
        return reverse("materiais:material_editar", kwargs={"pk": self.object.pk})

    def form_valid(self, form):
        response = super().form_valid(form)
        messages.success(self.request, "Alterações salvas com sucesso.")
        return response

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["tipo_selecionado"] = self.object.tipo_material
        context["tipo_label"] = self.object.get_tipo_material_display()
        context["tipos_disponiveis"] = []
        return context


class MaterialDeleteView(DeleteView):
    model = Material
    template_name = "materiais/material_confirm_delete.html"
    success_url = reverse_lazy("materiais:lista_materiais")

    def post(self, request, *args, **kwargs):
        self.object = self.get_object()
        nome = self.object.nome
        try:
            self.object.delete()
            messages.success(request, f"Material '{nome}' removido com sucesso.")
            return HttpResponseRedirect(self.success_url)
        except ProtectedError:
            messages.error(
                request,
                f"Não é possível excluir '{nome}' porque ele está vinculado a uma máquina ou orçamento. "
                "Edite o material e desmarque a opção 'Ativo' para inativá-lo.",
            )
            return HttpResponseRedirect(reverse("materiais:lista_materiais"))


class MaterialBulkDeleteView(View):
    def post(self, request, *args, **kwargs):
        ids_selecionados = request.POST.getlist("material_ids")
        acao = request.POST.get("acao", "excluir")

        if not ids_selecionados:
            return HttpResponseRedirect(reverse("materiais:lista_materiais"))

        qs = Material.objects.filter(id__in=ids_selecionados)

        if acao == "inativar":
            atualizados = qs.update(ativo=False)
            messages.success(request, f"{atualizados} material(is) marcado(s) como inativo(s).")
            return HttpResponseRedirect(reverse("materiais:lista_materiais"))

        excluidos = 0
        bloqueados = 0
        for mat in qs:
            try:
                mat.delete()
                excluidos += 1
            except ProtectedError:
                bloqueados += 1

        if excluidos:
            messages.success(request, f"{excluidos} material(is) excluído(s) com sucesso.")
        if bloqueados:
            messages.warning(
                request,
                f"{bloqueados} material(is) não puderam ser excluídos por possuírem vínculo com máquinas ou orçamentos. "
                "Use a opção 'Inativar Selecionados'.",
            )

        return HttpResponseRedirect(reverse("materiais:lista_materiais"))