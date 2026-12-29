from django import forms

from cadastros.models import DadosGeometricosMaquina
from calculos.calculos.perfis_ranhura import validar_salvamento_cotas_ranhura


class DadosGeometricosForm(forms.ModelForm):
    ROTULOS_RANHURA_POR_TIPO = {
        "ranhura1": {
            "ranhura_a": "Altura total (A) [mm]",
            "ranhura_b": "Largura do corpo (B) [mm]",
            "ranhura_c": "Altura útil (C) [mm]",
            "ranhura_d": "Altura do encaixe (D) [mm] — opcional (A − C)",
            "ranhura_e": "Largura da boca (E) [mm] — opcional (B)",
            "ranhura_f": "Largura do encaixe (F) [mm]",
        },
        "ranhura2": {
            "ranhura_a": "Altura total (A) [mm]",
            "ranhura_b": "Largura do corpo (B) [mm]",
            "ranhura_c": "Altura útil (C) [mm]",
            "ranhura_d": "Altura das rampas (D) [mm] — opcional (A − C)",
            "ranhura_e": "Largura da boca (E) [mm] — obrigatória",
        },
        "ranhura3": {
            "ranhura_a": "a",
            "ranhura_b": "b",
            "ranhura_c": "c",
            "ranhura_d": "d",
            "ranhura_e": "e",
            "ranhura_f": "f",
        },
    }

    CAMPOS_OCULTOS_RANHURA_POR_TIPO = {
        "ranhura2": ["ranhura_f"],
    }
    RANHURA = [
        "tipo_canal",
        "ranhura_a",
        "ranhura_b",
        "ranhura_c",
        "ranhura_d",
        "ranhura_e",
        "ranhura_f",
        "folga_ranhura",
    ]

    BOBINA = [
        "bobina_e",
        "bobina_f",
        "bobina_g",
        "bobina_h",
    ]

    CONDUTOR = [
        "condutor_e",
        "condutor_f",
        "condutor_E_iso",
        "condutor_F_iso",
    ]

    CALCO = [
        "calco_a",
        "calco_b",
        "calco_c",
        "calco_d",
    ]

    LABELS = {
        "tipo_calco": "Tipo da cunha",
        # Ranhura
        "ranhura_a": "a",
        "ranhura_b": "b",
        "ranhura_c": "c",
        "ranhura_d": "d",
        "ranhura_e": "e",
        "ranhura_f": "f",
        "folga_ranhura": "Folga da Ranhura [mm]",

        # Bobina
        "bobina_e": "E",
        "bobina_f": "F",
        "bobina_g": "G",
        "bobina_h": "H",
        "bobina_topo_e": "E",
        "bobina_topo_f": "F",
        "bobina_topo_g": "G",
        "bobina_topo_h": "H",
        "sobreposicao_isolante": "Sobreposição da Fita Isolante [%]",

        # Condutor
        "condutor_e": "e",
        "condutor_f": "f",
        "condutor_E_iso": "E",
        "condutor_F_iso": "F",

        # Calço
        "tipo_canal": "Configura\u00e7\u00e3o do canal",
        "calco_a": "Dimens\u00e3o A",
        "calco_b": "Dimens\u00e3o B",
        "calco_c": "Dimens\u00e3o C",
        "calco_d": "L (comprimento da cunha)",
    }

    class Meta:
        model = DadosGeometricosMaquina
        exclude = ["maquina"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        for campo, label in self.LABELS.items():
            if campo in self.fields:
                self.fields[campo].label = label

        tipo_ranhura = (self.data.get("tipo_ranhura") if self.is_bound else None) or getattr(self.instance, "tipo_ranhura", "") or "ranhura1"
        chave_ranhura = "ranhura1" if tipo_ranhura == "1" else ("ranhura2" if tipo_ranhura == "2" else tipo_ranhura)
        for campo, label in self.ROTULOS_RANHURA_POR_TIPO.get(chave_ranhura, {}).items():
            if campo in self.fields:
                self.fields[campo].label = label

        tipo_calco = (self.data.get("tipo_calco") if self.is_bound else None) or getattr(self.instance, "tipo_calco", "")
        tipo_calco = {
            "calco1": "trapezoidal",
            "calco2": "hexagonal",
            "calco3": "retangular",
            "calco4": "oblongo",
        }.get(tipo_calco, tipo_calco)
        rotulos_calco = {
            "trapezoidal": {"calco_a": "Largura da base", "calco_b": "Largura do topo", "calco_c": "Altura"},
            "hexagonal": {"calco_a": "Largura m\u00e1xima", "calco_b": "Largura das faces planas", "calco_c": "Altura"},
            "retangular": {"calco_a": "Largura", "calco_b": "Altura"},
            "oblongo": {"calco_a": "Largura total", "calco_b": "Altura", "calco_c": "Raio dos extremos"},
        }
        for campo, label in rotulos_calco.get(tipo_calco, {}).items():
            if campo in self.fields:
                self.fields[campo].label = label
        if tipo_calco == "retangular" and "calco_c" in self.fields:
            self.fields["calco_c"].required = False
            self.fields["calco_c"].widget = forms.HiddenInput()
        if "calco_d" in self.fields:
            self.fields["calco_d"].label = "L (comprimento da cunha)"

        for field in self.fields.values():
            if isinstance(field.widget, forms.Select):
                field.widget.attrs.update({"class": "form-select"})
            else:
                field.widget.attrs.update({"class": "form-control"})

            if isinstance(field, forms.DecimalField):
                field.widget.attrs.update({"step": "0.01"})

            elif isinstance(field, forms.IntegerField):
                field.widget.attrs.update({"step": "1", "min": "0"})

    def clean(self):
        cleaned = super().clean()
        tipo_ranhura = cleaned.get("tipo_ranhura") or getattr(self.instance, "tipo_ranhura", "")
        erros = validar_salvamento_cotas_ranhura(
            tipo_ranhura,
            ranhura_a=cleaned.get("ranhura_a"),
            ranhura_b=cleaned.get("ranhura_b"),
            ranhura_c=cleaned.get("ranhura_c"),
            ranhura_d=cleaned.get("ranhura_d"),
            ranhura_e=cleaned.get("ranhura_e"),
            ranhura_f=cleaned.get("ranhura_f"),
        )
        for campo, mensagens in erros.items():
            for msg in mensagens:
                self.add_error(campo, msg)
        return cleaned

    def obter_grupo(self, grupo):
        return [self[campo] for campo in grupo if campo in self.fields]

    def obter_ranhura(self):
        return self.obter_grupo(self.RANHURA)

    def obter_bobina(self):
        return self.obter_grupo(self.BOBINA)

    def obter_condutor(self):
        return self.obter_grupo(self.CONDUTOR)

    def obter_calco(self):
        tipo_calco = (self.data.get("tipo_calco") if self.is_bound else None) or getattr(self.instance, "tipo_calco", "")
        tipo_calco = {"calco1": "trapezoidal", "calco2": "hexagonal", "calco3": "retangular", "calco4": "oblongo"}.get(tipo_calco, tipo_calco)
        return [self[campo] for campo in self.CALCO if campo in self.fields and not (campo == "calco_c" and tipo_calco == "retangular")]
