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
    'CRO': ['.xlsx', '.xls', '.xlsm', '.mpp', '.docx', '.doc', '.pptx', '.ppt'],
    'PRO': ['.docx', '.doc'],
    'PO.PRO': ['.docx', '.doc'],
    'IT.PRO': ['.docx', '.doc'],
    'LM': ['.xlsx', '.xls', '.xlsm', '.mpp', '.docx', '.doc'],
    'PIT': ['.xlsx', '.xls', '.xlsm', '.mpp', '.docx', '.doc'],
    'DB': ['.xlsx', '.xls', '.xlsm', '.mpp', '.docx', '.doc'],
    'MC': ['.docx', '.doc', '.xlsx', '.xls', '.xlsm', '.mpp'],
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

REVISAO_CHOICES = [(f"R{i:02d}", f"R{i:02d}") for i in range(10)]
REVISOES_VALIDAS = {cod for cod, _ in REVISAO_CHOICES}

_REGEX_CODIGO_E_REVISAO = re.compile(
    r"^(?P<codigo>(?:PO\.PRO|IT\.PRO|[A-Z]+)\.[A-Z0-9]+\.\d+\.\d+(?:\.\d+)?)"
    r"(?:\s*(?:[-_]\s*R(?P<r1>\d{1,2})|=R?(?P<r2>\d{1,2})|-(?P<r3>\d{1,2}))(?=$|[\s_\-]))?",
    re.IGNORECASE,
)

_REGEX_SUFIXO_REVISAO = re.compile(
    r"(?:[-_\s]R(\d{1,2})|=R?(\d{1,2})|-(\d{1,2}))$",
    re.IGNORECASE,
)


def decompor_nome_revisao_arquivo(nome_arquivo: str) -> tuple[str, str | None]:
    """
    Separa o nome-base (sem extensão) em `(codigo_base, revisao_normalizada)`.
    Reconhece o código no início do nome seguido opcionalmente de revisão e texto/data:
      - `DT.2788.002.001-R01.pdf`            -> ('DT.2788.002.001', 'R01')
      - `DT.2788.002.001=1.pdf`              -> ('DT.2788.002.001', 'R01')
      - `DT.2788.002.001-2.pdf`              -> ('DT.2788.002.001', 'R02')
      - `CRO.2788.001.001=9 - 2026.11.25.pdf`-> ('CRO.2788.001.001', 'R09')
      - `MC.2788.003.002.docx`               -> ('MC.2788.003.002', None)
    """
    if not nome_arquivo:
        return "", None
    stem = os.path.splitext(os.path.basename(str(nome_arquivo)))[0].strip()

    m_full = _REGEX_CODIGO_E_REVISAO.match(stem)
    if m_full:
        codigo_base = m_full.group("codigo").strip()
        dig = m_full.group("r1") or m_full.group("r2") or m_full.group("r3")
        if dig is not None:
            return codigo_base, f"R{int(dig):02d}"
        return codigo_base, None

    m = _REGEX_SUFIXO_REVISAO.search(stem)
    if not m:
        return stem, None
    dig = m.group(1) or m.group(2) or m.group(3)
    num = int(dig)
    codigo_base = stem[:m.start()].strip()
    return codigo_base, f"R{num:02d}"


def extrair_revisao_nome_arquivo(nome_arquivo: str) -> str | None:
    """
    Extrai e normaliza a revisão (ex.: 'R00', 'R01', 'R02') do nome de um arquivo nos
    formatos `-R00`, `=0`, `=1`, `-0`, `-1`, etc. Retorna None se não houver revisão.
    """
    _, rev = decompor_nome_revisao_arquivo(nome_arquivo)
    return rev


def obter_choices_usuarios(
    incluir_vazio: bool = False,
    valor_atual: str | None = None,
    incluir_legado: bool = False,
    rotulo_vazio: str = "---------",
) -> list[tuple[str, str]]:
    """
    Retorna lista de tuplas (nome_valor, rotulo_exibicao) contendo apenas os usuários
    ativos cadastrados no sistema (com sua função/cargo).
    """
    choices: list[tuple[str, str]] = []
    if incluir_vazio:
        choices.append(("", rotulo_vazio))

    vistos: set[str] = set()
    try:
        usuarios = (
            User.objects.filter(is_active=True)
            .select_related("perfil")
            .order_by("first_name", "last_name", "username")
        )
        for u in usuarios:
            perfil = getattr(u, "perfil", None)
            if perfil is not None and not perfil.ativo_responsavel:
                continue
            nome = u.get_full_name().strip() or u.username
            if not nome or nome in vistos:
                continue
            funcao = (perfil.funcao or "").strip() if perfil is not None else ""
            rotulo = f"{nome} — {funcao}" if funcao else nome
            choices.append((nome, rotulo))
            vistos.add(nome)
    except Exception:
        # Durante migrações iniciais a tabela auth_user/perfil pode ainda não existir
        pass

    if incluir_legado:
        for nome, rotulo in CRIADOR_CHOICES:
            if nome not in vistos:
                choices.append((nome, rotulo))
                vistos.add(nome)

    if valor_atual and valor_atual not in vistos:
        choices.append((valor_atual, f"{valor_atual} (registro anterior)"))

    return choices

