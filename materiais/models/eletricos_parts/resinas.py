from django.core.exceptions import ValidationError
from django.db import models

from ..base import ClasseTermica, Material, MultiFinalidadesMixin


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
    FINALIDADES_GRUPO = "finalidade_resina"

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
        max_length=40,
        default=BaseQuimica.EPOXI,
        db_index=True,
    )

    def get_base_quimica_display(self) -> str:
        from materiais.services.config_service import obter_label_opcao_tecnica

        return obter_label_opcao_tecnica(
            "base_quimica_resina",
            self.base_quimica,
            fallback=list(self.BaseQuimica.choices),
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

    def clean(self):
        super().clean()
        if self.proporcao is None or self.proporcao <= 0:
            raise ValidationError(
                {"proporcao": "Informe uma proporção numérica maior que zero."}
            )
        if self.sistema_id and self.componente_id and self.sistema_id == self.componente_id:
            raise ValidationError(
                {"componente": "Um sistema não pode referenciar a si mesmo como componente da mistura."}
            )
        if self.sistema_id and self.componente_id:
            visitados: set[int] = set()
            fronteira: set[int] = {self.componente_id}
            while fronteira:
                proximos = set(
                    ComponenteMistura.objects.filter(sistema_id__in=fronteira)
                    .exclude(pk=self.pk)
                    .values_list("componente_id", flat=True)
                )
                if self.sistema_id in proximos:
                    raise ValidationError(
                        {"componente": "Vínculo circular detectado na composição da mistura."}
                    )
                visitados |= fronteira
                fronteira = proximos - visitados

    def __str__(self):
        return f"{self.sistema.nome} -> {self.get_papel_display()}: {self.componente.nome} ({self.proporcao})"
