from django import forms

from cadastros.models import ResIsolamento


class DadosEnsaiosForm(forms.ModelForm):
    PARTE1 = [
        "tensao",
        "temperatura",
        "umidade",
        "tempo",
        "Ø01xm",
        "Ø02xm",
        "Ø03xm",
        "Ø04xm",
    ]

    PARTE2 = [
        "Ø01",
        "Ø02",
        "Ø03",
    ]

    INTERVALO = ["res_ohmica"]

    class Meta:
        model = ResIsolamento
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

    def obter_grupo(self, grupo):
        return [self[campo] for campo in grupo]

    def obter_parte1(self):
        return self.obter_grupo(self.PARTE1)

    def obter_parte2(self):
        return self.obter_grupo(self.PARTE2)