MODELO_CODIGO_CHOICES = [
    ('modelo_1', 'Modelo 1 — Conjunto / Subconjunto / Item (XX.YYYY.VV.UU.TT)'),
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


def _proximo_codigo_sequencial(codigos_existentes, digitos: int) -> str:
    """Retorna o próximo número sequencial formatado com zeros à esquerda."""
    maior = 0
    for cod in codigos_existentes:
        texto = str(cod or "").strip()
        if texto.isdigit():
            valor = int(texto)
            if valor > maior:
                maior = valor
    return f"{maior + 1:0{digitos}d}"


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

        if self.ordem_cadastros and not self.descricao:
            self.descricao = self.ordem_cadastros.nome or ""
        self.full_clean()
        super().save(*args, **kwargs)

        if modelo_antigo and modelo_antigo != self.modelo_codigo:
            for conj in self.conjuntos.all():
                conj.modelo_codigo = self.modelo_codigo
                conj.save()

        if not getattr(self, "_skip_fs_sync", False):
            from .sync_fs import norm_caminho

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
    """
    Documento vinculado a um Item da árvore documental.

    Nota sobre arquivos CAD (`caminho_modelo_3d` e `caminho_detalhamento_2d`):
    ambos são mantidos apenas como referências externas em rede e **não** sofrem
    realocação, movimentação ou renomeação física no disco durante operações de
    sincronização (`sync_fs.py`).
    """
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
        # Normaliza referências CAD externas: limpa espaços/aspas e converte vazio para None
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
            # Aceita revisão igual à do documento, ou sem revisão no nome, ou revisão legada > R09 sendo normalizada para self.revisao (R00–R09)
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

        # Cria sob demanda: .../Projetos/<Tipo de Documento>/
        pasta_destino = self.obter_pasta_destino(criar=True)
        caminho_destino_final = os.path.join(pasta_destino, nome_base_arquivo)

        # Ao atualizar PDF para nova revisão, arquiva a revisão anterior em OBSOLETO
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
        """
        Salva um arquivo adicional (adendo) dentro de `<pasta_tipo_documento>/<Finalidade>/`
        e cria o respectivo registro ArquivoAdicionalDocumento.
        """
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
        """
        Salva uma revisão anterior de PDF diretamente na subpasta OBSOLETO seguindo
        o padrão oficial `<codigo>-<RXX>_<timestamp>.pdf`.
        """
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

    # Identificação mecânica / vínculo com o Catálogo de Materiais e com Desenhos Filhos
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
        from decimal import Decimal, InvalidOperation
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
        from .identificador_mecanico import sugerir_cadastro_catalogo

        return sugerir_cadastro_catalogo(
            descricao=self.descricao,
            material=self.material,
            numero_peca=self.numero_peca,
            tipo_item_mecanico=self.tipo_item_mecanico,
            bitola_identificada=self.bitola_identificada,
            tem_catalogo=bool(self.material_catalogo_id or self.codigo_interno),
            tem_doc_referencia=bool(self.documento_referencia_id),
        )


class FinalidadeAdendoConfig(models.Model):
    """Tabela configurável de finalidades e pastas de adendos de documentos."""

    codigo = models.CharField(
        "Código",
        max_length=40,
        unique=True,
        help_text="Chave interna sem espaços (ex.: corte, cotacao, caldeiraria, modelo_3d).",
    )
    nome = models.CharField(
        "Nome de Exibição",
        max_length=80,
        help_text="Ex.: Caldeiraria / Dobra, Modelo 3D (STEP / IGES)",
    )
    nome_pasta = models.CharField(
        "Nome da Subpasta no Disco",
        max_length=80,
        help_text="Subpasta criada automaticamente dentro da pasta do documento (ex.: Corte, Cotação, Modelo 3D).",
    )
    ordem = models.PositiveSmallIntegerField("Ordem", default=50)
    ativo = models.BooleanField("Ativo", default=True)

    class Meta:
        ordering = ["ordem", "nome"]
        verbose_name = "Configuração — Finalidade de Adendo"
        verbose_name_plural = "Configurações — Finalidades de Adendos"

    def save(self, *args, **kwargs):
        if self.codigo:
            self.codigo = self.codigo.strip().lower()
        if self.nome_pasta:
            self.nome_pasta = sanitizar_segmento_pasta(self.nome_pasta, "Auxiliar")
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.nome} (pasta: {self.nome_pasta})"


class ExtensaoTipoDocumentoConfig(models.Model):
    """Tabela configurável de extensões editáveis aceitas por tipo de documento (RT, DT, CRO, etc.)."""

    tipo_documento = models.CharField(
        "Tipo de Documento",
        max_length=20,
        unique=True,
        choices=TIPO_DOCUMENTO_CHOICES,
    )
    extensoes_csv = models.CharField(
        "Extensões Permitidas (CSV)",
        max_length=255,
        help_text="Separadas por vírgula, com ponto (ex.: .docx,.doc,.xlsx).",
    )
    ativo = models.BooleanField("Ativo", default=True)

    class Meta:
        ordering = ["tipo_documento"]
        verbose_name = "Configuração — Extensões por Tipo de Documento"
        verbose_name_plural = "Configurações — Extensões por Tipo de Documento"

    def __str__(self):
        return f"{self.tipo_documento}: {self.extensoes_csv}"

