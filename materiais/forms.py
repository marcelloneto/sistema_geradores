import json
from django import forms
from django.db.models import Q
from django.forms import inlineformset_factory
from .models import (
    BarraChata,
    Calco,
    Cantoneira,
    Chapa,
    ComponenteMistura,
    Condutor,
    CordaoPavio,
    Cunha,
    FamiliaMaterial,
    Fita,
    Fixador,
    Isolacao,
    Material,
    MaterialAuxiliar,
    MaterialSolda,
    PrecoFornecedorMaterial,
    ResinaVerniz,
    SensorTemperatura,
    Termorretratil,
    TransmissaoMovimentacao,
    TuboPerfil,
)

CAMPOS_IDENTIFICACAO = ["codigo_material", "ncm", "grupo_material", "familia", "nome", "descricao"]
CAMPOS_COMERCIAIS = ["ativo"]


class MultiFinalidadesWidget(forms.Widget):
    template_name = "materiais/widgets/multi_finalidades.html"

    def format_value(self, value):
        if isinstance(value, str):
            try:
                value = json.loads(value)
            except json.JSONDecodeError:
                value = [value] if value else []
        return value or []

    def get_context(self, name, value, attrs):
        context = super().get_context(name, value, attrs)
        selecionados = self.format_value(value)
        opcoes = [{"valor": k, "rotulo": v} for k, v in self.choices if k]
        context["widget"]["selecionados_json"] = json.dumps(selecionados, ensure_ascii=False)
        context["widget"]["opcoes"] = opcoes
        return context

    def value_from_datadict(self, data, files, name):
        raw = data.get(name, "[]")
        if isinstance(raw, list):
            return raw
        try:
            parsed = json.loads(raw)
            return parsed if isinstance(parsed, list) else []
        except (TypeError, json.JSONDecodeError):
            return []


