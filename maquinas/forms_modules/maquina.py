from django import forms
from django.core.exceptions import ValidationError

from cadastros.services.dados_nominais import limpar_decimal_nominal
from django.db.models import Q

from cadastros.models import Cliente, Maquina, UnidadeGeradora, Usinas


def preparar_potencia_maquina(dados, maquina):
    """Devolve campos persistidos para o cadastro e a edição parcial."""
    if not {"potencia_valor", "potencia_unidade", "potencia_kva", "fator_potencia"}.intersection(dados):
        return {}

    unidade_atual = "kW" if maquina.potencia_kw is not None else "kVA"
    unidade = dados.get("potencia_unidade", unidade_atual)
    if "potencia_kva" in dados and "potencia_valor" not in dados:
        unidade = "kVA"
    if unidade not in ("kVA", "kW"):
        raise ValidationError({"potencia_unidade": "Selecione kVA ou kW."})

    campo_valor = "potencia_valor" if "potencia_valor" in dados else "potencia_kva"
    valor_atual = maquina.potencia_kw if unidade == "kW" else maquina.potencia_kva
    valor = dados.get(campo_valor, valor_atual)
    campos = {}

    if "fator_potencia" in dados:
        campos["fator_potencia"] = limpar_decimal_nominal(
            Maquina, "fator_potencia", dados["fator_potencia"]
        )
    fator = campos.get("fator_potencia", maquina.fator_potencia)
    if campo_valor not in dados and "potencia_unidade" not in dados and unidade != "kW":
        return campos
    if "potencia_unidade" in dados and campo_valor not in dados and unidade != unidade_atual:
        raise ValidationError({"potencia_valor": "Informe o valor na unidade selecionada."})

    valor = limpar_decimal_nominal(Maquina, "potencia_kva", valor, nome=campo_valor)
    if valor is not None and valor < 0:
        raise ValidationError({campo_valor: "A potência deve ser maior ou igual a zero."})
    if valor is not None and unidade == "kW":
        if fator is not None and not 0 < fator <= 1:
            raise ValidationError({"fator_potencia": "Informe um fator de potência maior que zero e menor ou igual a 1, ou deixe em branco."})
        kva = Maquina.converter_kw_para_kva(valor, fator)
        campos.update(potencia_kw=valor, potencia_kva=limpar_decimal_nominal(
            Maquina, "potencia_kva", kva, nome=campo_valor,
        ))
    else:
        campos.update(potencia_kw=None, potencia_kva=valor)
    return campos


class PotenciaMaquinaForm(forms.ModelForm):
    potencia_valor = forms.CharField(label="Potência", required=False, max_length=24)
    potencia_unidade = forms.ChoiceField(
        label="Unidade da potência", choices=(("kVA", "kVA"), ("kW", "kW")), required=False,
    )
    fator_potencia = forms.CharField(label="Fator de potência", required=False, max_length=16)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        potencia_kw = self.instance.potencia_kw
        self.fields["potencia_valor"].widget.attrs["inputmode"] = "decimal"
        self.fields["fator_potencia"].widget.attrs["inputmode"] = "decimal"
        self.initial.setdefault("potencia_valor", potencia_kw if potencia_kw is not None else self.instance.potencia_kva)
        self.initial.setdefault("potencia_unidade", "kW" if potencia_kw is not None else "kVA")
        fator = self.initial.get("fator_potencia")
        if fator is not None:
            self.initial["fator_potencia"] = format(fator, "f")

    def clean(self):
        dados = super().clean()
        nomes = ("potencia_valor", "potencia_unidade", "fator_potencia")
        if any(nome in self.errors for nome in nomes):
            return dados
        entrada = {nome: dados[nome] for nome in nomes if nome in self.data}
        if "potencia_valor" not in entrada and "potencia_kva" in self.data:
            entrada["potencia_kva"] = self.data["potencia_kva"]
        try:
            self.campos_potencia = preparar_potencia_maquina(entrada, self.instance)
        except ValidationError as exc:
            for nome, mensagens in exc.message_dict.items():
                self.add_error(nome if nome in self.fields else "potencia_valor", mensagens)
        if "fator_potencia" in getattr(self, "campos_potencia", {}):
            dados["fator_potencia"] = self.campos_potencia["fator_potencia"]
        elif "fator_potencia" not in self.data:
            dados["fator_potencia"] = self.instance.fator_potencia
        return dados

    def save(self, commit=True):
        maquina = super().save(commit=False)
        for nome, valor in self.campos_potencia.items():
            setattr(maquina, nome, valor)
        if commit:
            maquina.save()
            self.save_m2m()
        return maquina


class DadosMaquinaForm(PotenciaMaquinaForm):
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
        "potencia_valor",
        "potencia_unidade",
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
        exclude = ["potencia_kva", "potencia_kw"]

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


class NovaMaquinaForm(PotenciaMaquinaForm):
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
            "potencia_valor",
            "potencia_unidade",
            "fator_potencia",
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
