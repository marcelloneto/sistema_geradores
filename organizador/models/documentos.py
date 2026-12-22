"""Modelos de documentos, adendos (arquivos adicionais) e histórico do Organizador."""

from __future__ import annotations

import os
import shutil
from datetime import date, datetime

from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.db import models

from ..sync_fs import backup_e_excluir_arquivos_documentos, realocar_arquivos_documento
from .base import (
    DISCIPLINA_CHOICES,
    REVISAO_CHOICES,
    REVISOES_VALIDAS,
    STATUS_DOCUMENTO_CHOICES,
    TIPO_DOCUMENTO_CHOICES,
    TIPOS_DOCUMENTO_GERAIS,
    decompor_nome_revisao_arquivo,
    garantir_pasta,
    sanitizar_segmento_pasta,
)
from .estrutura import Item


class DocumentoItem(models.Model):
    """Documento vinculado a um Item da árvore documental."""

    item = models.ForeignKey(Item, on_delete=models.CASCADE, related_name='documentos', verbose_name="Item")
    tipo_documento = models.CharField(max_length=20, choices=TIPO_DOCUMENTO_CHOICES, verbose_name="Tipo de Documento (XXX)")
    disciplina = models.CharField(max_length=10, choices=DISCIPLINA_CHOICES, default='MEC', verbose_name="Disciplina")
    criado_por = models.CharField(max_length=100, verbose_name="Criado por")

    esconder_titulo_2 = models.BooleanField(default=False, verbose_name="Ocultar Título 2")
    esconder_titulo_3 = models.BooleanField(default=False, verbose_name="Ocultar Título 3")

    titulo_2_custom = models.CharField(max_length=150, blank=True, null=True, verbose_name="Título 2 Customizado")
    titulo_3_custom = models.CharField(max_length=150, blank=True, null=True, verbose_name="Título 3 Customizado")

    status = models.CharField(max_length=30, choices=STATUS_DOCUMENTO_CHOICES, default='Não iniciado', verbose_name="Status do Documento")
    revisao = models.CharField(max_length=5, choices=REVISAO_CHOICES, default='R00', verbose_name="Revisão Atual (XX)")

    responsavel = models.CharField(max_length=100, blank=True, null=True, verbose_name="Responsável")
    data_emissao_inicial = models.DateField(blank=True, null=True, verbose_name="Data de Emissão Inicial")
    data_emissao_final = models.DateField(blank=True, null=True, verbose_name="Data de Emissão Final")

    caminho_editavel = models.CharField(max_length=500, blank=True, null=True, verbose_name="Caminho do editável")
    caminho_modelo_3d = models.CharField(max_length=500, blank=True, null=True, verbose_name="Caminho do Modelo 3D (SolidWorks)")
    caminho_detalhamento_2d = models.CharField(max_length=500, blank=True, null=True, verbose_name="Caminho do Detalhamento 2D (SolidWorks)")
    caminho_pdf = models.CharField(max_length=500, blank=True, null=True, verbose_name="Caminho do PDF")
    caminho_adicional = models.CharField(max_length=500, blank=True, null=True, verbose_name="Caminho adicional")

    @property
    def eh_desenho_tecnico(self) -> bool:
        return self.tipo_documento == 'DT'

    @property
    def codigo_completo(self):
        xxx = self.tipo_documento
        conjunto = self.item.subconjunto.conjunto
        yyyy = conjunto.os.numero_doc
        if conjunto.eh_modelo_2:
            vvv = str(conjunto.acronimo_vv).strip()
            ttt = str(self.item.acronimo_tt).strip()
            return f"{xxx}.{yyyy}.{vvv}.{ttt}"
        vv = str(conjunto.acronimo_vv).strip()
        uu = str(self.item.subconjunto.acronimo_uu).strip()
        tt = str(self.item.acronimo_tt).strip()
        return f"{xxx}.{yyyy}.{vv}.{uu}.{tt}"

    @property
    def nome_arquivo_padrao(self):
        return f"{self.codigo_completo}-{self.revisao}"

    @property
    def nome_pasta_tipo_documento(self) -> str:
        dict_docs = dict(TIPO_DOCUMENTO_CHOICES)
        nome_tipo = dict_docs.get(self.tipo_documento, self.tipo_documento)
        return sanitizar_segmento_pasta(nome_tipo, self.tipo_documento)

    @property
    def caminho_pasta(self) -> str:
        os_obj = self.item.subconjunto.conjunto.os
        return os.path.join(os_obj.caminho_projetos, self.nome_pasta_tipo_documento)

    def obter_pasta_destino(self, criar: bool = False) -> str:
        if criar:
            garantir_pasta(self.caminho_pasta)
        return self.caminho_pasta

    @property
    def nome_completo_formatado(self):
        subconjunto = self.item.subconjunto
        conjunto = subconjunto.conjunto
        os_obj = conjunto.os
        t_os = os_obj.titulo_documentos

        dict_docs = dict(TIPO_DOCUMENTO_CHOICES)
        t_tipo = dict_docs.get(self.tipo_documento, self.tipo_documento)

        conj_cod = str(conjunto.acronimo_vv or "").strip()
        sub_cod = str(subconjunto.acronimo_uu or "").strip()
        eh_conj_geral = conj_cod in ("01", "001", "1")
        eh_sub_geral = True if conjunto.eh_modelo_2 else (sub_cod in ("01", "001", "1"))

        t_conj = ""
        t_sub = ""
        if not self.esconder_titulo_2:
            if self.titulo_2_custom and str(self.titulo_2_custom).strip():
                t_conj = self.titulo_2_custom
            else:
                if not eh_conj_geral:
                    t_conj = conjunto.titulo_1 or ""
                if (
                    not conjunto.eh_modelo_2
                    and not eh_sub_geral
                    and subconjunto.titulo_2
                    and str(subconjunto.titulo_2).strip()
                ):
                    t_sub = subconjunto.titulo_2

        t_item = ""
        tem_item_custom = bool(self.titulo_3_custom and str(self.titulo_3_custom).strip())
        if not self.esconder_titulo_3:
            if tem_item_custom:
                t_item = self.titulo_3_custom
            else:
                item_padrao = str(self.item.titulo_3 or "").strip()
                eh_doc_geral = (
                    self.tipo_documento in TIPOS_DOCUMENTO_GERAIS
                    and eh_conj_geral
                    and eh_sub_geral
                )
                eh_item_placeholder = item_padrao.lower() in (
                    "geral",
                    "item principal",
                    "arquivos gerais",
                )
                if not eh_doc_geral and not eh_item_placeholder:
                    t_item = item_padrao

        partes = [str(p).strip() for p in [t_os, t_conj, t_sub, t_item, t_tipo] if p and str(p).strip()]
        return " - ".join(partes).upper()

    def clean(self):
        super().clean()
        if self.item_id and self.tipo_documento:
            qs = DocumentoItem.objects.filter(item=self.item, tipo_documento=self.tipo_documento)
            if self.pk:
                qs = qs.exclude(pk=self.pk)
            if qs.exists():
                raise ValidationError(f"Já existe um documento do tipo '{self.get_tipo_documento_display()}' cadastrado para este Item.")

    def save(self, *args, **kwargs):
        for campo_cad in ("caminho_modelo_3d", "caminho_detalhamento_2d"):
            val = getattr(self, campo_cad, None)
            if isinstance(val, str):
                limpo = val.strip().strip('"').strip("'")
                setattr(self, campo_cad, limpo or None)

        reorganizar = False
        if self.pk:
            antigo = DocumentoItem.objects.filter(pk=self.pk).values(
                "item_id", "tipo_documento", "revisao"
            ).first()
            if antigo and (
                antigo["item_id"] != self.item_id
                or antigo["tipo_documento"] != self.tipo_documento
                or antigo["revisao"] != self.revisao
            ):
                reorganizar = True

        self.full_clean()
        super().save(*args, **kwargs)
        if reorganizar:
            realocar_arquivos_documento(self)

    def delete(self, *args, **kwargs):
        backup_e_excluir_arquivos_documentos(self.item.subconjunto.conjunto.os, [self])
        super().delete(*args, **kwargs)

    def tratar_upload_arquivo(self, arquivo_upload, tipo_campo='editavel'):
        if not arquivo_upload:
            return None

        nome_arquivo_enviado, ext = os.path.splitext(arquivo_upload.name)
        ext = ext.lower()

        if tipo_campo == 'editavel':
            from organizador.services.config_service import obter_extensoes_editaveis

            permitidas = obter_extensoes_editaveis(self.tipo_documento)
            if permitidas and ext not in permitidas:
                raise ValidationError(
                    f"A extensão '{ext}' não é permitida para este tipo de documento. Permitidas: {', '.join(permitidas)}"
                )
            codigo_enviado, _ = decompor_nome_revisao_arquivo(arquivo_upload.name)
            if codigo_enviado.upper() != self.codigo_completo.upper():
                raise ValidationError(
                    f"O nome do arquivo editável enviado deve começar com o código '{self.codigo_completo}' (ex.: '{self.codigo_completo}{ext}' ou '{self.nome_arquivo_padrao}{ext}')."
                )
            nome_base_arquivo = f"{self.codigo_completo}{ext}"
        else:
            if tipo_campo == 'pdf' and ext != '.pdf':
                raise ValidationError("O arquivo enviado para o PDF precisa ser estritamente no formato .pdf")
            codigo_enviado, rev_enviada = decompor_nome_revisao_arquivo(arquivo_upload.name)
            codigo_ok = codigo_enviado.upper() == self.codigo_completo.upper()
            rev_ok = (
                rev_enviada is None
                or rev_enviada.upper() == self.revisao.upper()
                or rev_enviada.upper() not in REVISOES_VALIDAS
            )
            if not (codigo_ok and rev_ok):
                raise ValidationError(
                    f"O nome do arquivo enviado ('{arquivo_upload.name}') não confere com '{self.codigo_completo}' "
                    f"na revisão '{self.revisao}'. Padrões aceitos: '{self.nome_arquivo_padrao}{ext}', "
                    f"'{self.codigo_completo}={int(self.revisao[1:])}{ext}' ou '{self.codigo_completo}-{int(self.revisao[1:])}{ext}' "
                    f"(será salvo sempre como '{self.nome_arquivo_padrao}{ext}')."
                )
            nome_base_arquivo = f"{self.nome_arquivo_padrao}{ext}"

        pasta_destino = self.obter_pasta_destino(criar=True)
        caminho_destino_final = os.path.join(pasta_destino, nome_base_arquivo)

        if tipo_campo == 'pdf' and self.caminho_pdf and os.path.isfile(self.caminho_pdf):
            if os.path.normcase(os.path.abspath(self.caminho_pdf)) != os.path.normcase(os.path.abspath(caminho_destino_final)):
                self.mover_para_obsoleto(self.caminho_pdf, pasta_destino)

        if os.path.exists(caminho_destino_final):
            self.mover_para_obsoleto(caminho_destino_final, pasta_destino)

        with open(caminho_destino_final, 'wb+') as destino:
            for chunk in arquivo_upload.chunks():
                destino.write(chunk)

        return caminho_destino_final

    def adicionar_arquivo_adicional(self, arquivo_upload, finalidade: str, descricao: str = "", user=None):
        if not arquivo_upload:
            return None

        finalidade_limpa = str(finalidade or "").strip()
        finalidades_validas = dict(ArquivoAdicionalDocumento.Finalidade.choices)
        if not finalidade_limpa or finalidade_limpa not in finalidades_validas:
            raise ValidationError(
                "É obrigatório selecionar uma finalidade válida para o arquivo adicional."
            )

        nome_orig = os.path.basename(arquivo_upload.name)
        nome_base, ext = os.path.splitext(nome_orig)
        ext = ext.lower()
        nome_seguro = sanitizar_segmento_pasta(nome_base, self.nome_arquivo_padrao)
        nome_final = f"{nome_seguro}{ext}"

        pasta_finalidade = ArquivoAdicionalDocumento.obter_pasta_finalidade(
            self, finalidade_limpa, criar=True
        )
        caminho_destino = os.path.join(pasta_finalidade, nome_final)

        if os.path.exists(caminho_destino):
            self.mover_para_obsoleto(caminho_destino, pasta_finalidade)

        with open(caminho_destino, 'wb+') as destino:
            for chunk in arquivo_upload.chunks():
                destino.write(chunk)

        usuario_envio = user if (user and getattr(user, "is_authenticated", False)) else None
        existente = self.arquivos_adicionais.filter(
            finalidade=finalidade_limpa,
            nome_arquivo__iexact=nome_final,
        ).first()
        if existente:
            existente.caminho_arquivo = caminho_destino
            existente.nome_arquivo = nome_final
            if descricao:
                existente.descricao = descricao.strip()
            if usuario_envio:
                existente.enviado_por = usuario_envio
            existente.save()
            return existente

        return ArquivoAdicionalDocumento.objects.create(
            documento=self,
            finalidade=finalidade_limpa,
            descricao=(descricao or "").strip(),
            nome_arquivo=nome_final,
            caminho_arquivo=caminho_destino,
            enviado_por=usuario_envio,
        )

    def mover_para_obsoleto(self, caminho_arquivo_atual, pasta_destino):
        pasta_obsoleto = garantir_pasta(os.path.join(pasta_destino, "OBSOLETO"))
        timestamp = datetime.now().strftime("%d-%m-%Y_%H-%M")
        nome_arq, ext = os.path.splitext(os.path.basename(caminho_arquivo_atual))
        caminho_obsoleto = os.path.join(pasta_obsoleto, f"{nome_arq}_{timestamp}{ext}")
        idx = 2
        while os.path.exists(caminho_obsoleto):
            caminho_obsoleto = os.path.join(pasta_obsoleto, f"{nome_arq}_{timestamp}_{idx}{ext}")
            idx += 1
        shutil.move(caminho_arquivo_atual, caminho_obsoleto)
        return caminho_obsoleto

    def salvar_pdf_revisao_obsoleta(self, arquivo_upload, revisao_arq: str | None = None) -> str:
        if not arquivo_upload:
            return ""
        _, ext = os.path.splitext(arquivo_upload.name)
        ext = ext.lower()
        if ext != '.pdf':
            raise ValidationError("Apenas arquivos .pdf podem ser arquivados como revisão anterior de PDF.")

        codigo_enviado, rev_detectada = decompor_nome_revisao_arquivo(arquivo_upload.name)
        rev_final = (revisao_arq or rev_detectada or "").strip().upper()
        if codigo_enviado.upper() != self.codigo_completo.upper():
            raise ValidationError(
                f"O arquivo '{arquivo_upload.name}' não pertence ao código '{self.codigo_completo}'."
            )
        if not rev_final or rev_final not in REVISOES_VALIDAS:
            raise ValidationError(
                f"Revisão '{rev_final}' inválida para '{arquivo_upload.name}'. Permitido: R00 até R09."
            )

        pasta_destino = self.obter_pasta_destino(criar=True)
        pasta_obsoleto = garantir_pasta(os.path.join(pasta_destino, "OBSOLETO"))
        timestamp = datetime.now().strftime("%d-%m-%Y_%H-%M")
        nome_padrao = f"{self.codigo_completo}-{rev_final}"
        caminho_obsoleto = os.path.join(pasta_obsoleto, f"{nome_padrao}_{timestamp}{ext}")
        idx = 2
        while os.path.exists(caminho_obsoleto):
            caminho_obsoleto = os.path.join(pasta_obsoleto, f"{nome_padrao}_{timestamp}_{idx}{ext}")
            idx += 1

        with open(caminho_obsoleto, 'wb+') as destino:
            for chunk in arquivo_upload.chunks():
                destino.write(chunk)

        return caminho_obsoleto

    @property
    def alerta_prazo(self):
        if not self.data_emissao_final:
            return None
        dias_restantes = (self.data_emissao_final - date.today()).days
        if dias_restantes > 3:
            return 'green'
        elif 2 <= dias_restantes <= 3:
            return 'yellow'
        else:
            return 'red'

    @property
    def nome_arquivo_pdf_atual(self):
        return os.path.basename(self.caminho_pdf) if self.caminho_pdf else ""

    @property
    def nome_arquivo_editavel_atual(self):
        return os.path.basename(self.caminho_editavel) if self.caminho_editavel else ""

    @property
    def nome_modelo_3d_atual(self):
        return os.path.basename(self.caminho_modelo_3d) if self.caminho_modelo_3d else ""

    @property
    def nome_detalhamento_2d_atual(self):
        return os.path.basename(self.caminho_detalhamento_2d) if self.caminho_detalhamento_2d else ""

    @property
    def modelo_3d_existe(self) -> bool:
        return bool(self.caminho_modelo_3d and os.path.isfile(self.caminho_modelo_3d))

    @property
    def detalhamento_2d_existe(self) -> bool:
        return bool(self.caminho_detalhamento_2d and os.path.isfile(self.caminho_detalhamento_2d))

    @property
    def nome_arquivo_adicional_atual(self):
        return os.path.basename(self.caminho_adicional) if self.caminho_adicional else ""

    def __str__(self):
        return f"{self.codigo_completo} ({self.revisao})"


