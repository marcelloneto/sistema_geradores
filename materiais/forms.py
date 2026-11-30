import json
from django import forms
from django.forms import inlineformset_factory
from .models import (
    Calco,
    ComponenteMistura,
    Condutor,
    CordaoPavio,
    Cunha,
    Fita,
    Isolacao,
    Material,
    MaterialAuxiliar,
    MaterialSolda,
    ResinaVerniz,
    SensorTemperatura,
    Termorretratil,
)

CAMPOS_IDENTIFICACAO = ["codigo_material", "ncm", "grupo_sankhya", "nome", "descricao"]
CAMPOS_COMERCIAIS = [
    "fornecedor",
    "codigo_fornecedor",
    "preco",
    "unidade_preco",
    "data_atualizacao_preco",
    "prioridade",
    "ativo",
]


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
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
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
            "finalidades",
            "substrato",
            "adesivado",
            "tipo_adesivo",
            "espessura_mm",
            "largura_mm",
            "comprimento_rolo_m",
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
        self.fields["papel"].widget.attrs["class"] = "form-select form-select-sm"
        self.fields["componente"].widget.attrs["class"] = "form-select form-select-sm"
        self.fields["proporcao"].widget.attrs["class"] = "form-control form-control-sm"
        self.fields["tipo_proporcao"].widget.attrs["class"] = "form-select form-select-sm"
        self.fields["componente"].queryset = ResinaVerniz.objects.filter(ativo=True).order_by("codigo_material", "nome")


ComponenteMisturaFormSet = inlineformset_factory(
    ResinaVerniz,
    ComponenteMistura,
    form=ComponenteMisturaForm,
    fk_name="sistema",
    extra=2,
    can_delete=True,
)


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
}