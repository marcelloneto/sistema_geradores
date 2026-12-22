"""Modelos da estrutura hierárquica do projeto: OrdemServico, Conjunto, Subconjunto e Item."""

from __future__ import annotations

import os
import re

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models

from cadastros.models import OrdemServico as OrdemServicoCadastros, Usinas

from ..sync_fs import (
    backup_e_excluir_arquivos_documentos,
    backup_e_excluir_pasta_os,
    mover_pasta_os,
    realocar_documentos_queryset,
)
from .base import (
    DISCIPLINA_CHOICES,
    MODELO_CODIGO_CHOICES,
    _proximo_codigo_sequencial,
    garantir_pasta,
    sanitizar_segmento_pasta,
)


class OrdemServico(models.Model):
    MODELO_1 = 'modelo_1'
    MODELO_2 = 'modelo_2'

    ordem_cadastros = models.ForeignKey(
        OrdemServicoCadastros,
        on_delete=models.PROTECT,
        related_name="documentos_organizador",
        verbose_name="Ordem de Serviço Oficial",
        blank=True,
        null=True,
    )
    usina = models.ForeignKey(
        Usinas,
        on_delete=models.PROTECT,
        related_name="organizacoes_os",
        verbose_name="Usina da Pasta",
        blank=True,
        null=True,
    )
    modelo_codigo = models.CharField(
        max_length=20,
        choices=MODELO_CODIGO_CHOICES,
        default=MODELO_1,
        verbose_name="Modelo de Estruturação / Código",
    )
    descricao = models.CharField(max_length=200, verbose_name="Complemento / Descrição (opcional)", blank=True)
    criado_por = models.CharField(max_length=100, verbose_name="Criado por", blank=True)
    criado_em = models.DateTimeField(auto_now_add=True)

    @property
    def eh_modelo_2(self) -> bool:
        return self.modelo_codigo == self.MODELO_2

    @property
    def possui_itens(self) -> bool:
        if not self.pk:
            return False
        return Item.objects.filter(subconjunto__conjunto__os=self).exists()

    def proximo_codigo_conjunto(self) -> str:
        digitos = 3 if self.eh_modelo_2 else 2
        codigos = self.conjuntos.values_list("acronimo_vv", flat=True)
        return _proximo_codigo_sequencial(codigos, digitos)

    @property
    def numero_os(self):
        return self.ordem_cadastros.numero if self.ordem_cadastros else ""

    @property
    def nome_os(self):
        if self.ordem_cadastros and self.ordem_cadastros.nome:
            return self.ordem_cadastros.nome
        return self.descricao or "Projeto"

    @property
    def titulo_documentos(self) -> str:
        desc = (self.descricao or "").strip()
        if desc:
            return desc
        return self.nome_os

    @property
    def numero_doc(self):
        digitos = re.sub(r'\D', '', str(self.numero_os or ''))
        if len(digitos) >= 4:
            return digitos[:4]
        return str(self.numero_os).split('.')[0][:4]

    @property
    def nome_cliente_pasta(self) -> str:
        if self.ordem_cadastros and self.ordem_cadastros.cliente:
            return sanitizar_segmento_pasta(self.ordem_cadastros.cliente.nome, "SEM CLIENTE").upper()
        return "SEM CLIENTE"

    @property
    def caminho_cliente_pasta(self) -> str:
        return os.path.join(settings.CAMINHO_BASE_PROJETOS, self.nome_cliente_pasta)

    @property
    def caminho_backups(self) -> str:
        return os.path.join(self.caminho_cliente_pasta, "backups")

    @property
    def usina_efetiva(self):
        if self.ordem_cadastros and self.ordem_cadastros.tipo_planta != "usina":
            return None
        if self.usina_id:
            return self.usina
        if self.ordem_cadastros:
            usinas = self.ordem_cadastros.usinas_escopo
            if usinas:
                return usinas[0]
        return None

    @property
    def nome_usina_pasta(self) -> str:
        if self.ordem_cadastros and self.ordem_cadastros.tipo_planta != "usina":
            uf = (self.ordem_cadastros.unidade_fabril or "").strip()
            if uf:
                return sanitizar_segmento_pasta(uf, "").upper()
            return ""
        u = self.usina_efetiva
        if u and u.nome:
            return sanitizar_segmento_pasta(u.nome, "").upper()
        return ""

    @property
    def nome_pasta_os(self) -> str:
        num = sanitizar_segmento_pasta(self.numero_os, "OS")
        nome = sanitizar_segmento_pasta(self.nome_os, "Projeto")
        if nome.lower() in num.lower():
            return num
        return f"{num} - {nome}"

    @property
    def caminho_pasta(self) -> str:
        partes = [settings.CAMINHO_BASE_PROJETOS, self.nome_cliente_pasta]
        if self.nome_usina_pasta:
            partes.append(self.nome_usina_pasta)
        partes.append(self.nome_pasta_os)
        return os.path.join(*partes)

    @property
    def caminho_projetos(self) -> str:
        return os.path.join(self.caminho_pasta, "Projetos")

    def clean(self):
        super().clean()
        if self.pk:
            modelo_antigo = (
                OrdemServico.objects.filter(pk=self.pk)
                .values_list("modelo_codigo", flat=True)
                .first()
            )
            if modelo_antigo and modelo_antigo != self.modelo_codigo and self.possui_itens:
                raise ValidationError({
                    "modelo_codigo": (
                        "Não é possível alterar o modelo de estruturação porque esta OS já possui itens cadastrados."
                    )
                })

        if self.ordem_cadastros:
            if self.ordem_cadastros.tipo_planta != "usina":
                self.usina = None
            escopo = self.ordem_cadastros.usinas_escopo
            escopo_ids = {u.id for u in escopo}

            if self.usina_id and self.usina_id not in escopo_ids:
                raise ValidationError({
                    "usina": "A usina selecionada não pertence ao escopo desta Ordem de Serviço."
                })

            usina_alvo = self.usina
            if not usina_alvo:
                if len(escopo) == 1:
                    usina_alvo = escopo[0]
                    self.usina = usina_alvo
                else:
                    usina_alvo = None

            duplicada = OrdemServico.objects.filter(ordem_cadastros=self.ordem_cadastros)
            if self.pk:
                duplicada = duplicada.exclude(pk=self.pk)
            if duplicada.exists():
                raise ValidationError({
                    "ordem_cadastros": "Já existe uma organização cadastrada no Organizador para esta Ordem de Serviço oficial."
                })

    def save(self, *args, **kwargs):
        from .documentos import DocumentoItem

        pasta_antiga = None
        numero_doc_antigo = None
        modelo_antigo = None
        if self.pk:
            antigo = (
                OrdemServico.objects.select_related("ordem_cadastros__cliente", "usina")
                .filter(pk=self.pk)
                .first()
            )
            if antigo:
                pasta_antiga = antigo.caminho_pasta
                numero_doc_antigo = antigo.numero_doc
                modelo_antigo = antigo.modelo_codigo

        self.descricao = (self.descricao or "").strip()
        self.full_clean()
        super().save(*args, **kwargs)

        if modelo_antigo and modelo_antigo != self.modelo_codigo:
            for conj in self.conjuntos.all():
                conj.modelo_codigo = self.modelo_codigo
                conj.save()

        if not getattr(self, "_skip_fs_sync", False):
            from ..sync_fs import norm_caminho

            if pasta_antiga and norm_caminho(pasta_antiga) != norm_caminho(self.caminho_pasta):
                mover_pasta_os(self, pasta_antiga)
            else:
                garantir_pasta(self.caminho_projetos)
            garantir_pasta(self.caminho_backups)

            if numero_doc_antigo is not None and numero_doc_antigo != self.numero_doc:
                realocar_documentos_queryset(
                    DocumentoItem.objects.filter(item__subconjunto__conjunto__os=self)
                )

    def delete(self, *args, **kwargs):
        backup_e_excluir_pasta_os(self)
        super().delete(*args, **kwargs)

    def __str__(self):
        return f"{self.numero_os} - {self.nome_os}"

    class Meta:
        verbose_name = "Organização de OS"
        verbose_name_plural = "Organizações de OS"


