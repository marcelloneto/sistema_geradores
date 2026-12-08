from django.db import models

from ..base import ClasseTermica, Material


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
