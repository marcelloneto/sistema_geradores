"""Views CRUD tradicionais (página inteira) de Materiais."""

from __future__ import annotations

from django.contrib import messages
from django.db import transaction
from django.db.models import ProtectedError
from django.http import HttpResponseRedirect
from django.shortcuts import get_object_or_404
from django.urls import reverse, reverse_lazy
from django.views import View
from django.views.generic import CreateView, DeleteView, UpdateView

from materiais.forms import CONFIG_TIPOS_MATERIAL, obter_preco_fornecedor_formset
from materiais.models import Material
from materiais.services.catalogo_service import (
    executar_acao_lote_materiais,
    extrair_initial_prefill,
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

    def get_initial(self):
        initial = super().get_initial()
        initial.update(extrair_initial_prefill(self.request, self.get_form_class()))
        return initial

    def get_queryset(self):
        tipo = self._obter_tipo_selecionado()
        return CONFIG_TIPOS_MATERIAL[tipo]["model"].objects.all()

    def get_success_url(self):
        return reverse("materiais:lista_materiais")

    def post(self, request, *args, **kwargs):
        self.object = None
        form = self.get_form()
        preco_formset = obter_preco_fornecedor_formset(request.POST, prefix="precos")
        if form.is_valid() and preco_formset.is_valid():
            with transaction.atomic():
                self.object = form.save()
                preco_formset.instance = self.object
                preco_formset.save()
            messages.success(self.request, f"Material '{self.object.nome}' cadastrado com sucesso.")
            return HttpResponseRedirect(self.get_success_url())
        return self.render_to_response(
            self.get_context_data(form=form, preco_formset=preco_formset)
        )

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        tipo_atual = self._obter_tipo_selecionado()
        context["tipo_selecionado"] = tipo_atual
        context["tipo_label"] = CONFIG_TIPOS_MATERIAL[tipo_atual]["label"]
        context["tipos_disponiveis"] = [
            {"codigo": k, "label": v["label"]}
            for k, v in CONFIG_TIPOS_MATERIAL.items()
        ]
        if "preco_formset" not in context:
            context["preco_formset"] = obter_preco_fornecedor_formset(prefix="precos")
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

    def post(self, request, *args, **kwargs):
        self.object = self.get_object()
        form = self.get_form()
        preco_formset = obter_preco_fornecedor_formset(
            request.POST, instance=self.object, prefix="precos"
        )
        if form.is_valid() and preco_formset.is_valid():
            with transaction.atomic():
                self.object = form.save()
                preco_formset.instance = self.object
                preco_formset.save()
            messages.success(self.request, "Alterações salvas com sucesso.")
            return HttpResponseRedirect(self.get_success_url())
        return self.render_to_response(
            self.get_context_data(form=form, preco_formset=preco_formset)
        )

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["tipo_selecionado"] = self.object.tipo_material
        context["tipo_label"] = self.object.get_tipo_material_display()
        context["tipos_disponiveis"] = []
        if "preco_formset" not in context:
            context["preco_formset"] = obter_preco_fornecedor_formset(
                instance=self.object, prefix="precos"
            )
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

        resultado = executar_acao_lote_materiais(ids=ids_selecionados, acao=acao)
        if resultado["tipo"] == "warning":
            messages.warning(request, resultado["mensagem"])
        else:
            messages.success(request, resultado["mensagem"])

        return HttpResponseRedirect(reverse("materiais:lista_materiais"))