class Conjunto(models.Model):
    MODELO_1 = 'modelo_1'
    MODELO_2 = 'modelo_2'

    os = models.ForeignKey(OrdemServico, on_delete=models.CASCADE, related_name='conjuntos', verbose_name="Ordem de Serviço")
    modelo_codigo = models.CharField(
        max_length=20,
        choices=MODELO_CODIGO_CHOICES,
        default=MODELO_1,
        verbose_name="Modelo de Estruturação / Código",
    )
    acronimo_vv = models.CharField(max_length=10, verbose_name="Nº do Conjunto (VV) / Componente (VVV)")
    titulo_1 = models.CharField(max_length=150, verbose_name="Título (Conjunto ou Componente)", blank=True, null=True)
    disciplina = models.CharField(max_length=10, choices=DISCIPLINA_CHOICES, default='MEC', verbose_name="Disciplina")
    criado_por = models.CharField(max_length=100, verbose_name="Criado por")

    class Meta:
        unique_together = ('os', 'acronimo_vv')

    @property
    def eh_modelo_2(self) -> bool:
        if self.os_id:
            return self.os.modelo_codigo == self.MODELO_2
        return self.modelo_codigo == self.MODELO_2

    def proximo_codigo_subconjunto(self) -> str:
        codigos = self.subconjuntos.exclude(acronimo_uu="000").values_list("acronimo_uu", flat=True)
        return _proximo_codigo_sequencial(codigos, 2)

    @property
    def caminho_pasta(self):
        return self.os.caminho_projetos

    def clean(self):
        super().clean()
        if self.os_id:
            self.modelo_codigo = self.os.modelo_codigo
        if self.acronimo_vv:
            self.acronimo_vv = self.acronimo_vv.strip()
        if self.os_id:
            qs = Conjunto.objects.filter(os=self.os)
            if self.pk:
                qs = qs.exclude(pk=self.pk)

            rotulo = "Componente" if self.eh_modelo_2 else "Conjunto"
            if qs.filter(acronimo_vv__iexact=self.acronimo_vv).exists():
                raise ValidationError({"acronimo_vv": f"Já existe um {rotulo} com o código '{self.acronimo_vv}' nesta OS."})

            if self.titulo_1 and qs.filter(titulo_1__iexact=self.titulo_1.strip()).exists():
                raise ValidationError({"titulo_1": f"Já existe um {rotulo} com o título '{self.titulo_1}' nesta OS."})

    def save(self, *args, **kwargs):
        from .documentos import DocumentoItem

        if self.os_id:
            self.modelo_codigo = self.os.modelo_codigo
        reorganizar = False
        if self.pk:
            antigo = Conjunto.objects.filter(pk=self.pk).values("acronimo_vv", "modelo_codigo", "os_id").first()
            if antigo and (
                antigo["acronimo_vv"] != (self.acronimo_vv or "").strip()
                or antigo["modelo_codigo"] != self.modelo_codigo
                or antigo["os_id"] != self.os_id
            ):
                reorganizar = True

        self.full_clean()
        super().save(*args, **kwargs)
        if self.eh_modelo_2:
            Subconjunto.objects.get_or_create(
                conjunto=self,
                acronimo_uu='000',
                defaults={'titulo_2': '', 'criado_por': self.criado_por},
            )
        if reorganizar:
            realocar_documentos_queryset(
                DocumentoItem.objects.filter(item__subconjunto__conjunto=self)
            )

    def delete(self, *args, **kwargs):
        from .documentos import DocumentoItem

        docs = list(
            DocumentoItem.objects.filter(item__subconjunto__conjunto=self).select_related(
                "item__subconjunto__conjunto__os__ordem_cadastros__cliente",
                "item__subconjunto__conjunto__os__usina",
            )
        )
        backup_e_excluir_arquivos_documentos(self.os, docs)
        super().delete(*args, **kwargs)

    def __str__(self):
        prefixo = "Componente" if self.eh_modelo_2 else "Conjunto"
        return f"{prefixo} {self.acronimo_vv} - {self.titulo_1 or ''}".strip(" -")


