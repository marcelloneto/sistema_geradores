from django.core.exceptions import ValidationError
from django.db import models

from ..base import ClasseTermica, Material, MultiFinalidadesMixin


class TipoFitaIsolante(models.TextChoices):
    PREPREG = "prepreg", "Prepreg"
    MICA_SECA = "mica_seca", "Fita de mica seca"


ROTULO_FITA_NAO_CLASSIFICADA = "Não classificada"
ROTULO_FITA_NAO_APLICAVEL = "Não aplicável"


def eh_fita_isolante_elegivel(material) -> bool:
    """
    Identifica se o material é uma fita de mica destinada à isolação principal
    (parte reta ou cabeceira). Fora desse escopo, `tipo_fita_isolante` é Não aplicável.
    """
    inst = getattr(material, "instancia_especifica", material)
    if isinstance(inst, Isolacao):
        if inst.categoria != Isolacao.Categoria.FITA_MICA:
            return False
        fins = list(getattr(inst, "finalidades", None) or [])
        if fins:
            return any(
                f in (Isolacao.Aplicacao.PRINCIPAL, Isolacao.Aplicacao.CABECEIRA)
                for f in fins
            )
        return (getattr(inst, "aplicacao", "") or "") in (
            Isolacao.Aplicacao.PRINCIPAL,
            Isolacao.Aplicacao.CABECEIRA,
        )
    if isinstance(inst, Fita):
        if inst.categoria != Fita.Categoria.FITA_MICA:
            return False
        if (getattr(inst, "substrato", "") or "") == Fita.SubstratoFita.AUTOFUSAO:
            return False
        fins = list(getattr(inst, "finalidades", None) or [])
        if fins:
            return any(
                f in (Fita.Finalidade.PREPREG, Fita.Finalidade.VPI, Fita.Finalidade.CABECEIRA)
                for f in fins
            )
        return (getattr(inst, "finalidade", "") or "") in (
            Fita.Finalidade.PREPREG,
            Fita.Finalidade.VPI,
            Fita.Finalidade.CABECEIRA,
        )
    return False


def rotulo_tipo_fita_isolante(material) -> str:
    """
    Retorna o rótulo da classificação da fita:
    - Fita de mica para isolação principal com valor -> Prepreg / Fita de mica seca.
    - Fita de mica para isolação principal sem valor -> Não classificada.
    - Demais fitas / materiais fora da isolação principal de mica -> Não aplicável.
    """
    inst = getattr(material, "instancia_especifica", material)
    if not eh_fita_isolante_elegivel(inst):
        return ROTULO_FITA_NAO_APLICAVEL
    valor = getattr(inst, "tipo_fita_isolante", "") or ""
    if valor:
        if hasattr(inst, "get_tipo_fita_isolante_display"):
            return inst.get_tipo_fita_isolante_display()
        return dict(TipoFitaIsolante.choices).get(valor, valor)
    return ROTULO_FITA_NAO_CLASSIFICADA


