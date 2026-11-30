import os
import re
import shutil
from datetime import datetime, date

from django.conf import settings
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.db import models

from cadastros.models import OrdemServico as OrdemServicoCadastros, Usinas
from .sync_fs import (
    backup_e_excluir_arquivos_documentos,
    backup_e_excluir_pasta_os,
    mover_pasta_os,
    realocar_arquivos_documento,
    realocar_documentos_queryset,
)

CRIADOR_CHOICES = [
    ('Rebeca Palma', 'Rebeca Palma'),
    ('Marcello Neto', 'Marcello Neto'),
    ('Alexandre Oliveira', 'Alexandre Oliveira'),
    ('Fábio Watanabe', 'Fábio Watanabe'),
    ('Ricardo Ferreira', 'Ricardo Ferreira'),
    ('Bruno Romano', 'Bruno Romano'),
]

DISCIPLINA_CHOICES = [
    ('GER', 'Geral'),
    ('MEC', 'Mecânica'),
    ('ELE', 'Elétrica'),
]

TIPO_DOCUMENTO_CHOICES = [
    ('RT', 'Relatório técnico'),
    ('DT', 'Desenho técnico'),
    ('CRO', 'Cronograma'),
    ('PRO', 'Procedimento'),
    ('PO.PRO', 'Procedimento da produção'),
    ('IT.PRO', 'Instrução de trabalho da produção'),
    ('LM', 'Lista de Materiais'),
    ('PIT', 'Plano de Inspeção e teste'),
    ('DB', 'DataBook'),
    ('MC', 'Memorial de cálculo'),
]

EXTENSOES_EDITAVEIS_PERMITIDAS = {
    'RT': ['.docx', '.doc'],
    'DT': ['.slddrw', '.sldprt', '.sldasm', '.idw', '.dwg', '.dxf'],
    'CRO': ['.xlsx', '.xls', '.docx', '.doc', '.pptx', '.ppt', '.mpp'],
    'PRO': ['.docx', '.doc'],
    'PO.PRO': ['.docx', '.doc'],
    'IT.PRO': ['.docx', '.doc'],
    'LM': ['.xlsx', '.xls', '.docx', '.doc'],
    'PIT': ['.xlsx', '.xls', '.docx', '.doc'],
    'DB': ['.xlsx', '.xls', '.docx', '.doc'],
    'MC': ['.docx', '.doc', '.xlsx', '.xls'],
}

STATUS_DOCUMENTO_CHOICES = [
    ('Não iniciado', 'Não iniciado'),
    ('Em elaboração', 'Em elaboração'),
    ('Em revisão', 'Em revisão'),
    ('Em análise', 'Em análise'),
    ('Para aprovação', 'Para aprovação'),
    ('Aprovado', 'Aprovado'),
    ('Em fabricação', 'Em fabricação'),
    ('Cancelado', 'Cancelado'),
]

REVISAO_CHOICES = [(f"R{i:02d}", f"R{i:02d}") for i in range(21)]

MODELO_CODIGO_CHOICES = [
    ('modelo_1', 'Modelo 1 — Conjunto / Subconjunto / Item (XX.YYYY.VV.TT.UU)'),
    ('modelo_2', 'Modelo 2 — Componente / Item (XX.YYYY.VVV.TTT)'),
]

# Documentos gerais do projeto que em Conjunto 01 / Subconjunto 01 usam apenas "NOME OS - TIPO DE DOCUMENTO"
TIPOS_DOCUMENTO_GERAIS = {'DB', 'LM', 'CRO', 'IT.PRO', 'PO.PRO', 'PIT', 'MC'}

_CHARS_INVALIDOS_PASTA = re.compile(r'[<>:"/\\|?*]+')


