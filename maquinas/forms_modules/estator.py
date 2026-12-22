from django import forms

from cadastros.models import DadosEstator
from cadastros.services.dados_nominais import normalizar_numero_elementos


class DadosEstatorForm(forms.ModelForm):
    BOBINADO = [
        "tipo_bobina",
        "tipo_bobinado",
        "tipo_construcao_roebel",
        "cor_estator",
        "numero_bobinas",
        "numero_barras_fundo",
        "numero_barras_topo",
        "numero_condutores_por_espira",
        "condutores_barra_fundo",
        "condutores_barra_topo",
        "numero_espiras_por_bobina",
        "numero_series",
        "tipo_condutor",
        "numero_elementos",
        "numero_saidas",
        "numero_paralelos",
        "tipo_ligacao",
        "numero_sensores",
        "tipo_cunha",
        "passo",
        "possui_varios_tamanhos_bobina",
        "tipo_sensor",
        "local_sensor",
        "peso_cobre_total",
        "peso_bobina",
        "area_espira",
    ]

    NUCLEO = [
        "comprimento_nucleo_magnetico",
        "numero_canais_ventilacao",
        "diametro_interno_nucleo",
        "diametro_externo_nucleo",
        "diametro_rotor",
        "entreferro_gerador",
    ]

    class Meta:
        model = DadosEstator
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

    def clean_numero_elementos(self):
        return normalizar_numero_elementos(self.cleaned_data["numero_elementos"])

    def obter_grupo(self, grupo):
        return [self[campo] for campo in grupo]

    def obter_bobinado(self):
        return self.obter_grupo(self.BOBINADO)

    def obter_nucleo(self):
        return self.obter_grupo(self.NUCLEO)
