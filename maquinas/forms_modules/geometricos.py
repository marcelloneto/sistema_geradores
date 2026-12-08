from django import forms

from cadastros.models import DadosGeometricosMaquina


class DadosGeometricosForm(forms.ModelForm):
    RANHURA = [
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
        "calco_a": "a",
        "calco_b": "b",
        "calco_c": "c",
        "calco_d": "d",
    }

    class Meta:
        model = DadosGeometricosMaquina
        exclude = ["maquina"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        for field in self.fields.values():
            if isinstance(field.widget, forms.Select):
                field.widget.attrs.update({"class": "form-select"})
            else:
                field.widget.attrs.update({"class": "form-control"})

            if isinstance(field, forms.DecimalField):
                field.widget.attrs.update({"step": "0.01"})

            elif isinstance(field, forms.IntegerField):
                field.widget.attrs.update({"step": "1", "min": "0"})

        for campo, label in self.LABELS.items():
            if campo in self.fields:
                self.fields[campo].label = label

    def obter_grupo(self, grupo):
        return [self[campo] for campo in grupo if campo in self.fields]

    def obter_ranhura(self):
        return self.obter_grupo(self.RANHURA)

    def obter_bobina(self):
        return self.obter_grupo(self.BOBINA)

    def obter_condutor(self):
        return self.obter_grupo(self.CONDUTOR)

    def obter_calco(self):
        return self.obter_grupo(self.CALCO)