def sanitizar_segmento_pasta(texto: str, padrao: str = "SEM DEFINICAO") -> str:
    """Remove caracteres inválidos de nomes de pastas no Windows preservando acentos e caixa."""
    limpo = _CHARS_INVALIDOS_PASTA.sub("-", str(texto or "")).strip().rstrip(".")
    limpo = re.sub(r"\s+", " ", limpo)
    return limpo or padrao


def garantir_pasta(caminho: str) -> str:
    """Verifica se a pasta existe e cria sob demanda caso não exista."""
    if caminho and not os.path.exists(caminho):
        os.makedirs(caminho, exist_ok=True)
    return caminho


def executar_backup_e_exclusao_pasta(caminho_pasta_alvo):
    if caminho_pasta_alvo and os.path.exists(caminho_pasta_alvo):
        diretorio_pai = os.path.dirname(caminho_pasta_alvo)
        nome_pasta_original = os.path.basename(caminho_pasta_alvo)
        timestamp = datetime.now().strftime("%d-%m-%Y_%H-%M")
        nome_pasta_backup = f"{nome_pasta_original}_{timestamp}"
        caminho_backup = os.path.join(diretorio_pai, nome_pasta_backup)
        try:
            shutil.copytree(caminho_pasta_alvo, caminho_backup)
            shutil.rmtree(caminho_pasta_alvo)
            return caminho_backup
        except Exception as e:
            print(f"Erro ao realizar backup físico no Explorer: {e}")
    return None


class OrdemServico(models.Model):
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
    descricao = models.CharField(max_length=200, verbose_name="Complemento / Descrição (opcional)", blank=True)
    criado_por = models.CharField(max_length=50, choices=CRIADOR_CHOICES, verbose_name="Criado por", blank=True)
    criado_em = models.DateTimeField(auto_now_add=True)

    @property
    def numero_os(self):
        return self.ordem_cadastros.numero if self.ordem_cadastros else ""

    @property
    def nome_os(self):
        if self.ordem_cadastros and self.ordem_cadastros.nome:
            return self.ordem_cadastros.nome
        return self.descricao or "Projeto"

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
        """`base / NOME CLIENTE`"""
        return os.path.join(settings.CAMINHO_BASE_PROJETOS, self.nome_cliente_pasta)

    @property
    def caminho_backups(self) -> str:
        """`base / NOME CLIENTE / backups`"""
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
        """Padrão: `<número OS> - <nome OS>` (ex.: `2920.03-2026 - Reengenharia UG01 (130)`)."""
        num = sanitizar_segmento_pasta(self.numero_os, "OS")
        nome = sanitizar_segmento_pasta(self.nome_os, "Projeto")
        # Evita duplicar caso o número já contenha o próprio nome legado
        if nome.lower() in num.lower():
            return num
        return f"{num} - {nome}"

    @property
    def caminho_pasta(self) -> str:
        """
        Com usina: `base / NOME CLIENTE / USINA / número OS - nome OS`
        Sem usina vinculada: `base / NOME CLIENTE / número OS - nome OS`
        """
        partes = [settings.CAMINHO_BASE_PROJETOS, self.nome_cliente_pasta]
        if self.nome_usina_pasta:
            partes.append(self.nome_usina_pasta)
        partes.append(self.nome_pasta_os)
        return os.path.join(*partes)

    @property
    def caminho_projetos(self) -> str:
        """`.../número OS - nome OS / Projetos`"""
        return os.path.join(self.caminho_pasta, "Projetos")

    def clean(self):
        super().clean()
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

            duplicada = OrdemServico.objects.filter(ordem_cadastros=self.ordem_cadastros, usina=usina_alvo)
            if self.pk:
                duplicada = duplicada.exclude(pk=self.pk)
            if duplicada.exists():
                raise ValidationError("Já existe uma organização cadastrada para esta Ordem de Serviço e Usina.")

    def save(self, *args, **kwargs):
        pasta_antiga = None
        numero_doc_antigo = None
        if self.pk:
            antigo = (
                OrdemServico.objects.select_related("ordem_cadastros__cliente", "usina")
                .filter(pk=self.pk)
                .first()
            )
            if antigo:
                pasta_antiga = antigo.caminho_pasta
                numero_doc_antigo = antigo.numero_doc

        if self.ordem_cadastros and not self.descricao:
            self.descricao = self.ordem_cadastros.nome or ""
        self.full_clean()
        super().save(*args, **kwargs)

        if pasta_antiga and pasta_antiga != self.caminho_pasta:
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
    criado_por = models.CharField(max_length=50, choices=CRIADOR_CHOICES, verbose_name="Criado por")

    class Meta:
        unique_together = ('os', 'acronimo_vv')

    @property
    def eh_modelo_2(self) -> bool:
        return self.modelo_codigo == self.MODELO_2

    @property
    def caminho_pasta(self):
        return self.os.caminho_projetos

    def clean(self):
        super().clean()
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
    criado_por = models.CharField(max_length=50, choices=CRIADOR_CHOICES, verbose_name="Criado por")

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
        docs = list(
            DocumentoItem.objects.filter(item__subconjunto=self).select_related(
                "item__subconjunto__conjunto__os__ordem_cadastros__cliente",
                "item__subconjunto__conjunto__os__usina",
            )
        )
        backup_e_excluir_arquivos_documentos(self.conjunto.os, docs)
        super().delete(*args, **kwargs)

    def __str__(self):
        return f"Subconjunto {self.acronimo_uu} {('- ' + self.titulo_2) if self.titulo_2 else ''}"