class ArquivoAdicionalDocumento(models.Model):
    class Finalidade(models.TextChoices):
        CORTE = "corte", "Corte"
        COTACAO = "cotacao", "Cotação"
        USINAGEM = "usinagem", "Usinagem"
        CALDEIRARIA = "caldeiraria", "Caldeiraria / Dobra"
        MONTAGEM = "montagem", "Montagem"
        INSPECAO = "inspecao", "Inspeção / Ensaio"
        MODELO_3D = "modelo_3d", "Modelo 3D (STEP / IGES)"
        AUXILIAR = "auxiliar", "Auxiliar"

    PASTA_POR_FINALIDADE = {
        Finalidade.CORTE: "Corte",
        Finalidade.COTACAO: "Cotação",
        Finalidade.USINAGEM: "Usinagem",
        Finalidade.CALDEIRARIA: "Caldeiraria",
        Finalidade.MONTAGEM: "Montagem",
        Finalidade.INSPECAO: "Inspeção",
        Finalidade.MODELO_3D: "Modelo 3D",
        Finalidade.AUXILIAR: "Auxiliar",
    }

    documento = models.ForeignKey(
        DocumentoItem,
        on_delete=models.CASCADE,
        related_name="arquivos_adicionais",
        verbose_name="Documento",
    )
    finalidade = models.CharField(
        max_length=40,
        verbose_name="Finalidade",
    )

    def get_finalidade_display(self) -> str:
        from organizador.services.config_service import obter_label_finalidade

        return obter_label_finalidade(self.finalidade)

    descricao = models.CharField(
        max_length=150,
        blank=True,
        verbose_name="Descrição / Observação",
    )
    nome_arquivo = models.CharField(max_length=255, verbose_name="Nome do Arquivo")
    caminho_arquivo = models.CharField(max_length=500, verbose_name="Caminho Físico")
    enviado_por = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        verbose_name="Enviado por",
    )
    criado_em = models.DateTimeField(auto_now_add=True, verbose_name="Enviado em")

    class Meta:
        ordering = ["finalidade", "nome_arquivo"]
        verbose_name = "Arquivo Adicional (Adendo)"
        verbose_name_plural = "Arquivos Adicionais (Adendos)"

    @classmethod
    def nome_pasta_finalidade(cls, finalidade: str) -> str:
        from organizador.services.config_service import obter_label_finalidade, obter_nome_pasta_finalidade

        pasta = obter_nome_pasta_finalidade(finalidade) or cls.PASTA_POR_FINALIDADE.get(finalidade)
        if pasta:
            return pasta
        return sanitizar_segmento_pasta(obter_label_finalidade(finalidade) or finalidade, "Auxiliar")

    @classmethod
    def obter_pasta_finalidade(cls, documento: DocumentoItem, finalidade: str, criar: bool = False) -> str:
        pasta_tipo = documento.obter_pasta_destino(criar=criar)
        pasta_sub = os.path.join(pasta_tipo, cls.nome_pasta_finalidade(finalidade))
        if criar:
            garantir_pasta(pasta_sub)
        return pasta_sub

    @property
    def pasta_finalidade_nome(self) -> str:
        return self.nome_pasta_finalidade(self.finalidade)

    @property
    def existe_no_disco(self) -> bool:
        return bool(self.caminho_arquivo and os.path.isfile(self.caminho_arquivo))

    def __str__(self):
        return f"[{self.get_finalidade_display()}] {self.nome_arquivo}"


class HistoricoDocumento(models.Model):
    documento = models.ForeignKey(DocumentoItem, on_delete=models.CASCADE, related_name='historico')
    usuario = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    acao = models.TextField()
    criado_em = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-criado_em']
        verbose_name = "Histórico de Documento"
        verbose_name_plural = "Históricos de Documentos"

    def __str__(self):
        return f"{self.documento.codigo_completo} - {self.acao}"
