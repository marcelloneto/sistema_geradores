from decimal import Decimal
from django.core.exceptions import ObjectDoesNotExist, ValidationError
from django.db import models
from cadastros.models import Fornecedor, UnidadeMedida


class ClasseTermica(models.TextChoices):
    Y = "Y", "Classe Y (90 °C)"
    A = "A", "Classe A (105 °C)"
    E = "E", "Classe E (120 °C)"
    B = "B", "Classe B (130 °C)"
    F = "F", "Classe F (155 °C)"
    H = "H", "Classe H (180 °C)"
    N = "N", "Classe N (200 °C)"
    R = "R", "Classe R (220 °C)"
    C = "C", "Classe C (> 220 °C)"


class LigaMetalica(models.TextChoices):
    AISI_1020 = "AISI 1020", "Aço Carbono AISI 1020"
    ASTM_A36 = "ASTM A36", "Aço Estrutural ASTM A36"
    AISI_1045 = "AISI 1045", "Aço Carbono AISI 1045"
    AISI_4140 = "AISI 4140", "Aço Liga AISI 4140"
    AISI_4340 = "AISI 4340", "Aço Liga AISI 4340"
    AISI_304 = "AISI 304", "Aço Inox AISI 304"
    AISI_316 = "AISI 316", "Aço Inox AISI 316"
    ACO_SILICIO = "ACO SILICIO", "Aço Silício (Elétrico)"
    LIGA_ACO = "LIGA DE ACO", "Liga de Aço (Fixadores)"
    ALUMINIO = "ALUMINIO", "Alumínio (5052 / 6061 / 6063)"
    COBRE = "COBRE", "Cobre Eletrolítico"
    LATAO = "LATAO", "Latão"
    BRONZE = "BRONZE", "Bronze"
    OUTRO = "OUTRO", "Outra Liga / Especificar"


DENSIDADE_POR_LIGA_KG_M3: dict[str, Decimal] = {
    LigaMetalica.AISI_1020: Decimal("7850.00"),
    LigaMetalica.ASTM_A36: Decimal("7850.00"),
    LigaMetalica.AISI_1045: Decimal("7850.00"),
    LigaMetalica.AISI_4140: Decimal("7850.00"),
    LigaMetalica.AISI_4340: Decimal("7850.00"),
    LigaMetalica.AISI_304: Decimal("7930.00"),
    LigaMetalica.AISI_316: Decimal("8000.00"),
    LigaMetalica.ACO_SILICIO: Decimal("7650.00"),
    LigaMetalica.LIGA_ACO: Decimal("7850.00"),
    LigaMetalica.ALUMINIO: Decimal("2700.00"),
    LigaMetalica.COBRE: Decimal("8960.00"),
    LigaMetalica.LATAO: Decimal("8500.00"),
    LigaMetalica.BRONZE: Decimal("8800.00"),
    LigaMetalica.OUTRO: Decimal("7850.00"),
}


def obter_densidade_padrao_liga(liga_codigo: str) -> Decimal:
    """Consulta a densidade na tabela LigaMetalicaConfig com fallback seguro."""
    from materiais.services.config_service import obter_densidade_liga

    fallback = DENSIDADE_POR_LIGA_KG_M3.get(liga_codigo, Decimal("7850.00"))
    return obter_densidade_liga(liga_codigo, default=fallback)