class Isolacao(MultiFinalidadesMixin, Material):
    TIPO_FIXO = Material.TipoMaterial.ISOLACAO
    TipoFitaIsolante = TipoFitaIsolante

    class Categoria(models.TextChoices):
        FITA_MICA = "fita_mica", "Fita / Rolo de Mica"
        FOLHA_MANTA_MICA = "folha_mica", "Folha / Manta de Mica"
        PAPEL_FILME = "papel_filme", "Papel / Filme Isolante (Nomex, Poliéster, Poliimida, DMD/NMN)"
        TECIDO_MANTA = "tecido_manta", "Tecido / Falso Tecido / Manta Flexível"
        PELICULA_ANTIADERENTE = "pelicula_antiaderente", "Película / Manta Antiaderente (PTFE / Teflon / Armalon)"
        PLACA_LAMINADO = "placa_laminado", "Placa / Laminado Rígido (TVE G11, HGW, Matex, Delpormat)"

    class Aplicacao(models.TextChoices):
        PRINCIPAL = "principal", "Isolação Principal (Contra Massa / Alta Tensão)"
        PANQUECA = "panqueca", "Isolação da Panqueca (Multiespiras)"
        ENTRE_ESPIRAS = "entre_espiras", "Isolação Entre Espiras (Multiespiras)"
        CONDUTORES = "condutores", "Isolação da Transposição (Roebel)"
        ENTRE_COLUNAS = "entre_colunas", "Isolação Entre Colunas (Roebel)"
        RANHURA = "ranhura", "Forração / Fundo / Separador de Ranhura"
        ENTRE_FASES = "entre_fases", "Separador Entre Fases"
        CABECEIRA = "cabeceira", "Isolação / Conformação de Cabeceira"
        BLINDAGEM = "blindagem", "Blindagem / Camada Condutiva ou Semicondutiva"
        DESMOLDE = "desmolde", "Separação / Antiaderente (PTFE / Armalon)"
        ESTRUTURAL = "estrutural", "Chapa Estrutural (Calços / Cunhas / Separadores)"

    FINALIDADES_CHOICES = Aplicacao
    FINALIDADES_GRUPO = "finalidade_isolacao"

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
    tipo_fita_isolante = models.CharField(
        "Tipo de fita isolante",
        max_length=20,
        choices=TipoFitaIsolante.choices,
        blank=True,
        default="",
        db_index=True,
        help_text="Classificação da fita para isolação principal (Prepreg ou Fita de mica seca). Deixe vazio quando não se aplicar.",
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
        max_length=40,
        blank=True,
        db_index=True,
    )

    def get_substrato_display(self) -> str:
        from materiais.services.config_service import obter_label_opcao_tecnica

        return obter_label_opcao_tecnica(
            "substrato_isolacao",
            self.substrato,
            fallback=list(self.Substrato.choices),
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
    metros_por_kg = models.DecimalField(
        "Metros por kg (m/kg)",
        max_digits=10,
        decimal_places=4,
        null=True,
        blank=True,
        help_text="Rendimento linear (m/kg) usado para converter metros em massa (kg) em Papel / Filme Isolante.",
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
        if self.categoria != self.Categoria.PAPEL_FILME:
            self.metros_por_kg = None
        elif self.metros_por_kg is not None and self.metros_por_kg <= 0:
            raise ValidationError(
                {"metros_por_kg": "Informe um valor maior que zero para metros/kg."}
            )
        if self.finalidades:
            self.aplicacao = self.finalidades[0]
        if self.tipo_fita_isolante and not eh_fita_isolante_elegivel(self):
            raise ValidationError(
                {
                    "tipo_fita_isolante": (
                        "A classificação Prepreg / Fita de mica seca aplica-se exclusivamente a "
                        "fitas de mica destinadas à isolação principal. Deixe este campo vazio."
                    )
                }
            )

    def save(self, *args, **kwargs):
        if self.categoria != self.Categoria.PAPEL_FILME:
            self.metros_por_kg = None
        if self.finalidades:
            self.aplicacao = self.finalidades[0]
        if self.tipo_fita_isolante and not eh_fita_isolante_elegivel(self):
            raise ValidationError(
                {
                    "tipo_fita_isolante": (
                        "A classificação Prepreg / Fita de mica seca aplica-se exclusivamente a "
                        "fitas de mica destinadas à isolação principal. Deixe este campo vazio."
                    )
                }
            )
        elif not self.aplicacao:
            self.aplicacao = self.Aplicacao.PRINCIPAL
        super().save(*args, **kwargs)

    class Meta:
        verbose_name = "Isolação / Manta"
        verbose_name_plural = "Isolações e Mantas"


class Fita(MultiFinalidadesMixin, Material):
    TIPO_FIXO = Material.TipoMaterial.FITA
    TipoFitaIsolante = TipoFitaIsolante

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
    FINALIDADES_GRUPO = "finalidade_fita"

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
    tipo_fita_isolante = models.CharField(
        "Tipo de fita isolante",
        max_length=20,
        choices=TipoFitaIsolante.choices,
        blank=True,
        default="",
        db_index=True,
        help_text="Classificação da fita isolante (Prepreg ou Fita de mica seca). Deixe vazio quando não se aplicar.",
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
        max_length=40,
        default=SubstratoFita.FIBRA_VIDRO,
        db_index=True,
    )

    def get_substrato_display(self) -> str:
        from materiais.services.config_service import obter_label_opcao_tecnica

        return obter_label_opcao_tecnica(
            "substrato_fita",
            self.substrato,
            fallback=list(self.SubstratoFita.choices),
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
        if self.tipo_fita_isolante and not eh_fita_isolante_elegivel(self):
            raise ValidationError(
                {
                    "tipo_fita_isolante": (
                        "A classificação Prepreg / Fita de mica seca aplica-se exclusivamente a "
                        "fitas de mica destinadas à isolação principal. Deixe este campo vazio."
                    )
                }
            )

    def save(self, *args, **kwargs):
        if self.finalidades:
            self.finalidade = self.finalidades[0]
        if self.tipo_fita_isolante and not eh_fita_isolante_elegivel(self):
            raise ValidationError(
                {
                    "tipo_fita_isolante": (
                        "A classificação Prepreg / Fita de mica seca aplica-se exclusivamente a "
                        "fitas de mica destinadas à isolação principal. Deixe este campo vazio."
                    )
                }
            )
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
    comprimento_rolo_m = models.DecimalField(
        "Comprimento do rolo (m)",
        max_digits=8,
        decimal_places=2,
        null=True,
        blank=True,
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