class Item(models.Model):
    subconjunto = models.ForeignKey(Subconjunto, on_delete=models.CASCADE, related_name='itens', verbose_name="Subconjunto")
    acronimo_tt = models.CharField(max_length=10, verbose_name="Nº do Item (TT)")
    titulo_3 = models.CharField(max_length=150, blank=True, null=True, verbose_name="Título 3 (Opcional)")
    criado_por = models.CharField(max_length=50, choices=CRIADOR_CHOICES, verbose_name="Criado por")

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


class DocumentoItem(models.Model):
    item = models.ForeignKey(Item, on_delete=models.CASCADE, related_name='documentos', verbose_name="Item")
    tipo_documento = models.CharField(max_length=20, choices=TIPO_DOCUMENTO_CHOICES, verbose_name="Tipo de Documento (XXX)")
    criado_por = models.CharField(max_length=50, choices=CRIADOR_CHOICES, verbose_name="Criado por")

    esconder_titulo_2 = models.BooleanField(default=False, verbose_name="Ocultar Título 2")
    esconder_titulo_3 = models.BooleanField(default=False, verbose_name="Ocultar Título 3")

    titulo_2_custom = models.CharField(max_length=150, blank=True, null=True, verbose_name="Título 2 Customizado")
    titulo_3_custom = models.CharField(max_length=150, blank=True, null=True, verbose_name="Título 3 Customizado")

    status = models.CharField(max_length=30, choices=STATUS_DOCUMENTO_CHOICES, default='Não iniciado', verbose_name="Status do Documento")
    revisao = models.CharField(max_length=5, choices=REVISAO_CHOICES, default='R00', verbose_name="Revisão Atual (XX)")

    responsavel = models.CharField(max_length=50, choices=CRIADOR_CHOICES, blank=True, null=True, verbose_name="Responsável")
    data_emissao_inicial = models.DateField(blank=True, null=True, verbose_name="Data de Emissão Inicial")
    data_emissao_final = models.DateField(blank=True, null=True, verbose_name="Data de Emissão Final")

    caminho_editavel = models.CharField(max_length=500, blank=True, null=True, verbose_name="Caminho do editável")
    caminho_pdf = models.CharField(max_length=500, blank=True, null=True, verbose_name="Caminho do PDF")
    caminho_adicional = models.CharField(max_length=500, blank=True, null=True, verbose_name="Caminho adicional")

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
        """
        Caminho da pasta do Tipo de Documento (sem criá-la antecipadamente):
        `base / NOME CLIENTE / [USINA /] número OS - nome OS / Projetos / <Tipo de Documento>`
        """
        os_obj = self.item.subconjunto.conjunto.os
        return os.path.join(os_obj.caminho_projetos, self.nome_pasta_tipo_documento)

    def obter_pasta_destino(self, criar: bool = False) -> str:
        """
        Retorna `.../Projetos/<Tipo de Documento>`.
        Se `criar=True`, verifica a existência e cria a pasta sob demanda.
        """
        if criar:
            garantir_pasta(self.caminho_pasta)
        return self.caminho_pasta

    @property
    def nome_completo_formatado(self):
        subconjunto = self.item.subconjunto
        conjunto = subconjunto.conjunto
        os_obj = conjunto.os
        t_os = os_obj.nome_os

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
            permitidas = EXTENSOES_EDITAVEIS_PERMITIDAS.get(self.tipo_documento, [])
            if permitidas and ext not in permitidas:
                raise ValidationError(
                    f"A extensão '{ext}' não é permitida para este tipo de documento. Permitidas: {', '.join(permitidas)}"
                )
            if nome_arquivo_enviado.upper() != self.codigo_completo.upper():
                raise ValidationError(
                    f"O nome do arquivo editável enviado deve seguir rigorosamente o padrão: '{self.codigo_completo}{ext}'"
                )
            nome_base_arquivo = f"{self.codigo_completo}{ext}"
        else:
            if tipo_campo == 'pdf' and ext != '.pdf':
                raise ValidationError("O arquivo enviado para o PDF precisa ser estritamente no formato .pdf")
            if nome_arquivo_enviado.upper() != self.nome_arquivo_padrao.upper():
                raise ValidationError(
                    f"O nome do arquivo enviado deve seguir rigorosamente o padrão: '{self.nome_arquivo_padrao}{ext}'"
                )
            nome_base_arquivo = f"{self.nome_arquivo_padrao}{ext}"

        # Cria sob demanda: .../Projetos/<Tipo de Documento>/
        pasta_destino = self.obter_pasta_destino(criar=True)
        caminho_destino_final = os.path.join(pasta_destino, nome_base_arquivo)

        if os.path.exists(caminho_destino_final):
            self.mover_para_obsoleto(caminho_destino_final, pasta_destino)

        with open(caminho_destino_final, 'wb+') as destino:
            for chunk in arquivo_upload.chunks():
                destino.write(chunk)

        return caminho_destino_final

    def mover_para_obsoleto(self, caminho_arquivo_atual, pasta_destino):
        pasta_obsoleto = garantir_pasta(os.path.join(pasta_destino, "OBSOLETO"))
        timestamp = datetime.now().strftime("%d-%m-%Y_%H-%M")
        nome_arq, ext = os.path.splitext(os.path.basename(caminho_arquivo_atual))
        novo_nome = f"{nome_arq}_{timestamp}{ext}"
        caminho_obsoleto = os.path.join(pasta_obsoleto, novo_nome)
        shutil.move(caminho_arquivo_atual, caminho_obsoleto)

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
    def nome_arquivo_adicional_atual(self):
        return os.path.basename(self.caminho_adicional) if self.caminho_adicional else ""

    def __str__(self):
        return f"{self.codigo_completo} ({self.revisao})"


class HistoricoDocumento(models.Model):
    documento = models.ForeignKey(DocumentoItem, on_delete=models.CASCADE, related_name='historico')
    usuario = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    acao = models.CharField(max_length=255)
    criado_em = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-criado_em']
        verbose_name = "Histórico de Documento"
        verbose_name_plural = "Históricos de Documentos"

    def __str__(self):
        return f"{self.documento.codigo_completo} - {self.acao}"