class Subconjunto(models.Model):
    conjunto = models.ForeignKey(Conjunto, on_delete=models.CASCADE, related_name='subconjuntos', verbose_name="Conjunto")
    acronimo_uu = models.CharField(max_length=10, verbose_name="Nº do Subconjunto (UU)")
    titulo_2 = models.CharField(max_length=150, blank=True, null=True, verbose_name="Título 2 (Opcional)")
    criado_por = models.CharField(max_length=100, verbose_name="Criado por")

    def proximo_codigo_item(self) -> str:
        digitos = 3 if self.conjunto.eh_modelo_2 else 2
        codigos = self.itens.values_list("acronimo_tt", flat=True)
        return _proximo_codigo_sequencial(codigos, digitos)

    def clean(self):
        super().clean()
        if self.conjunto_id:
            qs = Subconjunto.objects.filter(conjunto=self.conjunto)
            if self.pk:
                qs = qs.exclude(pk=self.pk)

            if qs.filter(acronimo_uu__iexact=self.acronimo_uu.strip()).exists():
                raise ValidationError({"acronimo_uu": f"Já existe um Subconjunto com o acrônimo '{self.acronimo_uu}' neste Conjunto."})

            if self.titulo_2 and qs.filter(titulo_2__iexact=self.titulo_2.strip()).exists():
                raise ValidationError({"titulo_2": f"Já existe um Subconjunto com o título '{self.titulo_2}' neste Conjunto."})

    def save(self, *args, **kwargs):
        from .documentos import DocumentoItem

        reorganizar = False
        if self.pk:
            antigo = Subconjunto.objects.filter(pk=self.pk).values("acronimo_uu", "conjunto_id").first()
            if antigo and (
                antigo["acronimo_uu"] != (self.acronimo_uu or "").strip()
                or antigo["conjunto_id"] != self.conjunto_id
            ):
                reorganizar = True

        self.full_clean()
        super().save(*args, **kwargs)
        if reorganizar:
            realocar_documentos_queryset(
                DocumentoItem.objects.filter(item__subconjunto=self)
            )

    def delete(self, *args, **kwargs):
        from .documentos import DocumentoItem

        docs = list(
            DocumentoItem.objects.filter(item__subconjunto=self).select_related(
                "item__subconjunto__conjunto__os__ordem_cadastros__cliente",
                "item__subconjunto__conjunto__os__usina",
            )
        )
        backup_e_excluir_arquivos_documentos(self.conjunto.os, docs)
        super().delete(*args, **kwargs)

    def __str__(self):
        if self.conjunto_id and self.conjunto.eh_modelo_2:
            if self.conjunto.titulo_1:
                return f"{self.conjunto.acronimo_vv} - {self.conjunto.titulo_1}"
            return f"{self.conjunto.acronimo_vv} - Geral"
        return f"Subconjunto {self.acronimo_uu} {('- ' + self.titulo_2) if self.titulo_2 else ''}".strip()