class MultiFinalidadesMixin(models.Model):
    """
    Mixin para materiais que podem atender a uma ou mais finalidades/aplicações
    configuráveis via `OpcaoTecnicaMaterial` (com fallback em `FINALIDADES_CHOICES`).
    """
    FINALIDADES_CHOICES = None  # Subclasse deve apontar para seu TextChoices (fallback)
    FINALIDADES_GRUPO = None    # Grupo correspondente em OpcaoTecnicaMaterial

    finalidades = models.JSONField(
        "Finalidades / Aplicações",
        default=list,
        blank=True,
        help_text="Selecione uma ou mais finalidades para este material.",
    )

    class Meta:
        abstract = True

    @classmethod
    def obter_opcoes_finalidades(cls) -> list[tuple[str, str]]:
        fallback = list(cls.FINALIDADES_CHOICES.choices) if cls.FINALIDADES_CHOICES else []
        if cls.FINALIDADES_GRUPO:
            from materiais.services.config_service import listar_opcoes_tecnicas

            return listar_opcoes_tecnicas(cls.FINALIDADES_GRUPO, fallback=fallback)
        return fallback

    def clean(self):
        super().clean()
        if self.finalidades is None:
            self.finalidades = []
        if not isinstance(self.finalidades, list):
            raise ValidationError({"finalidades": "Formato inválido para finalidades."})

        # Remove duplicatas preservando a ordem
        vistos = set()
        limpos = []
        for item in self.finalidades:
            if item and item not in vistos:
                vistos.add(item)
                limpos.append(item)
        self.finalidades = limpos

        opcoes = self.obter_opcoes_finalidades()
        if opcoes:
            validos = {choice[0] for choice in opcoes}
            invalidos = [v for v in self.finalidades if v not in validos]
            if invalidos:
                raise ValidationError(
                    {"finalidades": f"Finalidade(s) inválida(s): {', '.join(invalidos)}"}
                )

    @property
    def finalidades_display(self) -> list[str]:
        if not self.finalidades:
            return []
        mapa = dict(self.obter_opcoes_finalidades())
        return [mapa.get(cod, cod) for cod in self.finalidades]

    @property
    def finalidades_texto(self) -> str:
        return ", ".join(self.finalidades_display)

