from django import forms
from cadastros.models import Cliente, Maquina, OrdemServico, TipoAcionamento, TipoPlanta, Usinas


class OrdemServicoForm(forms.ModelForm):
    tipo_planta = forms.ChoiceField(
        choices=TipoPlanta.choices,
        initial=TipoPlanta.USINA,
        required=True,
        label="Tipo de planta",
        error_messages={"required": "Selecione o tipo de planta."},
    )
    unidade_fabril = forms.CharField(
        max_length=150,
        required=False,
        label="Unidade / Planta Fabril",
    )
    tag_equipamento = forms.CharField(
        max_length=120,
        required=False,
        label="TAG / Equipamento",
    )
    tipo_acionamento = forms.ChoiceField(
        choices=[("", "Selecione o acionamento..."), *TipoAcionamento.choices],
        required=False,
        label="Tipo de acionamento",
    )
    usinas = forms.ModelMultipleChoiceField(
        queryset=Usinas.objects.order_by("nome"),
        required=False,
        widget=forms.CheckboxSelectMultiple,
        label="Usinas sob escopo",
    )
    maquinas = forms.ModelMultipleChoiceField(
        queryset=Maquina.objects.select_related("usina", "cliente").order_by("numero_serie"),
        required=False,
        widget=forms.CheckboxSelectMultiple,
        label="Máquinas sob escopo",
    )
    tipos_servico = forms.MultipleChoiceField(
        choices=OrdemServico.TIPO_SERVICO_CHOICES,
        required=True,
        widget=forms.CheckboxSelectMultiple,
        label="Tipos de serviço",
        error_messages={"required": "Selecione pelo menos um tipo de serviço."},
    )
    componentes = forms.MultipleChoiceField(
        choices=OrdemServico.COMPONENTE_MAQUINA_CHOICES,
        required=False,
        widget=forms.CheckboxSelectMultiple,
        label="Componentes da máquina",
    )

    class Meta:
        model = OrdemServico
        fields = [
            "numero",
            "nome",
            "cliente",
            "tipo_planta",
            "unidade_fabril",
            "tag_equipamento",
            "tipo_acionamento",
            "usinas",
            "maquinas",
            "tipos_servico",
            "componentes",
            "localizacao",
        ]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["numero"].label = "Número da OS"
        self.fields["numero"].widget.attrs.setdefault("placeholder", "Ex.: 2920.03-2026")
        self.fields["nome"].label = "Nome da OS"
        self.fields["nome"].required = True
        self.fields["nome"].error_messages = {
            "required": "Informe o nome da Ordem de Serviço.",
        }
        self.fields["nome"].widget.attrs.setdefault(
            "placeholder", "Ex.: Reengenharia UG01 / Reforma GMG-01"
        )
        self.fields["cliente"].label = "Cliente"
        self.fields["cliente"].queryset = Cliente.objects.order_by("nome")
        self.fields["unidade_fabril"].widget.attrs.setdefault(
            "placeholder", "Ex.: Unidade Mucuri - BA / Planta Piracicaba"
        )
        self.fields["tag_equipamento"].widget.attrs.setdefault(
            "placeholder", "Ex.: UG-01, GMG-01, TG-02"
        )
        self.fields["localizacao"].label = "Localização / Observações"

        for name, field in self.fields.items():
            if isinstance(field.widget, forms.CheckboxSelectMultiple):
                continue
            if isinstance(field.widget, forms.Select):
                field.widget.attrs.update({"class": "form-select"})
            else:
                field.widget.attrs.update({"class": "form-control"})

        if self.instance and self.instance.pk:
            self.initial["tipo_planta"] = self.instance.tipo_planta or TipoPlanta.USINA
            self.initial["usinas"] = [u.id for u in self.instance.usinas_escopo]
            self.initial["maquinas"] = [m.id for m in self.instance.maquinas_escopo]
            if self.instance.tipos_servico:
                self.initial["tipos_servico"] = list(self.instance.tipos_servico)
            elif self.instance.tipo_servico:
                texto_low = self.instance.tipo_servico.lower()
                encontrados = [
                    cod
                    for cod, rotulo in OrdemServico.TIPO_SERVICO_CHOICES
                    if cod in texto_low or rotulo.lower() in texto_low or texto_low in rotulo.lower()
                ]
                self.initial["tipos_servico"] = encontrados or [OrdemServico.TipoServico.OUTRO]
            self.initial["componentes"] = list(self.instance.componentes or [])

    def clean_nome(self):
        nome = (self.cleaned_data.get("nome") or "").strip()
        if not nome:
            raise forms.ValidationError("Toda Ordem de Serviço deve possuir um nome.")
        return nome

    def clean(self):
        cleaned_data = super().clean()
        tipo_planta = cleaned_data.get("tipo_planta") or TipoPlanta.USINA
        unidade_fabril = (cleaned_data.get("unidade_fabril") or "").strip() or None
        tag_equipamento = (cleaned_data.get("tag_equipamento") or "").strip() or None
        tipo_acionamento = (cleaned_data.get("tipo_acionamento") or "").strip() or None

        cleaned_data["tag_equipamento"] = tag_equipamento
        cleaned_data["tipo_acionamento"] = tipo_acionamento

        if tipo_planta == TipoPlanta.USINA:
            usinas_sel = list(cleaned_data.get("usinas") or [])
            if len(usinas_sel) > 1:
                self.add_error(
                    "usinas",
                    "Cada Ordem de Serviço pode ter no máximo 1 usina/instalação vinculada.",
                )
            cleaned_data["unidade_fabril"] = None
        else:
            cleaned_data["unidade_fabril"] = unidade_fabril
            cleaned_data["usinas"] = []

        return cleaned_data

    def save(self, commit=True):
        instance = super().save(commit=False)

        tipo_planta = self.cleaned_data.get("tipo_planta") or TipoPlanta.USINA
        tipos = list(self.cleaned_data.get("tipos_servico") or [])
        componentes = list(self.cleaned_data.get("componentes") or [])
        maquinas_sel = list(self.cleaned_data.get("maquinas") or [])
        usinas_sel = list(self.cleaned_data.get("usinas") or [])

        instance.tipo_planta = tipo_planta
        instance.unidade_fabril = (
            None if tipo_planta == TipoPlanta.USINA else ((self.cleaned_data.get("unidade_fabril") or "").strip() or None)
        )
        instance.tag_equipamento = (self.cleaned_data.get("tag_equipamento") or "").strip() or None
        instance.tipo_acionamento = (self.cleaned_data.get("tipo_acionamento") or "").strip() or None

        # Autopreenchimento de fallback a partir da usina / máquina selecionada
        if tipo_planta == TipoPlanta.USINA and usinas_sel:
            if not (instance.localizacao or "").strip():
                locs = []
                for u in usinas_sel:
                    loc = (u.localizacao or "").strip()
                    uf = (u.estado or "").strip().upper()
                    txt = f"{loc} - {uf}" if (loc and uf and not loc.upper().endswith(uf)) else (loc or uf)
                    if txt and txt not in locs:
                        locs.append(txt)
                if locs:
                    instance.localizacao = "; ".join(locs)[:200]
            if not instance.tipo_acionamento:
                for u in usinas_sel:
                    if (u.tipo or "").upper() in ("UHE", "PCH", "CGH"):
                        instance.tipo_acionamento = TipoAcionamento.HIDROGERADOR
                        break
                    if (u.tipo or "").upper() == "UTE":
                        instance.tipo_acionamento = TipoAcionamento.TURBOGERADOR_VAPOR
                        break
        if maquinas_sel:
            if not instance.tag_equipamento:
                tags = []
                for m in maquinas_sel:
                    t = (m.tag_equipamento or (m.unidade_geradora.nome if m.unidade_geradora_id else "") or "").strip()
                    if t and t not in tags:
                        tags.append(t)
                if tags:
                    instance.tag_equipamento = ", ".join(tags)[:120]
            if not instance.tipo_acionamento:
                for m in maquinas_sel:
                    if m.tipo_acionamento:
                        instance.tipo_acionamento = m.tipo_acionamento
                        break
        instance.tipos_servico = tipos
        instance.componentes = componentes

        mapa_tipos = dict(OrdemServico.TIPO_SERVICO_CHOICES)
        resumo_tipos = ", ".join(mapa_tipos.get(cod, cod) for cod in tipos)
        instance.tipo_servico = resumo_tipos[:250]

        # Mantém compatibilidade com a FK principal `maquina`
        if maquinas_sel:
            if not instance.maquina_id or all(m.id != instance.maquina_id for m in maquinas_sel):
                instance.maquina = maquinas_sel[0]
        else:
            instance.maquina = None

        if commit:
            instance.save()
            instance.maquinas.set(maquinas_sel)

            if tipo_planta == TipoPlanta.USINA:
                usina_unica_id = None
                if usinas_sel:
                    usina_unica_id = usinas_sel[0].id
                else:
                    for m in maquinas_sel:
                        if m.usina_id:
                            usina_unica_id = m.usina_id
                            break
                instance.usinas.set([usina_unica_id] if usina_unica_id else [])
            else:
                instance.usinas.clear()

        return instance


# Alias para compatibilidade com o context_processors
RegistroOSForm = OrdemServicoForm


class RegistroClienteForm(forms.ModelForm):
    class Meta:
        model = Cliente
        fields = ["nome"]


class RegistroMaquinaForm(forms.ModelForm):
    class Meta:
        model = Maquina
        fields = ["numero_serie", "cliente"]