class MultiFinalidadesFormField(forms.Field):
    widget = MultiFinalidadesWidget

    def __init__(self, choices=(), *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.widget.choices = list(choices)

    def clean(self, value):
        value = super().clean(value) or []
        validos = {str(k) for k, _ in self.widget.choices if k}
        limpos = []
        for item in value:
            s = str(item)
            if s in validos and s not in limpos:
                limpos.append(s)
        if self.required and not limpos:
            raise forms.ValidationError("Selecione e confirme pelo menos uma finalidade.")
        return limpos


class BaseMaterialForm(forms.ModelForm):
    # Mapeamento (Model, field_name) -> grupo na tabela OpcaoTecnicaMaterial
    OPCOES_TECNICAS_CAMPOS = {
        (Condutor, "categoria_isolacao"): ("categoria_isolacao_condutor", Condutor.CategoriaIsolacao.choices),
        (Isolacao, "substrato"): ("substrato_isolacao", Isolacao.Substrato.choices),
        (Fita, "substrato"): ("substrato_fita", Fita.SubstratoFita.choices),
        (ResinaVerniz, "base_quimica"): ("base_quimica_resina", ResinaVerniz.BaseQuimica.choices),
        (Fixador, "tipo_fixador"): ("tipo_fixador", Fixador.TipoFixador.choices),
        (TransmissaoMovimentacao, "subtipo"): ("subtipo_transmissao", TransmissaoMovimentacao.Subtipo.choices),
    }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        from .services.config_service import listar_ligas_choices, listar_opcoes_tecnicas

        model_cls = self._meta.model

        # 1) Liga metálica sempre vem da tabela LigaMetalicaConfig
        if "liga_metalica" in self.fields:
            f_liga = self.fields["liga_metalica"]
            opcoes_liga = listar_ligas_choices()
            if not f_liga.required:
                opcoes_liga = [("", "---------")] + list(opcoes_liga)
            self.fields["liga_metalica"] = forms.ChoiceField(
                label=f_liga.label,
                required=f_liga.required,
                initial=f_liga.initial,
                help_text=f_liga.help_text,
                choices=opcoes_liga,
            )

        # 2) Opções técnicas dinâmicas (OpcaoTecnicaMaterial)
        for (cls_alvo, campo_nome), (grupo, fallback) in self.OPCOES_TECNICAS_CAMPOS.items():
            if model_cls is cls_alvo and campo_nome in self.fields:
                f_orig = self.fields[campo_nome]
                opcoes = listar_opcoes_tecnicas(
                    grupo,
                    fallback=list(fallback),
                    incluir_vazio=not f_orig.required,
                )
                self.fields[campo_nome] = forms.ChoiceField(
                    label=f_orig.label,
                    required=f_orig.required,
                    initial=f_orig.initial,
                    help_text=f_orig.help_text,
                    choices=opcoes,
                )

        # 3) Finalidades múltiplas dinâmicas
        if "finalidades" in self.fields and hasattr(model_cls, "obter_opcoes_finalidades"):
            self.fields["finalidades"].widget.choices = model_cls.obter_opcoes_finalidades()

        # 4) Agrupamento opcional por modelo / família
        if "familia" in self.fields:
            atual_familia_id = getattr(self.instance, "familia_id", None)
            filtro_familia = Q(ativo=True)
            if atual_familia_id:
                filtro_familia |= Q(pk=atual_familia_id)
            self.fields["familia"].queryset = FamiliaMaterial.objects.filter(
                filtro_familia
            ).order_by("nome")
            self.fields["familia"].empty_label = "— Sem modelo agrupado —"

        if "tipo_fita_isolante" in self.fields:
            f_tfi = self.fields["tipo_fita_isolante"]
            choices_tfi = [("", "— Não classificada / Não se aplica —")] + [
                (k, v) for k, v in f_tfi.choices if k
            ]
            f_tfi.choices = choices_tfi

        for field_name, field in self.fields.items():
            widget = field.widget
            if isinstance(widget, MultiFinalidadesWidget):
                continue
            if isinstance(widget, forms.CheckboxInput):
                widget.attrs["class"] = "form-check-input"
            elif isinstance(widget, forms.Select):
                widget.attrs["class"] = "form-select"
            elif isinstance(widget, forms.Textarea):
                widget.attrs["class"] = "form-control"
                widget.attrs.setdefault("rows", 2)
            else:
                widget.attrs["class"] = "form-control"
                if isinstance(widget, forms.DateInput):
                    widget.input_type = "date"

    def campos_identificacao(self):
        return [self[name] for name in CAMPOS_IDENTIFICACAO if name in self.fields]

    def campos_tecnicos(self):
        excluir = set(CAMPOS_IDENTIFICACAO + CAMPOS_COMERCIAIS)
        return [self[name] for name in self.fields if name not in excluir]

    def campos_comerciais(self):
        return [self[name] for name in CAMPOS_COMERCIAIS if name in self.fields]


class CondutorForm(BaseMaterialForm):
    class Meta:
        model = Condutor
        fields = CAMPOS_IDENTIFICACAO + [
            "material_condutor",
            "forma",
            "categoria_isolacao",
            "tipo_isolacao",
            "classe_termica",
            "largura_mm",
            "altura_mm",
            "lado_mm",
            "diametro_mm",
            "largura_isolacao_mm",
            "altura_isolacao_mm",
            "lado_isolacao_mm",
            "diametro_isolacao_mm",
            "densidade_kg_m3",
        ] + CAMPOS_COMERCIAIS


class IsolacaoForm(BaseMaterialForm):
    finalidades = MultiFinalidadesFormField(
        label="Finalidades / Aplicações",
        choices=Isolacao.Aplicacao.choices,
        required=True,
    )

    class Meta:
        model = Isolacao
        fields = CAMPOS_IDENTIFICACAO + [
            "categoria",
            "tipo_fita_isolante",
            "finalidades",
            "substrato",
            "adesivado",
            "tipo_adesivo",
            "espessura_mm",
            "largura_mm",
            "comprimento_rolo_m",
            "metros_por_kg",
            "tensao_maxima_kv",
            "classe_termica",
        ] + CAMPOS_COMERCIAIS


class FitaForm(BaseMaterialForm):
    finalidades = MultiFinalidadesFormField(
        label="Finalidades / Aplicações",
        choices=Fita.Finalidade.choices,
        required=True,
    )

    class Meta:
        model = Fita
        fields = CAMPOS_IDENTIFICACAO + [
            "categoria",
            "tipo_fita_isolante",
            "finalidades",
            "substrato",
            "adesivada",
            "tipo_adesivo",
            "espessura_mm",
            "largura_mm",
            "comprimento_rolo_m",
            "material_base",
            "classe_termica",
        ] + CAMPOS_COMERCIAIS


class TermorretratilForm(BaseMaterialForm):
    class Meta:
        model = Termorretratil
        fields = CAMPOS_IDENTIFICACAO + [
            "propriedade_eletrica",
            "material_polimero",
            "parede_dupla_adesiva",
            "razao_contracao",
            "diametro_fornecido_mm",
            "diametro_contraido_mm",
            "comprimento_rolo_m",
            "espessura_parede_contraida_mm",
            "temperatura_contracao_c",
            "tensao_isolacao_kv",
            "cor",
            "classe_termica",
        ] + CAMPOS_COMERCIAIS


class ResinaVernizForm(BaseMaterialForm):
    finalidades = MultiFinalidadesFormField(
        label="Finalidades / Aplicações",
        choices=ResinaVerniz.Finalidade.choices,
        required=True,
    )

    class Meta:
        model = ResinaVerniz
        fields = CAMPOS_IDENTIFICACAO + [
            "categoria_quimica",
            "finalidades",
            "sistema_componentes",
            "base_quimica",
            "quantidade_embalagem",
            "modo_cura",
            "cor",
            "rendimento_kg_m",
            "rendimento_kg_m2",
            "densidade_kg_m3",
            "proporcao_mistura",
            "pot_life_min",
            "temperatura_cura_c",
            "tempo_cura_min",
            "resistividade_eletrica",
            "classe_termica",
        ] + CAMPOS_COMERCIAIS


class ComponenteMisturaForm(forms.ModelForm):
    class Meta:
        model = ComponenteMistura
        fields = ["papel", "componente", "proporcao", "tipo_proporcao"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        from django.db.models import Q

        self.fields["papel"].widget.attrs["class"] = "form-select form-select-sm"
        self.fields["componente"].widget.attrs["class"] = "form-select form-select-sm"
        self.fields["componente"].widget.attrs["data-seletor-material-select"] = "resina_componente"
        self.fields["proporcao"].widget.attrs["class"] = "form-control form-control-sm"
        self.fields["tipo_proporcao"].widget.attrs["class"] = "form-select form-select-sm"
        atual_id = getattr(self.instance, "componente_id", None) if self.instance and self.instance.pk else None
        filtro = Q(ativo=True) | Q(pk=atual_id) if atual_id else Q(ativo=True)
        self.fields["componente"].queryset = ResinaVerniz.objects.filter(filtro).order_by(
            "codigo_material", "nome"
        )

    def clean(self):
        cleaned = super().clean()
        if cleaned.get("DELETE"):
            return cleaned
        comp = cleaned.get("componente")
        prop = cleaned.get("proporcao")
        if comp is not None:
            atual_id = getattr(self.instance, "componente_id", None) if self.instance and self.instance.pk else None
            if not comp.ativo and comp.pk != atual_id:
                self.add_error(
                    "componente",
                    "Selecione um componente ativo para novos vínculos de mistura.",
                )
            sistema_id = getattr(self.instance, "sistema_id", None)
            if sistema_id and comp.pk == sistema_id:
                self.add_error(
                    "componente",
                    "Um sistema não pode referenciar a si mesmo como componente da mistura.",
                )
        if prop is not None and prop <= 0:
            self.add_error("proporcao", "Informe uma proporção maior que zero.")
        return cleaned


class BaseComponenteMisturaFormSet(forms.BaseInlineFormSet):
    def clean(self):
        super().clean()
        if any(self.errors):
            return
        linhas_ativas = []
        for form in self.forms:
            if not hasattr(form, "cleaned_data") or not form.cleaned_data:
                continue
            if form.cleaned_data.get("DELETE"):
                continue
            if form.cleaned_data.get("componente") is None and form.cleaned_data.get("proporcao") is None:
                continue
            linhas_ativas.append(form.cleaned_data)

        if not linhas_ativas:
            return

        bases = {item.get("tipo_proporcao") for item in linhas_ativas if item.get("tipo_proporcao")}
        if len(bases) > 1:
            raise forms.ValidationError(
                "Todos os componentes de uma mistura devem usar a mesma base de proporção (todos em peso ou todos em volume)."
            )

        sistema = getattr(self, "instance", None)
        if sistema is not None and getattr(sistema, "sistema_componentes", "") == ResinaVerniz.SistemaComponentes.BICOMPONENTE:
            papeis = {item.get("papel") for item in linhas_ativas}
            if (
                ComponenteMistura.PapelComponente.BASE_A not in papeis
                or ComponenteMistura.PapelComponente.ENDURECEDOR_B not in papeis
            ):
                raise forms.ValidationError(
                    "Um sistema bicomponente exige ao menos um Componente A (Base) e um Componente B (Endurecedor/Catalisador)."
                )


ComponenteMisturaFormSet = inlineformset_factory(
    ResinaVerniz,
    ComponenteMistura,
    form=ComponenteMisturaForm,
    formset=BaseComponenteMisturaFormSet,
    fk_name="sistema",
    extra=2,
    can_delete=True,
)


class PrecoFornecedorMaterialForm(forms.ModelForm):
    class Meta:
        model = PrecoFornecedorMaterial
        fields = [
            "fornecedor",
            "referencia_fornecedor",
            "preco_unitario",
            "unidade_preco",
            "data_cotacao",
            "prioridade",
            "preferencial",
            "observacao",
            "ativo",
        ]
        widgets = {
            "data_cotacao": forms.DateInput(
                format="%Y-%m-%d",
                attrs={"type": "date", "class": "form-control form-control-sm"},
            ),
            "preco_unitario": forms.NumberInput(
                attrs={
                    "class": "form-control form-control-sm",
                    "step": "0.0001",
                    "min": "0",
                    "placeholder": "0,00",
                }
            ),
            "prioridade": forms.NumberInput(
                attrs={
                    "class": "form-control form-control-sm",
                    "min": "1",
                    "max": "999",
                }
            ),
            "referencia_fornecedor": forms.TextInput(
                attrs={
                    "class": "form-control form-control-sm",
                    "placeholder": "Ref. / código no fornecedor",
                }
            ),
            "observacao": forms.TextInput(
                attrs={
                    "class": "form-control form-control-sm",
                    "placeholder": "Prazo, lote mínimo, condição comercial...",
                }
            ),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["fornecedor"].widget.attrs["class"] = "form-select form-select-sm"
        self.fields["fornecedor"].queryset = self.fields["fornecedor"].queryset.order_by("nome")
        self.fields["unidade_preco"].widget.attrs["class"] = "form-select form-select-sm"
        self.fields["unidade_preco"].queryset = self.fields["unidade_preco"].queryset.order_by("simbolo")
        self.fields["preferencial"].widget.attrs["class"] = "form-check-input js-preco-preferencial"
        self.fields["ativo"].widget.attrs["class"] = "form-check-input"


PrecoFornecedorMaterialFormSet = inlineformset_factory(
    Material,
    PrecoFornecedorMaterial,
    form=PrecoFornecedorMaterialForm,
    fk_name="material",
    extra=0,
    can_delete=True,
)

PrecoFornecedorMaterialCreateFormSet = inlineformset_factory(
    Material,
    PrecoFornecedorMaterial,
    form=PrecoFornecedorMaterialForm,
    fk_name="material",
    extra=1,
    can_delete=True,
)


def obter_preco_fornecedor_formset(data=None, instance=None, prefix="precos"):
    """Retorna o inline formset adequado (1 linha inicial quando novo ou sem cotações)."""
    if data is not None:
        return PrecoFornecedorMaterialFormSet(data, instance=instance, prefix=prefix)
    tem_existentes = bool(
        instance is not None
        and instance.pk
        and instance.precos_fornecedores.exists()
    )
    cls = PrecoFornecedorMaterialFormSet if tem_existentes else PrecoFornecedorMaterialCreateFormSet
    return cls(instance=instance, prefix=prefix)


class MaterialSoldaForm(BaseMaterialForm):
    class Meta:
        model = MaterialSolda
        fields = CAMPOS_IDENTIFICACAO + [
            "familia_liga",
            "norma_aws",
            "formato",
            "teor_prata_pct",
            "teor_fosforo_pct",
            "teor_cobre_pct",
            "temperatura_solidus_c",
            "temperatura_liquidus_c",
            "temperatura_trabalho_c",
            "requer_fluxo",
            "fluxo_recomendado",
            "espessura_mm",
            "largura_mm",
            "comprimento_mm",
        ] + CAMPOS_COMERCIAIS


class CordaoPavioForm(BaseMaterialForm):
    class Meta:
        model = CordaoPavio
        fields = CAMPOS_IDENTIFICACAO + [
            "tipo",
            "propriedade_eletrica",
            "material_base",
            "impregnado",
            "diametro_mm",
            "comprimento_rolo_m",
            "classe_termica",
        ] + CAMPOS_COMERCIAIS


class CalcoForm(BaseMaterialForm):
    class Meta:
        model = Calco
        fields = CAMPOS_IDENTIFICACAO + [
            "tipo_calco",
            "propriedade_eletrica",
            "material_base",
            "compressivel",
            "espessura_mm",
            "largura_mm",
            "comprimento_mm",
            "classe_termica",
        ] + CAMPOS_COMERCIAIS


class CunhaForm(BaseMaterialForm):
    class Meta:
        model = Cunha
        fields = CAMPOS_IDENTIFICACAO + [
            "tipo_cunha",
            "material_base",
            "desenho_referencia",
            "espessura_mm",
            "largura_mm",
            "comprimento_mm",
            "classe_termica",
        ] + CAMPOS_COMERCIAIS


class SensorTemperaturaForm(BaseMaterialForm):
    class Meta:
        model = SensorTemperatura
        fields = CAMPOS_IDENTIFICACAO + [
            "tipo_sensor",
            "configuracao",
            "numero_fios",
            "isolacao_cabo",
            "espessura_mm",
            "largura_mm",
            "comprimento_mm",
            "comprimento_cabo_m",
            "classe_termica",
        ] + CAMPOS_COMERCIAIS


class MaterialAuxiliarForm(BaseMaterialForm):
    class Meta:
        model = MaterialAuxiliar
        fields = CAMPOS_IDENTIFICACAO + [
            "subtipo",
            "material_base",
            "especificacao_dimensional",
        ] + CAMPOS_COMERCIAIS


class BitolaEstruturalMixin(BaseMaterialForm):
    """
    Mixin para materiais estruturais (Chapa, Barra Chata, Cantoneira, Tubo/Perfil):
      - Mantém coerência dimensional (ex.: Cantoneira abas iguais -> aba_b = aba_a; Tubo quadrado -> largura = altura).
      - As novas bitolas comerciais são cadastradas pelo pop-up rápido (+) diretamente em `BitolaComercial`.
    """

    def _fmt_mm(self, val) -> str:
        if val is None:
            return ""
        s = f"{val:f}".rstrip("0").rstrip(".")
        return s.replace(".", ",")

    def _gerar_rotulo_padrao_bitola(self, obj) -> str:
        if isinstance(obj, Chapa) and obj.espessura_mm:
            return f"{self._fmt_mm(obj.espessura_mm)} mm"
        if isinstance(obj, BarraChata) and obj.largura_mm and obj.espessura_mm:
            return f"{self._fmt_mm(obj.largura_mm)} × {self._fmt_mm(obj.espessura_mm)} mm"
        if isinstance(obj, Cantoneira) and obj.aba_a_mm and obj.espessura_mm:
            if obj.tipo_abas == Cantoneira.TipoAbas.DESIGUAIS and obj.aba_b_mm:
                return f"{self._fmt_mm(obj.aba_a_mm)} × {self._fmt_mm(obj.aba_b_mm)} × {self._fmt_mm(obj.espessura_mm)} mm"
            return f"{self._fmt_mm(obj.aba_a_mm)} × {self._fmt_mm(obj.espessura_mm)} mm"
        if isinstance(obj, TuboPerfil):
            if obj.diametro_externo_mm and obj.espessura_parede_mm:
                return f"Ø {self._fmt_mm(obj.diametro_externo_mm)} × {self._fmt_mm(obj.espessura_parede_mm)} mm"
            if obj.diametro_externo_mm:
                return f"Ø {self._fmt_mm(obj.diametro_externo_mm)} mm"
            if obj.altura_mm and obj.largura_mm and obj.espessura_parede_mm:
                return f"{self._fmt_mm(obj.altura_mm)} × {self._fmt_mm(obj.largura_mm)} × {self._fmt_mm(obj.espessura_parede_mm)} mm"
            if obj.altura_mm and obj.largura_mm:
                return f"{self._fmt_mm(obj.altura_mm)} × {self._fmt_mm(obj.largura_mm)} mm"
        return ""

    def save(self, commit=True):
        obj = super().save(commit=False)

        if isinstance(obj, Cantoneira) and obj.tipo_abas == Cantoneira.TipoAbas.IGUAIS:
            obj.aba_b_mm = obj.aba_a_mm
        if isinstance(obj, TuboPerfil) and obj.formato in (
            TuboPerfil.Formato.TUBO_QUADRADO,
            TuboPerfil.Formato.BARRA_QUADRADA,
        ):
            if obj.altura_mm:
                obj.largura_mm = obj.altura_mm

        if not (obj.bitola_comercial or "").strip():
            obj.bitola_comercial = self._gerar_rotulo_padrao_bitola(obj)

        if commit:
            obj.save()
        return obj


class ChapaForm(BitolaEstruturalMixin):
    class Meta:
        model = Chapa
        fields = CAMPOS_IDENTIFICACAO + [
            "liga_metalica",
            "bitola_comercial",
            "espessura_mm",
            "largura_padrao_mm",
            "comprimento_padrao_mm",
            "acabamento",
            "densidade_kg_m3",
            "peso_especifico_kg_m2",
        ] + CAMPOS_COMERCIAIS


class BarraChataForm(BitolaEstruturalMixin):
    class Meta:
        model = BarraChata
        fields = CAMPOS_IDENTIFICACAO + [
            "liga_metalica",
            "bitola_comercial",
            "largura_mm",
            "espessura_mm",
            "comprimento_barra_m",
            "densidade_kg_m3",
            "peso_linear_kg_m",
        ] + CAMPOS_COMERCIAIS


class CantoneiraForm(BitolaEstruturalMixin):
    class Meta:
        model = Cantoneira
        fields = CAMPOS_IDENTIFICACAO + [
            "liga_metalica",
            "tipo_abas",
            "bitola_comercial",
            "aba_a_mm",
            "aba_b_mm",
            "espessura_mm",
            "comprimento_barra_m",
            "densidade_kg_m3",
            "peso_linear_kg_m",
        ] + CAMPOS_COMERCIAIS


class TuboPerfilForm(BitolaEstruturalMixin):
    class Meta:
        model = TuboPerfil
        fields = CAMPOS_IDENTIFICACAO + [
            "formato",
            "liga_metalica",
            "bitola_comercial",
            "diametro_externo_mm",
            "altura_mm",
            "largura_mm",
            "espessura_parede_mm",
            "comprimento_barra_m",
            "densidade_kg_m3",
            "peso_linear_kg_m",
        ] + CAMPOS_COMERCIAIS


class FixadorForm(BaseMaterialForm):
    class Meta:
        model = Fixador
        fields = CAMPOS_IDENTIFICACAO + [
            "tipo_fixador",
            "norma",
            "rosca_bitola",
            "comprimento_mm",
            "classe_resistencia",
            "liga_metalica",
            "acabamento",
        ] + CAMPOS_COMERCIAIS


class TransmissaoMovimentacaoForm(BaseMaterialForm):
    class Meta:
        model = TransmissaoMovimentacao
        fields = CAMPOS_IDENTIFICACAO + [
            "subtipo",
            "codigo_referencia",
            "fabricante_marca",
            "dimensoes_especificacao",
            "liga_metalica",
        ] + CAMPOS_COMERCIAIS


CONFIG_TIPOS_MATERIAL = {
    Material.TipoMaterial.CONDUTOR: {
        "model": Condutor,
        "form": CondutorForm,
        "label": "Condutor",
    },
    Material.TipoMaterial.ISOLACAO: {
        "model": Isolacao,
        "form": IsolacaoForm,
        "label": "Isolação / Manta",
    },
    Material.TipoMaterial.FITA: {
        "model": Fita,
        "form": FitaForm,
        "label": "Fita / Cadarço",
    },
    Material.TipoMaterial.TERMORRETRATIL: {
        "model": Termorretratil,
        "form": TermorretratilForm,
        "label": "Termorretrátil",
    },
    Material.TipoMaterial.RESINA_VERNIZ: {
        "model": ResinaVerniz,
        "form": ResinaVernizForm,
        "label": "Resina / Verniz / Tinta / Massa",
    },
    Material.TipoMaterial.SOLDA: {
        "model": MaterialSolda,
        "form": MaterialSoldaForm,
        "label": "Vareta de Solda / Brasagem",
    },
    Material.TipoMaterial.CORDAO_PAVIO: {
        "model": CordaoPavio,
        "form": CordaoPavioForm,
        "label": "Pavio / Camisa / Aro",
    },
    Material.TipoMaterial.CALCO: {
        "model": Calco,
        "form": CalcoForm,
        "label": "Calço",
    },
    Material.TipoMaterial.CUNHA: {
        "model": Cunha,
        "form": CunhaForm,
        "label": "Cunha",
    },
    Material.TipoMaterial.SENSOR: {
        "model": SensorTemperatura,
        "form": SensorTemperaturaForm,
        "label": "Sensor de Temperatura",
    },
    Material.TipoMaterial.AUXILIAR: {
        "model": MaterialAuxiliar,
        "form": MaterialAuxiliarForm,
        "label": "Material Auxiliar / Conexão",
    },
    Material.TipoMaterial.CHAPA: {
        "model": Chapa,
        "form": ChapaForm,
        "label": "Chapa Metálica",
    },
    Material.TipoMaterial.BARRA_CHATA: {
        "model": BarraChata,
        "form": BarraChataForm,
        "label": "Barra Chata",
    },
    Material.TipoMaterial.CANTONEIRA: {
        "model": Cantoneira,
        "form": CantoneiraForm,
        "label": "Cantoneira",
    },
    Material.TipoMaterial.TUBO_PERFIL: {
        "model": TuboPerfil,
        "form": TuboPerfilForm,
        "label": "Tubo / Perfil / Barra",
    },
    Material.TipoMaterial.FIXADOR: {
        "model": Fixador,
        "form": FixadorForm,
        "label": "Fixador (Parafuso / Porca / Arruela)",
    },
    Material.TipoMaterial.TRANSMISSAO_MOVIMENTACAO: {
        "model": TransmissaoMovimentacao,
        "form": TransmissaoMovimentacaoForm,
        "label": "Transmissão / Movimentação",
    },
}