class Material(models.Model):
    class TipoMaterial(models.TextChoices):
        CONDUTOR = "condutor", "Condutor"
        ISOLACAO = "isolacao", "Isolação / Manta"
        FITA = "fita", "Fita / Cadarço"
        TERMORRETRATIL = "termorretratil", "Termorretrátil"
        RESINA_VERNIZ = "resina_verniz", "Resina / Verniz / Tinta / Massa"
        SOLDA = "solda", "Vareta de Solda / Brasagem"
        CORDAO_PAVIO = "cordao_pavio", "Pavio / Camisa / Aro"
        CALCO = "calco", "Calço"
        CUNHA = "cunha", "Cunha"
        SENSOR = "sensor", "Sensor de Temperatura"
        AUXILIAR = "auxiliar", "Material Auxiliar / Conexão"
        CHAPA = "chapa", "Chapa Metálica"
        BARRA_CHATA = "barra_chata", "Barra Chata"
        CANTONEIRA = "cantoneira", "Cantoneira"
        TUBO_PERFIL = "tubo_perfil", "Tubo / Perfil / Barra"
        FIXADOR = "fixador", "Fixador (Parafuso / Porca / Arruela)"
        TRANSMISSAO_MOVIMENTACAO = "transmissao_movimentacao", "Transmissão e Movimentação"

    class GrupoMaterial(models.TextChoices):
        BOBINAGEM_ELETRICA = "BOBINAGEM_ELETRICA", "Elétrica / Bobinagem"
        QUIMICOS_ACABAMENTO = "QUIMICOS_ACABAMENTO", "Químicos / Resinas / Pintura"
        ESTRUTURAL_METALICO = "ESTRUTURAL_METALICO", "Estrutural / Metais e Aços"
        FIXACAO = "FIXACAO", "Elementos de Fixação"
        TRANSMISSAO_MOVIMENTACAO = "TRANSMISSAO_MOVIMENTACAO", "Transmissão e Movimentação"
        AUXILIAR_CONEXAO = "AUXILIAR_CONEXAO", "Auxiliares / Conexões / Outros"

    GRUPO_PADRAO_POR_TIPO = {
        TipoMaterial.CONDUTOR: GrupoMaterial.BOBINAGEM_ELETRICA,
        TipoMaterial.ISOLACAO: GrupoMaterial.BOBINAGEM_ELETRICA,
        TipoMaterial.FITA: GrupoMaterial.BOBINAGEM_ELETRICA,
        TipoMaterial.TERMORRETRATIL: GrupoMaterial.BOBINAGEM_ELETRICA,
        TipoMaterial.CORDAO_PAVIO: GrupoMaterial.BOBINAGEM_ELETRICA,
        TipoMaterial.CALCO: GrupoMaterial.BOBINAGEM_ELETRICA,
        TipoMaterial.CUNHA: GrupoMaterial.BOBINAGEM_ELETRICA,
        TipoMaterial.SENSOR: GrupoMaterial.BOBINAGEM_ELETRICA,
        TipoMaterial.RESINA_VERNIZ: GrupoMaterial.QUIMICOS_ACABAMENTO,
        TipoMaterial.SOLDA: GrupoMaterial.QUIMICOS_ACABAMENTO,
        TipoMaterial.CHAPA: GrupoMaterial.ESTRUTURAL_METALICO,
        TipoMaterial.BARRA_CHATA: GrupoMaterial.ESTRUTURAL_METALICO,
        TipoMaterial.CANTONEIRA: GrupoMaterial.ESTRUTURAL_METALICO,
        TipoMaterial.TUBO_PERFIL: GrupoMaterial.ESTRUTURAL_METALICO,
        TipoMaterial.FIXADOR: GrupoMaterial.FIXACAO,
        TipoMaterial.TRANSMISSAO_MOVIMENTACAO: GrupoMaterial.TRANSMISSAO_MOVIMENTACAO,
        TipoMaterial.AUXILIAR: GrupoMaterial.AUXILIAR_CONEXAO,
    }

    TIPO_FIXO = None  # Sobrescrito pelas subclasses

    codigo_material = models.CharField(
        "Código",
        max_length=150,
        unique=True,
        null=True,
        blank=True,
    )
    ncm = models.CharField(
        "NCM",
        max_length=20,
        blank=True,
        db_index=True,
    )
    grupo_material = models.CharField(
        "Família",
        max_length=60,
        choices=GrupoMaterial.choices,
        blank=True,
        db_index=True,
    )
    familia = models.ForeignKey(
        "materiais.FamiliaMaterial",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="materiais",
        verbose_name="Modelo / Agrupamento",
        help_text="Agrupamento opcional para reunir variantes de medidas do mesmo modelo.",
    )
    nome = models.CharField("Nome", max_length=150)
    tipo_material = models.CharField(
        "Família / Tipo",
        max_length=30,
        choices=TipoMaterial.choices,
        db_index=True,
    )
    descricao = models.TextField("Descrição técnica", blank=True)
    ativo = models.BooleanField("Ativo", default=True)
    data_registro = models.DateTimeField("Data de registro", auto_now_add=True)
    data_atualizacao = models.DateTimeField("Última atualização", auto_now=True)

    class Meta:
        verbose_name = "Material"
        verbose_name_plural = "Materiais"
        ordering = ("tipo_material", "nome")
        indexes = [
            models.Index(fields=["codigo_material"]),
            models.Index(fields=["nome"]),
            models.Index(fields=["ativo"]),
        ]

    def __str__(self):
        prefixo = f"[{self.codigo_material}] " if self.codigo_material else ""
        return f"{prefixo}{self.nome}"

    def clean(self):
        if self.TIPO_FIXO:
            self.tipo_material = self.TIPO_FIXO
        if self.codigo_material is not None:
            self.codigo_material = self.codigo_material.strip().upper() or None
        if self.ncm:
            self.ncm = self.ncm.strip()
        if self.nome:
            self.nome = self.nome.strip()

    def save(self, *args, **kwargs):
        if self.TIPO_FIXO:
            self.tipo_material = self.TIPO_FIXO
        if not self.grupo_material and self.tipo_material:
            self.grupo_material = self.GRUPO_PADRAO_POR_TIPO.get(
                self.tipo_material,
                self.GrupoMaterial.AUXILIAR_CONEXAO,
            )
        if self.codigo_material is not None:
            self.codigo_material = self.codigo_material.strip().upper() or None
        if self.ncm:
            self.ncm = self.ncm.strip()
        super().save(*args, **kwargs)

    @property
    def instancia_especifica(self):
        """Retorna o objeto da subclasse filha correspondente."""
        if self._meta.concrete_model is not Material:
            return self
        mapa_relacoes = {
            self.TipoMaterial.CONDUTOR: "condutor",
            self.TipoMaterial.ISOLACAO: "isolacao",
            self.TipoMaterial.FITA: "fita",
            self.TipoMaterial.TERMORRETRATIL: "termorretratil",
            self.TipoMaterial.RESINA_VERNIZ: "resinaverniz",
            self.TipoMaterial.SOLDA: "materialsolda",
            self.TipoMaterial.CORDAO_PAVIO: "cordaopavio",
            self.TipoMaterial.CALCO: "calco",
            self.TipoMaterial.CUNHA: "cunha",
            self.TipoMaterial.SENSOR: "sensortemperatura",
            self.TipoMaterial.AUXILIAR: "materialauxiliar",
            self.TipoMaterial.CHAPA: "chapa",
            self.TipoMaterial.BARRA_CHATA: "barrachata",
            self.TipoMaterial.CANTONEIRA: "cantoneira",
            self.TipoMaterial.TUBO_PERFIL: "tuboperfil",
            self.TipoMaterial.FIXADOR: "fixador",
            self.TipoMaterial.TRANSMISSAO_MOVIMENTACAO: "transmissaomovimentacao",
        }
        relacao = mapa_relacoes.get(self.tipo_material)
        if relacao:
            try:
                return getattr(self, relacao)
            except (ObjectDoesNotExist, AttributeError):
                return self
        return self

    def _obter_precos_fornecedores_lista(self):
        """Retorna todas as cotações do material aproveitando prefetch_related quando disponível."""
        if not self.pk:
            return []
        cache = getattr(self, "_prefetched_objects_cache", None)
        if cache and "precos_fornecedores" in cache:
            return list(cache["precos_fornecedores"])
        return list(
            self.precos_fornecedores.select_related("fornecedor", "unidade_preco").all()
        )

    @property
    def precos_fornecedores_ativos(self):
        """
        Lista cotações ativas ordenadas por vigência principal:
        1) preferencial=True primeiro
        2) menor prioridade
        3) data_cotacao mais recente (nulos por último)
        4) menor id
        """
        ativos = [p for p in self._obter_precos_fornecedores_lista() if p.ativo]
        ativos.sort(
            key=lambda p: (
                not bool(p.preferencial),
                p.prioridade if p.prioridade is not None else 9999,
                p.data_cotacao is None,
                -(p.data_cotacao.toordinal()) if p.data_cotacao else 0,
                p.id or 0,
            )
        )
        return ativos

    @property
    def cotacao_principal(self):
        """Cotação comercial vigente principal entre os registros ativos."""
        ativos = self.precos_fornecedores_ativos
        return ativos[0] if ativos else None

    @property
    def preco_vigente(self):
        cot = self.cotacao_principal
        return cot.preco_unitario if cot else None

    @property
    def fornecedor_principal(self):
        cot = self.cotacao_principal
        return cot.fornecedor if cot else None

    @property
    def fornecedor_principal_id(self):
        cot = self.cotacao_principal
        return cot.fornecedor_id if cot else None

    @property
    def unidade_preco_vigente(self):
        cot = self.cotacao_principal
        return cot.unidade_preco if cot else None

    @property
    def referencia_fornecedor_vigente(self):
        cot = self.cotacao_principal
        return cot.referencia_fornecedor if cot else ""

    @property
    def data_cotacao_vigente(self):
        cot = self.cotacao_principal
        return cot.data_cotacao if cot else None

    @property
    def prioridade_vigente(self):
        cot = self.cotacao_principal
        return cot.prioridade if cot and cot.prioridade is not None else 1

    @property
    def total_cotacoes_ativas(self) -> int:
        return len(self.precos_fornecedores_ativos)

    @property
    def total_fornecedores_ativos(self) -> int:
        ativos = self.precos_fornecedores_ativos
        fornecedores_distintos = {p.fornecedor_id for p in ativos if p.fornecedor_id}
        return len(fornecedores_distintos)

    # Propriedades de compatibilidade com módulos legados que leem diretamente do Material
    @property
    def preco(self):
        return self.preco_vigente

    @property
    def fornecedor(self):
        return self.fornecedor_principal

    @property
    def fornecedor_id(self):
        return self.fornecedor_principal_id

    @property
    def unidade_preco(self):
        return self.unidade_preco_vigente

    @property
    def codigo_fornecedor(self):
        return self.referencia_fornecedor_vigente

    @property
    def data_atualizacao_preco(self):
        return self.data_cotacao_vigente

    @property
    def prioridade(self):
        return self.prioridade_vigente


