from django import forms

from cadastros.models import DadosPerifericos


class DadosPerifericosForm(forms.ModelForm):
    ARO = [
        "aro_amarracao_ll",
        "aro_amarracao_lol",
        "material_aro_ll",
        "material_aro_lol",
    ]

    N_CALCO = [
        "calco_amarracao_inferior_ll",
        "calco_amarracao_superior_ll",
        "calco_amarracao_inferior_lol",
        "calco_amarracao_superior_lol",
    ]

    OBS_CALCO = [
        "obs_calco_amarracao_inferior_ll",
        "obs_calco_amarracao_superior_ll",
        "obs_calco_amarracao_inferior_lol",
        "obs_calco_amarracao_superior_lol",
    ]

    INFERIOR = [
        "material_calcos",
        "campo_eletrico",
        "densidade_corrente",
        "tensao_cabo",
        "classe_termica_cabo",
        "descricao_terminal",
    ]

    LABELS = {
        # aro
        "aro_amarracao_ll": "Quantidade LL",
        "aro_amarracao_lol": "Quantidade LOL",
        "material_aro_ll": "Material LL",
        "material_aro_lol": "Material LOL",

        # calco
        "calco_amarracao_inferior_ll": "Inferior LL",
        "calco_amarracao_superior_ll": "Superior LL",
        "calco_amarracao_inferior_lol": "Inferior LOL",
        "calco_amarracao_superior_lol": "Superior LOL",

        # obs calco
        "obs_calco_amarracao_inferior_ll": "Obs. calço amarração inferior LL",
        "obs_calco_amarracao_superior_ll": "Obs. calço amarração superior LL",
        "obs_calco_amarracao_inferior_lol": "Obs. calço amarração inferior LOL",
        "obs_calco_amarracao_superior_lol": "Obs. calço amarração superior LOL",

        # Calço
        "material_calcos": "Material do calços",
        "campo_eletrico": "Campo Elétrico",
        "densidade_corrente": "Densidade de Corrente",
        "tensao_cabo": "Tensão do Cabo",
        "classe_termica_cabo": "Classe térmica do cabo",
        "descricao_terminal": "Descrição do terminal",
    }

    class Meta:
        model = DadosPerifericos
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

        for campo in self.OBS_CALCO:
            if campo in self.fields:
                self.fields[campo].widget = forms.Textarea(attrs={"rows": 2, "class": "form-control"})

        for campo, label in self.LABELS.items():
            if campo in self.fields:
                self.fields[campo].label = label

    def obter_grupo(self, grupo):
        return [self[campo] for campo in grupo if campo in self.fields]

    def obter_aro(self):
        return self.obter_grupo(self.ARO)

    def obter_n_calco(self):
        return self.obter_grupo(self.N_CALCO)

    def obter_obs_calco(self):
        return self.obter_grupo(self.OBS_CALCO)

    def obter_inferior(self):
        return self.obter_grupo(self.INFERIOR)
