from decimal import Decimal
from django.core.exceptions import ValidationError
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

class MultiFinalidadesMixin(models.Model):
    """
    Mixin para materiais que podem atender a uma ou mais finalidades/aplicações
    definidas via `FINALIDADES_CHOICES` na subclasse.
    """
    FINALIDADES_CHOICES = None  # Subclasse deve apontar para seu TextChoices

    finalidades = models.JSONField(
        "Finalidades / Aplicações",
        default=list,
        blank=True,
        help_text="Selecione uma ou mais finalidades para este material.",
    )

    class Meta:
        abstract = True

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

        if self.FINALIDADES_CHOICES is not None:
            validos = {choice[0] for choice in self.FINALIDADES_CHOICES.choices}
            invalidos = [v for v in self.finalidades if v not in validos]
            if invalidos:
                raise ValidationError(
                    {"finalidades": f"Finalidade(s) inválida(s): {', '.join(invalidos)}"}
                )

    @property
    def finalidades_display(self) -> list[str]:
        if not self.finalidades:
            return []
        mapa = dict(self.FINALIDADES_CHOICES.choices) if self.FINALIDADES_CHOICES else {}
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

    class GrupoSankhya(models.TextChoices):
        CONDUTORES = "CONDUTORES", "Condutores"
        ISOLADORES = "ISOLADORES", "Isoladores"
        MATERIAIS_ISOLANTES = "MATERIAIS ISOLANTES", "Materiais Isolantes"
        RESINAS = "RESINAS", "Resinas"
        PRODUTOS_QUIMICOS = "PRODUTOS QUIMICOS", "Produtos Químicos"
        TINTAS_ACESSORIOS = "TINTAS / ACESSORIOS", "Tintas / Acessórios"
        SOLDAS_GASES = "SOLDAS E GASES", "Soldas e Gases"
        PLASTICOS_SIMILARES = "PLASTICOS E SIMILARES", "Plásticos e Similares"
        MATERIAIS_ELETRICOS = "MATERIAIS ELETRICOS", "Materiais Elétricos"
        CABOS_ELETRICOS = "CABOS ELETRICOS", "Cabos Elétricos"
        METAIS_ACOS = "METAIS E ACOS", "Metais e Aços"
        EMBALAGENS_GERAL = "EMBALAGENS EM GERAL", "Embalagens em Geral"
        OUTROS = "OUTROS", "Outros"

    TIPO_FIXO = None  # Sobrescrito pelas subclasses

    codigo_material = models.CharField(
        "Código interno / Sankhya",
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
    grupo_sankhya = models.CharField(
        "Grupo Sankhya",
        max_length=60,
        choices=GrupoSankhya.choices,
        blank=True,
        db_index=True,
    )
    codigo_fornecedor = models.CharField(
        "Ref. do fornecedor",
        max_length=150,
        blank=True,
    )
    nome = models.CharField("Nome", max_length=150)
    tipo_material = models.CharField(
        "Família / Tipo",
        max_length=30,
        choices=TipoMaterial.choices,
        db_index=True,
    )
    descricao = models.TextField("Descrição técnica", blank=True)
    fornecedor = models.ForeignKey(
        Fornecedor,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="materiais_v2",
        verbose_name="Fornecedor",
    )
    prioridade = models.PositiveSmallIntegerField(
        "Prioridade",
        default=1,
        help_text="1 = Preferencial",
    )
    preco = models.DecimalField(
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
    data_atualizacao_preco = models.DateField(
        "Data da cotação",
        null=True,
        blank=True,
    )
    ativo = models.BooleanField("Ativo", default=True)
    data_registro = models.DateTimeField("Data de registro", auto_now_add=True)
    data_atualizacao = models.DateTimeField("Última atualização", auto_now=True)

    class Meta:
        verbose_name = "Material"
        verbose_name_plural = "Materiais"
        ordering = ("tipo_material", "prioridade", "nome")
        indexes = [
            models.Index(fields=["codigo_material"]),
            models.Index(fields=["nome"]),
            models.Index(fields=["ativo"]),
        ]

    def __str__(self):
        prefixo = f"[{self.codigo_material}] " if self.codigo_material else ""
        sufixo = f" ({self.fornecedor})" if self.fornecedor else ""
        return f"{prefixo}{self.nome}{sufixo}"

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
        if self.codigo_material is not None:
            self.codigo_material = self.codigo_material.strip().upper() or None
        if self.ncm:
            self.ncm = self.ncm.strip()
        super().save(*args, **kwargs)

    @property
    def instancia_especifica(self):
        """Retorna o objeto da subclasse filha correspondente."""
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
        }
        relacao = mapa_relacoes.get(self.tipo_material)
        if relacao and hasattr(self, relacao):
            return getattr(self, relacao)
        return self


class Condutor(Material):
    TIPO_FIXO = Material.TipoMaterial.CONDUTOR

    class MaterialCondutor(models.TextChoices):
        COBRE = "cobre", "Cobre Eletrolítico"
        ALUMINIO = "aluminio", "Alumínio"

    class Forma(models.TextChoices):
        RETANGULAR = "retangular", "Retangular"
        QUADRADO = "quadrado", "Quadrado"
        REDONDO = "redondo", "Redondo"
        ROEBEL = "roebel", "Barra Transposta (Roebel)"

    class CategoriaIsolacao(models.TextChoices):
        NU = "nu", "Nu (Sem isolação)"
        ESMALTADO = "esmaltado", "Esmaltado"
        ESMALTADO_VIDRO = "esmaltado_vidro", "Esmalte + Fibra de Vidro"
        FIBRA_VIDRO = "fibra_vidro", "Fibra de Vidro (Daglas / Poliglas / Coralglas)"
        FILME_POLIIMIDA = "poliimida", "Filme Poliimida (Kapton)"
        POLIIMIDA_ARAMIDA = "poliimida_aramida", "Poliimida + Aramida (Kapton + Nomex)"
        MICA = "mica", "Fita de Mica"
        PAPEL_ARAMIDA = "aramida", "Papel Aramida (Nomex)"

    material_condutor = models.CharField(
        "Metal base",
        max_length=20,
        choices=MaterialCondutor.choices,
        default=MaterialCondutor.COBRE,
        db_index=True,
    )
    forma = models.CharField(
        "Forma",
        max_length=20,
        choices=Forma.choices,
        default=Forma.RETANGULAR,
        db_index=True,
    )
    categoria_isolacao = models.CharField(
        "Categoria de isolação",
        max_length=25,
        choices=CategoriaIsolacao.choices,
        default=CategoriaIsolacao.FIBRA_VIDRO,
        db_index=True,
    )
    tipo_isolacao = models.CharField(
        "Especificação da isolação",
        max_length=100,
        blank=True,
        help_text="Ex.: Coralglas, Coraltherm HG, Poliglas ER1, Grau 2",
    )
    largura_mm = models.DecimalField(
        "Largura cobre nu (mm)",
        max_digits=8,
        decimal_places=3,
        null=True,
        blank=True,
    )
    altura_mm = models.DecimalField(
        "Altura cobre nu (mm)",
        max_digits=8,
        decimal_places=3,
        null=True,
        blank=True,
    )
    lado_mm = models.DecimalField(
        "Lado cobre nu (mm)",
        max_digits=8,
        decimal_places=3,
        null=True,
        blank=True,
    )
    diametro_mm = models.DecimalField(
        "Diâmetro cobre nu (mm)",
        max_digits=8,
        decimal_places=3,
        null=True,
        blank=True,
    )
    largura_isolacao_mm = models.DecimalField(
        "Largura com isolação (mm)",
        max_digits=8,
        decimal_places=3,
        null=True,
        blank=True,
    )
    altura_isolacao_mm = models.DecimalField(
        "Altura com isolação (mm)",
        max_digits=8,
        decimal_places=3,
        null=True,
        blank=True,
    )
    lado_isolacao_mm = models.DecimalField(
        "Lado com isolação (mm)",
        max_digits=8,
        decimal_places=3,
        null=True,
        blank=True,
    )
    diametro_isolacao_mm = models.DecimalField(
        "Diâmetro com isolação (mm)",
        max_digits=8,
        decimal_places=3,
        null=True,
        blank=True,
    )
    densidade_kg_m3 = models.DecimalField(
        "Densidade (kg/m³)",
        max_digits=10,
        decimal_places=2,
        default=Decimal("8960.00"),
    )
    classe_termica = models.CharField(
        "Classe térmica",
        max_length=20,
        choices=ClasseTermica.choices,
        blank=True,
        db_index=True,
    )

    class Meta:
        verbose_name = "Condutor"
        verbose_name_plural = "Condutores"

    def clean(self):
        super().clean()
        if self.forma == self.Forma.REDONDO:
            self.largura_mm = None
            self.altura_mm = None
            self.largura_isolacao_mm = None
            self.altura_isolacao_mm = None
            self.lado_mm = None
            self.lado_isolacao_mm = None
        elif self.forma == self.Forma.QUADRADO:
            self.largura_mm = None
            self.altura_mm = None
            self.largura_isolacao_mm = None
            self.altura_isolacao_mm = None
            self.diametro_mm = None
            self.diametro_isolacao_mm = None
        else:
            self.diametro_mm = None
            self.diametro_isolacao_mm = None
            self.lado_mm = None
            self.lado_isolacao_mm = None


class Isolacao(MultiFinalidadesMixin, Material):
    TIPO_FIXO = Material.TipoMaterial.ISOLACAO

    class Categoria(models.TextChoices):
        FITA_MICA = "fita_mica", "Fita / Rolo de Mica"
        FOLHA_MANTA_MICA = "folha_mica", "Folha / Manta de Mica"
        PAPEL_FILME = "papel_filme", "Papel / Filme Isolante (Nomex, Poliéster, Poliimida, DMD/NMN)"
        TECIDO_MANTA = "tecido_manta", "Tecido / Falso Tecido / Manta Flexível"
        PELICULA_ANTIADERENTE = "pelicula_antiaderente", "Película / Manta Antiaderente (PTFE / Teflon / Armalon)"
        PLACA_LAMINADO = "placa_laminado", "Placa / Laminado Rígido (TVE G11, HGW, Matex, Delpormat)"

    class Aplicacao(models.TextChoices):
        PRINCIPAL = "principal", "Isolação Principal"
        PANQUECA = "panqueca", "Isolação de Panqueca / Entre Espiras"
        CONDUTORES = "condutores", "Isolação de Condutores / Transposição"
        RANHURA = "ranhura", "Forração de Ranhura / Separação de Fase"
        CABECEIRA = "cabeceira", "Isolação / Conformação de Cabeceira"
        BLINDAGEM = "blindagem", "Blindagem / Camada Condutiva ou Semicondutiva"
        DESMOLDE = "desmolde", "Separação / Antiaderente (PTFE / Armalon)"
        ESTRUTURAL = "estrutural", "Chapa Estrutural (Calços / Cunhas / Separadores)"

    FINALIDADES_CHOICES = Aplicacao

    class Substrato(models.TextChoices):
        VIDRO = "vidro", "Mica / Filme de Vidro"
        POLIESTER = "poliester", "Mica / Filme de Poliéster"
        ARAMIDA = "aramida", "Papel Aramida (Nomex)"
        PREPREG_NOMEX = "prepreg_nomex", "Nomex Impregnado (Prepreg)"
        POLIIMIDA = "poliimida", "Filme Poliimida (Kapton)"
        PTFE = "ptfe", "PTFE Puro (Teflon)"
        ARMALON = "armalon", "Armalon (Fibra de Vidro c/ PTFE)"
        DMD_NMN = "dmd_nmn", "Laminado Composto (DMD / NMN)"
        FIBRA_VIDRO_EPOXI = "fibra_vidro_epoxi", "Fibra de Vidro + Epóxi/Poliéster (TVE / HGW / Matex)"
        CARBONO_CONDUTIVO = "carbono_condutivo", "Falso Tecido Condutivo / Carbono"
        OUTRO = "outro", "Outro"

    class TipoAdesivo(models.TextChoices):
        SEM_ADESIVO = "sem_adesivo", "Sem Adesivo"
        SILICONE = "silicone", "Adesivo de Silicone"
        ACRILICO = "acrilico", "Adesivo Acrílico"
        EPOXI = "epoxi", "Adesivo Epóxi / Termofixo"

    categoria = models.CharField(
        "Categoria física",
        max_length=30,
        choices=Categoria.choices,
        default=Categoria.FITA_MICA,
        db_index=True,
    )
    aplicacao = models.CharField(
        "Aplicação principal",
        max_length=25,
        choices=Aplicacao.choices,
        default=Aplicacao.PRINCIPAL,
        blank=True,
        db_index=True,
    )
    substrato = models.CharField(
        "Substrato / Composição",
        max_length=25,
        choices=Substrato.choices,
        blank=True,
        db_index=True,
    )
    adesivado = models.BooleanField(
        "Adesivado?",
        default=False,
        db_index=True,
    )
    tipo_adesivo = models.CharField(
        "Tipo de adesivo",
        max_length=20,
        choices=TipoAdesivo.choices,
        default=TipoAdesivo.SEM_ADESIVO,
        db_index=True,
    )
    espessura_mm = models.DecimalField(
        "Espessura (mm)",
        max_digits=8,
        decimal_places=3,
        null=True,
        blank=True,
        db_index=True,
    )
    largura_mm = models.DecimalField(
        "Largura (mm)",
        max_digits=8,
        decimal_places=2,
        null=True,
        blank=True,
        db_index=True,
    )
    comprimento_rolo_m = models.DecimalField(
        "Comprimento do rolo / chapa (m)",
        max_digits=8,
        decimal_places=2,
        null=True,
        blank=True,
    )
    tensao_maxima_kv = models.DecimalField(
        "Tensão nominal máx. (kV)",
        max_digits=6,
        decimal_places=2,
        null=True,
        blank=True,
    )
    classe_termica = models.CharField(
        "Classe térmica",
        max_length=20,
        choices=ClasseTermica.choices,
        blank=True,
        db_index=True,
    )

    def clean(self):
        super().clean()
        if not self.adesivado:
            self.tipo_adesivo = self.TipoAdesivo.SEM_ADESIVO
        elif self.tipo_adesivo == self.TipoAdesivo.SEM_ADESIVO:
            self.adesivado = False
        if self.finalidades:
            self.aplicacao = self.finalidades[0]

    def save(self, *args, **kwargs):
        if self.finalidades:
            self.aplicacao = self.finalidades[0]
        elif not self.aplicacao:
            self.aplicacao = self.Aplicacao.PRINCIPAL
        super().save(*args, **kwargs)

    class Meta:
        verbose_name = "Isolação / Manta"
        verbose_name_plural = "Isolações e Mantas"


class Fita(MultiFinalidadesMixin, Material):
    TIPO_FIXO = Material.TipoMaterial.FITA

    class Categoria(models.TextChoices):
        FITA_ISOLANTE = "fita_isolante", "Fita Isolante / Elétrica"
        FITA_MICA = "fita_mica", "Fita de Mica"
        FITA_CONDUTIVA = "fita_condutiva", "Fita Condutiva / Semicondutiva"
        FITA_CONTRATIL = "fita_contratil", "Fita Termorretrátil / Sacrifício"
        FITA_TEFLON = "fita_teflon", "Fita Antiaderente (PTFE / Armalon / Crossflon)"
        CADARCO = "cadarco", "Cadarço / Fita Trançada"

    class Finalidade(models.TextChoices):
        PREPREG = "prepreg", "Isolação Principal (Prepreg)"
        VPI = "vpi", "Isolação Principal (VPI / Rica em Resina)"
        CABECEIRA = "cabeceira", "Isolação / Bandagem de Cabeceira"
        ESPIRAS = "espiras", "Isolação Entre Espiras / Condutores"
        CONDUTIVA = "condutiva", "Blindagem Condutiva (Parte Reta)"
        SEMICONDUTIVA = "semicondutiva", "Controle de Campo / Semicondutiva"
        SACRIFICIO = "sacrificio", "Sacrifício / Contração / Moldagem"
        ACABAMENTO = "acabamento", "Acabamento / Proteção Mecânica"
        CADARCO = "cadarco", "Amarração Estrutural (Cabeceira / Anéis)"
        ANTIADERENTE = "antiaderente", "Antiaderente / Desmolde"

    FINALIDADES_CHOICES = Finalidade

    class SubstratoFita(models.TextChoices):
        FIBRA_VIDRO = "fibra_vidro", "Fibra de Vidro"
        POLIESTER = "poliester", "Poliéster (Mylar / Dacron)"
        POLIESTER_VIDRO = "poliester_vidro", "Poliéster-Vidro (Termorretrátil)"
        MICA = "mica", "Mica"
        POLIIMIDA = "poliimida", "Poliimida (Kapton)"
        ARAMIDA = "aramida", "Papel Aramida (Nomex)"
        PTFE = "ptfe", "PTFE / Fluorpolímero (Crossflon / Teflon)"
        ARMALON = "armalon", "Armalon (Fibra de Vidro c/ PTFE)"
        AUTOFUSAO = "autofusao", "Borracha Autofusão (EPR)"
        ALGODAO = "algodao", "Algodão"
        CARBONO_SEMI = "carbono_semi", "Tela / Não-tecido Semicondutivo"
        METALICA = "metalica", "Metálica (Cobre / Alumínio)"
        OUTRO = "outro", "Outro"

    class TipoAdesivo(models.TextChoices):
        SEM_ADESIVO = "sem_adesivo", "Sem Adesivo"
        SILICONE = "silicone", "Adesivo de Silicone"
        ACRILICO = "acrilico", "Adesivo Acrílico"
        BORRACHA = "borracha", "Adesivo de Borracha Termofixa"
        EPOXI = "epoxi", "Adesivo Epóxi"

    categoria = models.CharField(
        "Categoria física",
        max_length=25,
        choices=Categoria.choices,
        default=Categoria.FITA_ISOLANTE,
        db_index=True,
    )
    finalidade = models.CharField(
        "Finalidade / Propriedade",
        max_length=20,
        choices=Finalidade.choices,
        blank=True,
        default="",
        db_index=True,
    )
    substrato = models.CharField(
        "Substrato / Material base",
        max_length=25,
        choices=SubstratoFita.choices,
        default=SubstratoFita.FIBRA_VIDRO,
        db_index=True,
    )
    adesivada = models.BooleanField(
        "Adesivada?",
        default=False,
        db_index=True,
    )
    tipo_adesivo = models.CharField(
        "Tipo de adesivo",
        max_length=20,
        choices=TipoAdesivo.choices,
        default=TipoAdesivo.SEM_ADESIVO,
        db_index=True,
    )
    espessura_mm = models.DecimalField(
        "Espessura (mm)",
        max_digits=8,
        decimal_places=3,
        null=True,
        blank=True,
        db_index=True,
    )
    largura_mm = models.DecimalField(
        "Largura (mm)",
        max_digits=8,
        decimal_places=2,
        null=True,
        blank=True,
        db_index=True,
    )
    comprimento_rolo_m = models.DecimalField(
        "Comprimento do rolo (m)",
        max_digits=8,
        decimal_places=2,
        null=True,
        blank=True,
    )
    material_base = models.CharField(
        "Detalhe do material base",
        max_length=100,
        blank=True,
        help_text="Especificação complementar do fabricante",
    )
    classe_termica = models.CharField(
        "Classe térmica",
        max_length=20,
        choices=ClasseTermica.choices,
        blank=True,
        db_index=True,
    )

    def clean(self):
        super().clean()
        if not self.adesivada:
            self.tipo_adesivo = self.TipoAdesivo.SEM_ADESIVO
        elif self.tipo_adesivo == self.TipoAdesivo.SEM_ADESIVO:
            self.adesivada = False
        if self.finalidades:
            self.finalidade = self.finalidades[0]

    def save(self, *args, **kwargs):
        if self.finalidades:
            self.finalidade = self.finalidades[0]
        super().save(*args, **kwargs)

    class Meta:
        verbose_name = "Fita / Cadarço"
        verbose_name_plural = "Fitas e Cadarços"


class Termorretratil(Material):
    TIPO_FIXO = Material.TipoMaterial.TERMORRETRATIL

    class MaterialPolimero(models.TextChoices):
        POLIOLEFINA = "poliolefina", "Poliolefina Reticulada"
        POLIOLEFINA_ADESIVA = "poliolefina_adesiva", "Poliolefina Parede Dupla (c/ Adesivo)"
        PTFE_TEFLON = "ptfe", "PTFE (Teflon)"
        VITON_FLUOR = "viton", "Fluorelastômero (Viton)"
        KYNAR_PVDF = "pvdf", "PVDF (Kynar)"
        SILICONE = "silicone", "Borracha de Silicone"

    class RazaoContracao(models.TextChoices):
        R_2_1 = "2:1", "2:1"
        R_3_1 = "3:1", "3:1"
        R_4_1 = "4:1", "4:1"
        R_6_1 = "6:1", "6:1"

    class PropriedadeEletrica(models.TextChoices):
        ISOLANTE = "isolante", "Isolante"
        SEMICONDUTIVO = "semicondutivo", "Semicondutivo / Controle de Campo"
        CONDUTIVO = "condutivo", "Condutivo / Blindagem"

    propriedade_eletrica = models.CharField(
        "Propriedade elétrica",
        max_length=20,
        choices=PropriedadeEletrica.choices,
        default=PropriedadeEletrica.ISOLANTE,
        db_index=True,
    )
    material_polimero = models.CharField(
        "Material base",
        max_length=25,
        choices=MaterialPolimero.choices,
        default=MaterialPolimero.POLIOLEFINA,
        db_index=True,
    )
    parede_dupla_adesiva = models.BooleanField(
        "Parede dupla com adesivo interno?",
        default=False,
        db_index=True,
    )
    razao_contracao = models.CharField(
        "Razão de contração",
        max_length=10,
        choices=RazaoContracao.choices,
        default=RazaoContracao.R_2_1,
        db_index=True,
    )
    diametro_fornecido_mm = models.DecimalField(
        "Ø interno fornecido / expandido (mm)",
        max_digits=8,
        decimal_places=2,
        db_index=True,
    )
    diametro_contraido_mm = models.DecimalField(
        "Ø interno após contração máx. (mm)",
        max_digits=8,
        decimal_places=2,
        null=True,
        blank=True,
        db_index=True,
    )
    espessura_parede_contraida_mm = models.DecimalField(
        "Espessura de parede contraída (mm)",
        max_digits=6,
        decimal_places=3,
        null=True,
        blank=True,
    )
    temperatura_contracao_c = models.PositiveIntegerField(
        "Temperatura mín. de contração (°C)",
        null=True,
        blank=True,
    )
    tensao_isolacao_kv = models.DecimalField(
        "Classe de tensão (kV)",
        max_digits=6,
        decimal_places=2,
        null=True,
        blank=True,
    )
    cor = models.CharField(
        "Cor",
        max_length=30,
        blank=True,
        db_index=True,
    )
    classe_termica = models.CharField(
        "Classe térmica",
        max_length=20,
        choices=ClasseTermica.choices,
        blank=True,
        db_index=True,
    )

    class Meta:
        verbose_name = "Termorretrátil"
        verbose_name_plural = "Termorretráteis"


class ResinaVerniz(MultiFinalidadesMixin, Material):
    TIPO_FIXO = Material.TipoMaterial.RESINA_VERNIZ

    class CategoriaQuimica(models.TextChoices):
        RESINA = "resina", "Resina"
        VERNIZ = "verniz", "Verniz"
        TINTA = "tinta", "Tinta / Esmalte"
        MASSA = "massa", "Massa / Pasta"
        ENDURECEDOR_CATALISADOR = "catalisador", "Endurecedor / Catalisador"
        DILUENTE_SOLVENTE = "diluente", "Diluente / Solvente"
        CARGA_ADITIVO = "aditivo", "Carga Mineral / Desmoldante / Aditivo"

    class Finalidade(models.TextChoices):
        IMPREGNACAO = "impregnacao", "Isolante / Impregnação (VPI / Gotejamento)"
        CONSOLIDACAO = "consolidacao", "Consolidação de Condutores / Barras"
        ACABAMENTO = "acabamento", "Acabamento Protetivo (Bobinas / Estator)"
        CONDUTIVO = "condutivo", "Blindagem Condutiva (Massa / Tinta / Verniz)"
        SEMICONDUTIVO = "semicondutivo", "Controle de Campo / Semicondutivo"
        ENCHIMENTO = "enchimento", "Enchimento / Nivelamento Isolante"
        ADESIVO = "adesivo", "Colagem / Adesivação / Vedação"
        CATALISE = "catalise", "Catálise / Cura (Endurecedor)"
        DILUICAO = "diluicao", "Diluição / Limpeza / Desmolde"

    class SistemaComponentes(models.TextChoices):
        MONOCOMPONENTE = "monocomponente", "Monocomponente (Pronto para uso)"
        BICOMPONENTE = "bicomponente", "Bicomponente (Base + Catalisador/Endurecedor)"
        MULTICOMPONENTE = "multicomponente", "Multicomponente (3 ou mais partes)"
        PARTE_SISTEMA = "parte_sistema", "Componente Individual (Parte A, B ou Diluente)"

    class BaseQuimica(models.TextChoices):
        EPOXI = "epoxi", "Epóxi"
        POLIESTER = "poliester", "Poliéster / Poliéster-Imida"
        ESTER_VINILICA = "ester_vinilica", "Éster Vinílica"
        SILICONE = "silicone", "Silicone"
        POLIURETANO = "poliuretano", "Poliuretano"
        ALQUIDICA = "alquidica", "Alquídica / Fenólica / Sintética"
        CARBONO_GRAFITE = "carbono_grafite", "Base Carbono / Grafite / Metálica"
        SILICA_SOLVENTE = "silica_solvente", "Sílica / Mineral / Solvente Orgânico"
        OUTRA = "outra", "Outra"

    class ModoCura(models.TextChoices):
        ESTUFA = "estufa", "Cura em Estufa (Térmica)"
        AMBIENTE = "ambiente", "Secagem ao Ar / Ambiente"
        QUIMICA = "quimica", "Cura Química (Reação A+B em temperatura ambiente)"
        MISTA = "mista", "Reação Química + Pós-cura em Estufa"

    FINALIDADES_CHOICES = Finalidade

    categoria_quimica = models.CharField(
        "Categoria",
        max_length=25,
        choices=CategoriaQuimica.choices,
        db_index=True,
    )
    sistema_componentes = models.CharField(
        "Sistema de aplicação",
        max_length=20,
        choices=SistemaComponentes.choices,
        default=SistemaComponentes.MONOCOMPONENTE,
        db_index=True,
    )
    requer_mistura = models.BooleanField(
        "Requer mistura de componentes?",
        default=False,
        db_index=True,
        editable=False,
    )
    base_quimica = models.CharField(
        "Base química",
        max_length=25,
        choices=BaseQuimica.choices,
        default=BaseQuimica.EPOXI,
        db_index=True,
    )
    quantidade_embalagem = models.DecimalField(
        "Peso por embalagem (kg)",
        max_digits=8,
        decimal_places=3,
        null=True,
        blank=True,
        help_text="Informe o peso da embalagem em quilogramas. Ex.: 5 para uma lata/galão de 5 kg (usado no cálculo de embalagens).",
    )
    modo_cura = models.CharField(
        "Método de cura / secagem",
        max_length=20,
        choices=ModoCura.choices,
        default=ModoCura.ESTUFA,
        db_index=True,
    )
    cor = models.CharField(
        "Cor (ex.: Vermelho Óxido, Cinza, Preto)",
        max_length=50,
        blank=True,
        db_index=True,
    )
    rendimento_kg_m = models.DecimalField(
        "Rendimento linear (kg/m)",
        max_digits=10,
        decimal_places=5,
        null=True,
        blank=True,
    )
    rendimento_kg_m2 = models.DecimalField(
        "Rendimento superficial (kg/m²)",
        max_digits=10,
        decimal_places=5,
        null=True,
        blank=True,
    )
    densidade_kg_m3 = models.DecimalField(
        "Densidade (kg/m³)",
        max_digits=10,
        decimal_places=2,
        null=True,
        blank=True,
    )
    proporcao_mistura = models.CharField(
        "Proporção de mistura (resumo)",
        max_length=100,
        blank=True,
        help_text="Ex.: 100:40 em peso (Parte A : Parte B)",
    )
    pot_life_min = models.PositiveIntegerField(
        "Pot-Life / Vida útil da mistura (min)",
        null=True,
        blank=True,
    )
    temperatura_cura_c = models.PositiveIntegerField(
        "Temperatura de cura / secagem (°C)",
        null=True,
        blank=True,
    )
    tempo_cura_min = models.PositiveIntegerField(
        "Tempo de cura / secagem (min)",
        null=True,
        blank=True,
    )
    resistividade_eletrica = models.CharField(
        "Resistividade elétrica (Ω·cm ou Ω/sq)",
        max_length=60,
        blank=True,
        help_text="Determinante para tintas semicondutivas e massas condutivas",
    )
    classe_termica = models.CharField(
        "Classe térmica",
        max_length=20,
        choices=ClasseTermica.choices,
        blank=True,
        db_index=True,
    )

    def save(self, *args, **kwargs):
        self.requer_mistura = self.sistema_componentes in (
            self.SistemaComponentes.BICOMPONENTE,
            self.SistemaComponentes.MULTICOMPONENTE,
        )
        super().save(*args, **kwargs)

    class Meta:
        verbose_name = "Resina / Verniz / Tinta / Massa"
        verbose_name_plural = "Resinas, Vernizes, Tintas e Massas"


class ComponenteMistura(models.Model):
    """
    Define os componentes e suas proporções quando uma Resina/Verniz/Tinta/Massa
    exige mistura (ex.: 100 partes de Base + 40 partes de Catalisador).
    """
    class PapelComponente(models.TextChoices):
        BASE_A = "base_a", "Componente A (Base / Resina)"
        ENDURECEDOR_B = "endurecedor_b", "Componente B (Endurecedor / Catalisador)"
        ACELERADOR_C = "acelerador_c", "Componente C (Acelerador / Aditivo)"
        DILUENTE = "diluente", "Diluente / Solvente"

    class TipoProporcao(models.TextChoices):
        PESO = "peso", "Partes em Peso (g / kg)"
        VOLUME = "volume", "Partes em Volume (ml / L)"

    sistema = models.ForeignKey(
        ResinaVerniz,
        on_delete=models.CASCADE,
        related_name="componentes_mistura",
        verbose_name="Sistema / Produto Final",
    )
    componente = models.ForeignKey(
        ResinaVerniz,
        on_delete=models.PROTECT,
        related_name="usado_em_sistemas",
        verbose_name="Material Componente",
    )
    papel = models.CharField(
        "Função na mistura",
        max_length=20,
        choices=PapelComponente.choices,
        default=PapelComponente.BASE_A,
    )
    proporcao = models.DecimalField(
        "Proporção (partes)",
        max_digits=8,
        decimal_places=3,
        help_text="Ex.: 100 para Base e 40 para Catalisador",
    )
    tipo_proporcao = models.CharField(
        "Base da proporção",
        max_length=10,
        choices=TipoProporcao.choices,
        default=TipoProporcao.PESO,
    )

    class Meta:
        verbose_name = "Componente da Mistura"
        verbose_name_plural = "Componentes da Mistura"
        unique_together = ("sistema", "componente", "papel")

    def __str__(self):
        return f"{self.sistema.nome} -> {self.get_papel_display()}: {self.componente.nome} ({self.proporcao})"


class MaterialSolda(Material):
    TIPO_FIXO = Material.TipoMaterial.SOLDA

    class FamiliaLiga(models.TextChoices):
        SILFOS_CU_P = "silfos_cu_p", "Silfoscoper Cobre-Fósforo (Cu-P / BCuP-2)"
        SILFOS_AG = "silfos_ag", "Silfoscoper Prata-Cobre-Fósforo (Ag-Cu-P / BCuP-3 a 5)"
        PRATA_BAG = "prata_bag", "Liga de Prata (Ag-Cu-Zn / BAg)"
        LATAO_BRONZE = "latao", "Solda Amarela / Latão / Bronze"
        ESTANHO = "estanho", "Solda Branda (Sn-Ag / Sn-Pb)"
        OUTRA = "outra", "Outra Liga"

    class FormatoVareta(models.TextChoices):
        VARETA_CHATA = "vareta_chata", "Vareta Chata / Retangular"
        VARETA_REDONDA = "vareta_redonda", "Vareta Redonda"
        FITA_LAMINA = "fita_lamina", "Fita / Lâmina de Brasagem"
        FIO_ROLO = "fio_rolo", "Fio em Rolo"
        FLUXO_PASTA = "fluxo_pasta", "Fluxo / Pasta de Brasagem"

    familia_liga = models.CharField(
        "Família da liga",
        max_length=25,
        choices=FamiliaLiga.choices,
        default=FamiliaLiga.SILFOS_AG,
        db_index=True,
    )
    norma_aws = models.CharField(
        "Classificação AWS / DIN",
        max_length=40,
        blank=True,
        db_index=True,
        help_text="Ex.: BCuP-5 (15% Ag), BCuP-3 (5% Ag), BCuP-2 (0% Ag)",
    )
    formato = models.CharField(
        "Formato",
        max_length=20,
        choices=FormatoVareta.choices,
        default=FormatoVareta.VARETA_CHATA,
        db_index=True,
    )
    teor_prata_pct = models.DecimalField(
        "Teor de Prata - Ag (%)",
        max_digits=5,
        decimal_places=2,
        default=Decimal("0.00"),
        db_index=True,
    )
    teor_fosforo_pct = models.DecimalField(
        "Teor de Fósforo - P (%)",
        max_digits=5,
        decimal_places=2,
        default=Decimal("0.00"),
    )
    teor_cobre_pct = models.DecimalField(
        "Teor de Cobre - Cu (%)",
        max_digits=5,
        decimal_places=2,
        default=Decimal("0.00"),
    )
    temperatura_solidus_c = models.PositiveIntegerField(
        "Temperatura Solidus (°C)",
        null=True,
        blank=True,
    )
    temperatura_liquidus_c = models.PositiveIntegerField(
        "Temperatura Liquidus (°C)",
        null=True,
        blank=True,
    )
    temperatura_trabalho_c = models.PositiveIntegerField(
        "Temperatura de trabalho (°C)",
        null=True,
        blank=True,
        db_index=True,
    )
    requer_fluxo = models.BooleanField(
        "Requer fluxo externo?",
        default=False,
        db_index=True,
        help_text="Cu-Cu com Silfoscoper é autofluxante; Cu-Latão exige fluxo",
    )
    fluxo_recomendado = models.CharField(
        "Fluxo recomendado",
        max_length=100,
        blank=True,
    )
    espessura_mm = models.DecimalField(
        "Espessura / Diâmetro (mm)",
        max_digits=6,
        decimal_places=2,
        null=True,
        blank=True,
    )
    largura_mm = models.DecimalField(
        "Largura vareta chata (mm)",
        max_digits=6,
        decimal_places=2,
        null=True,
        blank=True,
    )
    comprimento_mm = models.DecimalField(
        "Comprimento vareta (mm)",
        max_digits=7,
        decimal_places=2,
        null=True,
        blank=True,
    )

    class Meta:
        verbose_name = "Vareta de Solda / Brasagem"
        verbose_name_plural = "Varetas de Solda e Brasagem"


class CordaoPavio(Material):
    TIPO_FIXO = Material.TipoMaterial.CORDAO_PAVIO

    class TipoCordao(models.TextChoices):
        PAVIO = "pavio", "Pavio Central"
        CAMISA = "camisa", "Camisa / Espaguete Trançado"
        ARO = "aro", "Cordão para Aro de Amarração"
        BARBANTE_ROVING = "barbante_roving", "Barbante / Roving / Fio de Amarração"

    class PropriedadeEletrica(models.TextChoices):
        ISOLANTE = "isolante", "Isolante"
        SEMICONDUTIVO = "semicondutivo", "Semicondutivo"
        CONDUTIVO = "condutivo", "Condutivo"

    tipo = models.CharField(
        "Tipo",
        max_length=20,
        choices=TipoCordao.choices,
        db_index=True,
    )
    propriedade_eletrica = models.CharField(
        "Propriedade elétrica",
        max_length=20,
        choices=PropriedadeEletrica.choices,
        default=PropriedadeEletrica.ISOLANTE,
        db_index=True,
    )
    material_base = models.CharField(
        "Material base",
        max_length=100,
        default="Fibra de vidro",
        db_index=True,
    )
    impregnado = models.BooleanField(
        "Pré-impregnado / Resinável?",
        default=False,
        db_index=True,
    )
    diametro_mm = models.DecimalField(
        "Diâmetro (mm)",
        max_digits=8,
        decimal_places=2,
        null=True,
        blank=True,
        db_index=True,
    )
    comprimento_rolo_m = models.DecimalField(
        "Comprimento do rolo (m)",
        max_digits=8,
        decimal_places=2,
        null=True,
        blank=True,
    )
    classe_termica = models.CharField(
        "Classe térmica",
        max_length=20,
        choices=ClasseTermica.choices,
        blank=True,
        db_index=True,
    )

    class Meta:
        verbose_name = "Pavio / Camisa / Aro"
        verbose_name_plural = "Pavios, Camisas e Aros"


class Calco(Material):
    TIPO_FIXO = Material.TipoMaterial.CALCO

    class TipoCalco(models.TextChoices):
        RADIAL = "radial", "Calço Radial"
        TANGENCIAL = "tangencial", "Calço Tangencial"
        AXIAL = "axial", "Calço Axial / Espaçador"
        SEPARADOR = "separador", "Calço Separador / Colarinho"
        AMARRACAO = "amarracao", "Calço de Amarração"
        FELTRO = "feltro", "Feltro / Manta Compressível"

    class PropriedadeEletrica(models.TextChoices):
        ISOLANTE = "isolante", "Isolante"
        SEMICONDUTIVO = "semicondutivo", "Semicondutivo"
        CONDUTIVO = "condutivo", "Condutivo"

    tipo_calco = models.CharField(
        "Tipo de calço",
        max_length=20,
        choices=TipoCalco.choices,
        default=TipoCalco.RADIAL,
        db_index=True,
    )
    propriedade_eletrica = models.CharField(
        "Propriedade elétrica",
        max_length=20,
        choices=PropriedadeEletrica.choices,
        default=PropriedadeEletrica.ISOLANTE,
        db_index=True,
    )
    material_base = models.CharField(
        "Material base",
        max_length=100,
        blank=True,
        db_index=True,
    )
    compressivel = models.BooleanField(
        "Compressível / Conformável?",
        default=False,
        db_index=True,
    )
    espessura_mm = models.DecimalField(
        "Espessura (mm)",
        max_digits=8,
        decimal_places=2,
        null=True,
        blank=True,
        db_index=True,
    )
    largura_mm = models.DecimalField(
        "Largura (mm)",
        max_digits=8,
        decimal_places=2,
        null=True,
        blank=True,
    )
    comprimento_mm = models.DecimalField(
        "Comprimento (mm)",
        max_digits=8,
        decimal_places=2,
        null=True,
        blank=True,
    )
    classe_termica = models.CharField(
        "Classe térmica",
        max_length=20,
        choices=ClasseTermica.choices,
        blank=True,
        db_index=True,
    )

    class Meta:
        verbose_name = "Calço"
        verbose_name_plural = "Calços"


class Cunha(Material):
    TIPO_FIXO = Material.TipoMaterial.CUNHA

    class TipoCunha(models.TextChoices):
        ISOLANTE = "isolante", "Cunha Isolante (TVE / Laminado)"
        MAGNETICA = "magnetica", "Cunha Magnética"
        SUBCUNHA = "subcunha", "Subcunha / Calço de Cunha"
        ONDULADA = "ondulada", "Mola / Cunha Ondulada"
        ONDULADA_SEMI = "ondulada_semi", "Mola / Cunha Ondulada Semicondutiva"

    tipo_cunha = models.CharField(
        "Tipo de cunha",
        max_length=20,
        choices=TipoCunha.choices,
        default=TipoCunha.ISOLANTE,
        db_index=True,
    )
    material_base = models.CharField(
        "Material base",
        max_length=100,
        blank=True,
        db_index=True,
    )
    espessura_mm = models.DecimalField(
        "Espessura (mm)",
        max_digits=8,
        decimal_places=2,
        null=True,
        blank=True,
        db_index=True,
    )
    largura_mm = models.DecimalField(
        "Largura (mm)",
        max_digits=8,
        decimal_places=2,
        null=True,
        blank=True,
        db_index=True,
    )
    comprimento_mm = models.DecimalField(
        "Comprimento (mm)",
        max_digits=8,
        decimal_places=2,
        null=True,
        blank=True,
    )
    desenho_referencia = models.CharField(
        "Desenho de referência",
        max_length=100,
        blank=True,
    )
    classe_termica = models.CharField(
        "Classe térmica",
        max_length=20,
        choices=ClasseTermica.choices,
        blank=True,
        db_index=True,
    )

    class Meta:
        verbose_name = "Cunha"
        verbose_name_plural = "Cunhas"


class SensorTemperatura(Material):
    TIPO_FIXO = Material.TipoMaterial.SENSOR

    class TipoSensor(models.TextChoices):
        PT100 = "PT100", "PT100"
        PT1000 = "PT1000", "PT1000"
        TERMOPAR = "termopar", "Termopar"
        NTC = "NTC", "NTC / PTC"

    class ConfiguracaoElemento(models.TextChoices):
        SIMPLES = "simples", "Simples (1 Elemento)"
        DUPLO = "duplo", "Duplo (2 Elementos)"

    tipo_sensor = models.CharField(
        "Tipo de sensor",
        max_length=20,
        choices=TipoSensor.choices,
        default=TipoSensor.PT100,
        db_index=True,
    )
    configuracao = models.CharField(
        "Configuração",
        max_length=15,
        choices=ConfiguracaoElemento.choices,
        default=ConfiguracaoElemento.SIMPLES,
        db_index=True,
    )
    numero_fios = models.PositiveSmallIntegerField("Nº de fios", default=3, db_index=True)
    isolacao_cabo = models.CharField(
        "Isolação do cabo (ex.: PTFE, Silicone, Kapton)",
        max_length=60,
        blank=True,
    )
    espessura_mm = models.DecimalField(
        "Espessura (mm)",
        max_digits=8,
        decimal_places=2,
        null=True,
        blank=True,
    )
    largura_mm = models.DecimalField(
        "Largura (mm)",
        max_digits=8,
        decimal_places=2,
        null=True,
        blank=True,
    )
    comprimento_mm = models.DecimalField(
        "Comprimento do elemento (mm)",
        max_digits=8,
        decimal_places=2,
        null=True,
        blank=True,
    )
    comprimento_cabo_m = models.DecimalField(
        "Comprimento do cabo (m)",
        max_digits=8,
        decimal_places=2,
        null=True,
        blank=True,
    )
    classe_termica = models.CharField(
        "Classe térmica",
        max_length=20,
        choices=ClasseTermica.choices,
        blank=True,
        db_index=True,
    )

    class Meta:
        verbose_name = "Sensor de Temperatura"
        verbose_name_plural = "Sensores de Temperatura"


class MaterialAuxiliar(Material):
    TIPO_FIXO = Material.TipoMaterial.AUXILIAR

    class Subtipo(models.TextChoices):
        BARRAMENTO_COBRE = "barramento_cobre", "Barramento / Barra / Chapa de Cobre"
        CORDOALHA_JUMPER = "cordoalha_jumper", "Cordoalha / Cabo Flexível / Jumper"
        TERMINAL_CONECTOR = "terminal_conector", "Terminal / Luva / Conector"
        COMPONENTE_ISOLANTE = "componente_isolante", "Caixa / Isolador / Suporte Isolante"
        CONSUMIVEL_QUIMICO = "consumivel_quimico", "Consumível Químico / Solvente / Carga"
        DISPOSITIVO_MONTAGEM = "dispositivo_montagem", "Ferramental / Dispositivo de Montagem"
        OUTRO = "outro", "Outro"

    subtipo = models.CharField(
        "Classificação",
        max_length=30,
        choices=Subtipo.choices,
        default=Subtipo.OUTRO,
        db_index=True,
    )
    material_base = models.CharField(
        "Material base",
        max_length=100,
        blank=True,
        db_index=True,
    )
    especificacao_dimensional = models.CharField(
        "Especificação / Dimensões",
        max_length=150,
        blank=True,
    )

    class Meta:
        verbose_name = "Material Auxiliar / Conexão"
        verbose_name_plural = "Materiais Auxiliares e Conexões"