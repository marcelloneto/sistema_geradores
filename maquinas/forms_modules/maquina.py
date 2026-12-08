from django import forms
from django.db.models import Q

from cadastros.models import Cliente, Maquina, UnidadeGeradora, Usinas


class DadosMaquinaForm(forms.ModelForm):
    IDENTIFICACAO = [
        "numero_serie",
        "cliente",
        "tipo_planta",
        "usina",
        "unidade_geradora",
        "unidade_fabril",
        "tag_equipamento",
        "tipo_acionamento",
    ]

    CARACTERISTICAS = [
        "tipo",
        "potencia_kva",
        "tensao_v",
        "corrente_a",
        "rotacao_rpm",
        "numero_polos",
        "fator_potencia",
        "excitatriz",
        "tensao_excitatriz_v",
        "corrente_excitatriz_a",
        "frequencia_hz",
    ]

    class Meta:
        model = Maquina
        exclude = ["id"]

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

        if "cliente" in self.fields:
            self.fields["cliente"].queryset = Cliente.objects.order_by("nome")
            self.fields["cliente"].empty_label = "Não vinculado"

        if "usina" in self.fields:
            self.fields["usina"].queryset = Usinas.objects.order_by("nome")

        # Descobre a usina selecionada (POST ou instância salva)
        usina_id = None
        if self.data:
            usina_id = self.data.get("usina") or None
        elif self.instance and self.instance.usina_id:
            usina_id = self.instance.usina_id

        if "unidade_geradora" in self.fields:
            qs = UnidadeGeradora.objects.select_related("usina").order_by("nome")
            if usina_id:
                qs = qs.filter(usina_id=usina_id)
                if self.instance and self.instance.pk:
                    qs = qs.filter(Q(maquina__isnull=True) | Q(maquina=self.instance))
                else:
                    qs = qs.filter(maquina__isnull=True)
            else:
                qs = qs.none()
            self.fields["unidade_geradora"].queryset = qs

    def clean(self):
        cleaned_data = super().clean()
        tipo_planta = cleaned_data.get("tipo_planta") or Maquina.TipoPlanta.USINA
        if tipo_planta != Maquina.TipoPlanta.USINA:
            cleaned_data["usina"] = None
            cleaned_data["unidade_geradora"] = None
            cleaned_data["unidade_fabril"] = (cleaned_data.get("unidade_fabril") or "").strip() or None
        else:
            cleaned_data["unidade_fabril"] = None
        cleaned_data["tag_equipamento"] = (cleaned_data.get("tag_equipamento") or "").strip() or None
        cleaned_data["tipo_acionamento"] = (cleaned_data.get("tipo_acionamento") or "").strip() or None
        return cleaned_data

    def obter_identificacao(self):
        return [self[campo] for campo in self.IDENTIFICACAO if campo in self.fields]

    def obter_caracteristicas(self):
        return [self[campo] for campo in self.CARACTERISTICAS if campo in self.fields]


class NovaMaquinaForm(forms.ModelForm):
    class Meta:
        model = Maquina
        fields = [
            "numero_serie",
            "cliente",
            "tipo_planta",
            "usina",
            "unidade_fabril",
            "tag_equipamento",
            "tipo_acionamento",
            "potencia_kva",
            "numero_polos",
            "rotacao_rpm",
        ]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            if isinstance(field.widget, forms.Select):
                field.widget.attrs.update({"class": "form-select"})
            else:
                field.widget.attrs.update({"class": "form-control"})
        if "tipo_planta" in self.fields:
            self.fields["tipo_planta"].required = False

    def clean_tipo_planta(self):
        return self.cleaned_data.get("tipo_planta") or Maquina.TipoPlanta.USINA

    def clean(self):
        cleaned_data = super().clean()
        tipo_planta = cleaned_data.get("tipo_planta") or Maquina.TipoPlanta.USINA
        if tipo_planta != Maquina.TipoPlanta.USINA:
            cleaned_data["usina"] = None
            cleaned_data["unidade_fabril"] = (cleaned_data.get("unidade_fabril") or "").strip() or None
        else:
            cleaned_data["unidade_fabril"] = None
        cleaned_data["tag_equipamento"] = (cleaned_data.get("tag_equipamento") or "").strip() or None
        cleaned_data["tipo_acionamento"] = (cleaned_data.get("tipo_acionamento") or "").strip() or None
        return cleaned_data
