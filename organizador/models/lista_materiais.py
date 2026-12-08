"""Modelo de Lista de Materiais (BOM) extraída e vinculada a um DocumentoItem."""

from __future__ import annotations

import re
from decimal import Decimal, InvalidOperation

from django.contrib.auth.models import User
from django.db import models

from .documentos import DocumentoItem


class ItemListaMaterialDocumento(models.Model):
    class TipoDesenho(models.TextChoices):
        PECA = "peca", "Peça"
        MONTAGEM = "montagem", "Montagem"

    class CategoriaItem(models.TextChoices):
        SUBMONTAGEM = "submontagem", "Submontagem"
        PECA = "peca", "Peça (Desenho)"
        FIXADOR = "fixador", "Fixador"
        ESTRUTURAL = "estrutural", "Estrutural (Chapa / Barra / Perfil)"
        TRANSMISSAO = "transmissao", "Transmissão e Movimentação"
        MATERIA_PRIMA = "materia_prima", "Matérias-primas"

    documento = models.ForeignKey(
        DocumentoItem,
        on_delete=models.CASCADE,
        related_name="itens_lista_material",
        verbose_name="Documento",
    )
    formato_folha = models.CharField("Formato da Folha", max_length=10, blank=True)
    tipo_desenho = models.CharField(
        "Tipo de Desenho",
        max_length=20,
        choices=TipoDesenho.choices,
        default=TipoDesenho.PECA,
    )
    categoria_item = models.CharField(
        "Categoria do Item",
        max_length=20,
        choices=CategoriaItem.choices,
        default=CategoriaItem.ESTRUTURAL,
        db_index=True,
    )
    ordem = models.PositiveIntegerField("Ordem", default=0)
    pos = models.CharField("POS.", max_length=20, blank=True)
    qtd = models.CharField("QTD.", max_length=30, blank=True)
    descricao = models.CharField("Descrição", max_length=255, blank=True)
    numero_peca = models.CharField("Nº da Peça", max_length=120, blank=True)
    material = models.CharField("Material", max_length=150, blank=True)
    peso_kg = models.CharField("Peso (Kg)", max_length=40, blank=True)

    documento_referencia = models.ForeignKey(
        DocumentoItem,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="referenciado_em_lms",
        verbose_name="Desenho / Documento Referenciado",
    )
    material_catalogo = models.ForeignKey(
        "materiais.Material",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="itens_lm_documentos",
        verbose_name="Material do Catálogo",
    )
    codigo_interno = models.CharField("Código Interno", max_length=150, blank=True)
    tipo_item_mecanico = models.CharField("Tipo Mecânico", max_length=30, blank=True)
    bitola_identificada = models.CharField("Bitola Identificada", max_length=100, blank=True)
    dimensoes_mm = models.CharField("Dimensões (mm)", max_length=100, blank=True)
    area_unitaria_m2 = models.DecimalField(
        "Área Unitária (m²)", max_digits=12, decimal_places=4, null=True, blank=True
    )
    comprimento_unitario_m = models.DecimalField(
        "Comprimento Unitário (m)", max_digits=10, decimal_places=3, null=True, blank=True
    )

    criado_por = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        verbose_name="Verificado por",
    )
    atualizado_em = models.DateTimeField("Atualizado em", auto_now=True)

    class Meta:
        ordering = ["ordem", "id"]
        verbose_name = "Item de Lista de Material Extraída"
        verbose_name_plural = "Itens de Lista de Material Extraída"

    def __str__(self):
        return f"{self.documento.codigo_completo} | POS {self.pos or '-'} — {self.descricao}"

    @property
    def codigo_interno_efetivo(self) -> str:
        if self.material_catalogo and self.material_catalogo.codigo_material:
            return self.material_catalogo.codigo_material
        return self.codigo_interno

    @property
    def _qtd_numerica(self):
        m = re.search(r"(\d+(?:[\.,]\d+)?)", (self.qtd or "").strip())
        if not m:
            return None
        try:
            return Decimal(m.group(1).replace(",", "."))
        except InvalidOperation:
            return None

    @property
    def area_unitaria_br(self) -> str:
        if self.area_unitaria_m2 is None:
            return ""
        return f"{self.area_unitaria_m2:.4f}".replace(".", ",")

    @property
    def area_total_br(self) -> str:
        if self.area_unitaria_m2 is None:
            return ""
        q = self._qtd_numerica
        if not q or q <= 1:
            return ""
        return f"{(self.area_unitaria_m2 * q):.4f}".replace(".", ",")

    @property
    def comprimento_unitario_br(self) -> str:
        if self.comprimento_unitario_m is None:
            return ""
        return f"{self.comprimento_unitario_m:.3f}".rstrip("0").rstrip(".").replace(".", ",")

    @property
    def resumo_identificado(self) -> str:
        if not (self.codigo_interno_efetivo or self.bitola_identificada or self.dimensoes_mm or self.area_unitaria_m2):
            return ""
        partes = []
        if self.codigo_interno_efetivo:
            partes.append(self.codigo_interno_efetivo)
        if self.bitola_identificada:
            partes.append(self.bitola_identificada)
        if self.dimensoes_mm:
            partes.append(f"Dimensão(mm) {self.dimensoes_mm}")
        if self.area_unitaria_m2 is not None:
            if self.area_total_br:
                partes.append(f"Área {self.area_unitaria_br} m² (total {self.area_total_br} m²)")
            else:
                partes.append(f"Área {self.area_unitaria_br} m²")
        elif self.comprimento_unitario_m is not None:
            partes.append(f"Comp. {self.comprimento_unitario_br} m")
        if self.peso_kg:
            partes.append(f"Peso {self.peso_kg} kg")
        if self.material:
            partes.append(f"Material {self.material}")
        if self.qtd:
            q = self._qtd_numerica
            suf = "peça" if q == 1 else "peças"
            partes.append(f"Quantidade {self.qtd} {suf}")
        return " — ".join(partes)

    @property
    def sugestao_cadastro_catalogo(self) -> dict:
        from ..identificador_mecanico import sugerir_cadastro_catalogo

        return sugerir_cadastro_catalogo(
            descricao=self.descricao,
            material=self.material,
            numero_peca=self.numero_peca,
            tipo_item_mecanico=self.tipo_item_mecanico,
            bitola_identificada=self.bitola_identificada,
            tem_catalogo=bool(self.material_catalogo_id or self.codigo_interno),
            tem_doc_referencia=bool(self.documento_referencia_id),
        )