class Item(models.Model):
    subconjunto = models.ForeignKey(Subconjunto, on_delete=models.CASCADE, related_name='itens', verbose_name="Subconjunto")
    acronimo_tt = models.CharField(max_length=10, verbose_name="Nº do Item (TT)")
    titulo_3 = models.CharField(max_length=150, blank=True, null=True, verbose_name="Título 3 (Opcional)")
    criado_por = models.CharField(max_length=100, verbose_name="Criado por")

    def clean(self):
        super().clean()
        if self.subconjunto_id:
            qs = Item.objects.filter(subconjunto=self.subconjunto)
            if self.pk:
                qs = qs.exclude(pk=self.pk)

            if qs.filter(acronimo_tt__iexact=self.acronimo_tt.strip()).exists():
                raise ValidationError({"acronimo_tt": f"Já existe um Item com o acrônimo '{self.acronimo_tt}' neste Subconjunto."})

            if self.titulo_3 and qs.filter(titulo_3__iexact=self.titulo_3.strip()).exists():
                raise ValidationError({"titulo_3": f"Já existe um Item com o título '{self.titulo_3}' neste Subconjunto."})

    def save(self, *args, **kwargs):
        from .documentos import DocumentoItem

        reorganizar = False
        if self.pk:
            antigo = Item.objects.filter(pk=self.pk).values("acronimo_tt", "subconjunto_id").first()
            if antigo and (
                antigo["acronimo_tt"] != (self.acronimo_tt or "").strip()
                or antigo["subconjunto_id"] != self.subconjunto_id
            ):
                reorganizar = True

        self.full_clean()
        super().save(*args, **kwargs)
        if reorganizar:
            realocar_documentos_queryset(
                DocumentoItem.objects.filter(item=self)
            )

    def delete(self, *args, **kwargs):
        from .documentos import DocumentoItem

        docs = list(
            DocumentoItem.objects.filter(item=self).select_related(
                "item__subconjunto__conjunto__os__ordem_cadastros__cliente",
                "item__subconjunto__conjunto__os__usina",
            )
        )
        backup_e_excluir_arquivos_documentos(self.subconjunto.conjunto.os, docs)
        super().delete(*args, **kwargs)

    def __str__(self):
        return f"Item {self.acronimo_tt} {('- ' + self.titulo_3) if self.titulo_3 else ''}"