class PrecoFornecedorMaterial(models.Model):
    """
    Registro dependente de preço e cotação comercial por fornecedor para um Material.
    Permite cadastrar um mesmo material técnico uma única vez e associar múltiplas
    cotações de fornecedores distintos com controle de prioridade e preferencial.
    """

    material = models.ForeignKey(
        Material,
        on_delete=models.CASCADE,
        related_name="precos_fornecedores",
        verbose_name="Material",
    )
    fornecedor = models.ForeignKey(
        Fornecedor,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="precos_materiais",
        verbose_name="Fornecedor",
    )
    referencia_fornecedor = models.CharField(
        "Ref. do fornecedor",
        max_length=150,
        blank=True,
    )
    preco_unitario = models.DecimalField(
        "Preço unitário",
        max_digits=12,
        decimal_places=4,
        null=True,
        blank=True,
    )
    unidade_preco = models.ForeignKey(
        UnidadeMedida,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="+",
        verbose_name="Unidade de preço",
    )
    data_cotacao = models.DateField(
        "Data da cotação",
        null=True,
        blank=True,
    )
    prioridade = models.PositiveSmallIntegerField(
        "Prioridade",
        default=1,
        help_text="Ordem de prioridade da cotação (1 = maior prioridade).",
    )
    preferencial = models.BooleanField(
        "Preferencial",
        default=False,
        help_text="Define esta cotação como principal/preferencial do material.",
    )
    observacao = models.CharField(
        "Observação",
        max_length=255,
        blank=True,
    )
    ativo = models.BooleanField("Ativo", default=True)
    data_registro = models.DateTimeField("Data de registro", auto_now_add=True)
    data_atualizacao = models.DateTimeField("Última atualização", auto_now=True)

    class Meta:
        verbose_name = "Preço por Fornecedor"
        verbose_name_plural = "Preços por Fornecedor"
        ordering = ("-ativo", "-preferencial", "prioridade", "-data_cotacao", "id")
        indexes = [
            models.Index(fields=["material", "ativo", "preferencial", "prioridade"]),
        ]

    def __str__(self):
        forn = self.fornecedor.nome if self.fornecedor_id and self.fornecedor else "Sem fornecedor"
        if self.preco_unitario is not None:
            un = f"/{self.unidade_preco.simbolo}" if self.unidade_preco_id and self.unidade_preco else ""
            return f"{forn} — R$ {self.preco_unitario:.2f}{un}"
        return forn

    def clean(self):
        super().clean()
        if self.referencia_fornecedor:
            self.referencia_fornecedor = self.referencia_fornecedor.strip()
        if self.observacao:
            self.observacao = self.observacao.strip()
        if (
            self.fornecedor_id is None
            and self.preco_unitario is None
            and not self.referencia_fornecedor
        ):
            raise ValidationError(
                "Informe ao menos o fornecedor, o preço unitário ou a referência do fornecedor."
            )
        if self.preco_unitario is not None and self.preco_unitario < 0:
            raise ValidationError({"preco_unitario": "O preço unitário não pode ser negativo."})

    def save(self, *args, **kwargs):
        if self.referencia_fornecedor:
            self.referencia_fornecedor = self.referencia_fornecedor.strip()
        if self.observacao:
            self.observacao = self.observacao.strip()
        super().save(*args, **kwargs)
        if self.preferencial and self.ativo and self.material_id:
            (
                PrecoFornecedorMaterial.objects.filter(
                    material_id=self.material_id,
                    preferencial=True,
                )
                .exclude(pk=self.pk)
                .update(preferencial=False)
            )


