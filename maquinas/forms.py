from django import forms
from django.db.models import Q
from cadastros.models import (
    Cliente,
    DadosConstrutivosBobina,
    DadosEstator,
    DadosGeometricosMaquina,
    DadosPerifericos,
    Maquina,
    MateriaisBobinagemRoebel,
    OrdemServico,
    ResIsolamento,
    UnidadeGeradora,
    Usinas,
)


class DadosEstatorForm(forms.ModelForm):
    BOBINADO = [
        "tipo_bobina",
        "tipo_bobinado",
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
                field.widget.attrs.update({
                    "step": "0.01"
                })

            elif isinstance(field, forms.IntegerField):
                field.widget.attrs.update({
                    "step": "1",
                    "min": "0"
                })

    def obter_grupo(self, grupo):
        return [
            self[campo]
            for campo in grupo
        ]

    def obter_bobinado(self):
        return self.obter_grupo(self.BOBINADO)

    def obter_nucleo(self):
        return self.obter_grupo(self.NUCLEO)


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
                field.widget.attrs.update({
                    "step": "0.01"
                })

            elif isinstance(field, forms.IntegerField):
                field.widget.attrs.update({
                    "step": "1",
                    "min": "0"
                })

        for campo, label in self.LABELS.items():
            if campo in self.fields:
                self.fields[campo].label = label

    def obter_grupo(self, grupo):
        return [
            self[campo]
            for campo in grupo
            if campo in self.fields
        ]

    def obter_ranhura(self):
        return self.obter_grupo(self.RANHURA)

    def obter_bobina(self):
        return self.obter_grupo(self.BOBINA)

    def obter_condutor(self):
        return self.obter_grupo(self.CONDUTOR)

    def obter_calco(self):
        return self.obter_grupo(self.CALCO)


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
                field.widget.attrs.update({
                    "step": "0.01"
                })

            elif isinstance(field, forms.IntegerField):
                field.widget.attrs.update({
                    "step": "1",
                    "min": "0"
                })

        for campo in self.OBS_CALCO:
            if campo in self.fields:
                self.fields[campo].widget = forms.Textarea(attrs={"rows": 2, "class": "form-control"})

        for campo, label in self.LABELS.items():
            if campo in self.fields:
                self.fields[campo].label = label

    def obter_grupo(self, grupo):
        return [
            self[campo]
            for campo in grupo
            if campo in self.fields
        ]

    def obter_aro(self):
        return self.obter_grupo(self.ARO)

    def obter_n_calco(self):
        return self.obter_grupo(self.N_CALCO)

    def obter_obs_calco(self):
        return self.obter_grupo(self.OBS_CALCO)

    def obter_inferior(self):
        return self.obter_grupo(self.INFERIOR)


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


class DadosBobinaForm(forms.ModelForm):
    CROQUI = [
        "croqui_j",
        "croqui_g",
        "croqui_k",
        "croqui_h",
        "croqui_l",
        "croqui_i",
        "croqui_ponta",
    ]

    AMARRACAO = [
        "amarracao_a1",
        "amarracao_b1",
        "amarracao_c1",
        "amarracao_d1",
        "amarracao_a2",
        "amarracao_b2",
        "amarracao_c2",
        "amarracao_d2",
    ]

    CONFIGURACAO = [
        "configuracao_a1",
        "configuracao_b1",
        "configuracao_c1",
        "configuracao_d1",
        "configuracao_a2",
        "configuracao_b2",
        "configuracao_c2",
        "configuracao_d2",
    ]

    MONTADA = [
        "montada_a",
        "montada_b",
        "montada_c",
        "montada_d",
        "montada_e1",
        "montada_e2",
        "montada_f",
        "montada_f_sem_isolacao",
    ]

    LABELS = {
        # croqui
        "croqui_g": "g",
        "croqui_j": "G",
        "croqui_h": "h",
        "croqui_k": "H",
        "croqui_i": "i",
        "croqui_l": "I",
        "croqui_ponta": "Comprimento da ponta",

        # amarracao
        "amarracao_a1": "a1",
        "amarracao_b1": "b1",
        "amarracao_c1": "c1",
        "amarracao_d1": "d1",
        "amarracao_a2": "a2",
        "amarracao_b2": "b2",
        "amarracao_c2": "c2",
        "amarracao_d2": "d2",

        # configuracao
        "configuracao_a1": "a1",
        "configuracao_b1": "b1",
        "configuracao_c1": "c1",
        "configuracao_d1": "d1",
        "configuracao_a2": "a2",
        "configuracao_b2": "b2",
        "configuracao_c2": "c2",
        "configuracao_d2": "d2",

        # Montada
        "montada_a": "a",
        "montada_b": "b",
        "montada_c": "c",
        "montada_d": "d",
        "montada_e1": "e1",
        "montada_e2": "e2",
        "montada_f": "f",
        "montada_f_sem_isolacao": "f (sem isolação)",
    }

    CROQUI_ROEBEL_FUNDO = ["fundo_a", "fundo_b", "fundo_c", "fundo_d", "fundo_l"]
    CROQUI_ROEBEL_TOPO = ["topo_a", "topo_b", "topo_c", "topo_d", "topo_l"]

    def obter_croqui_roebel_fundo(self):
        return self.obter_grupo(self.CROQUI_ROEBEL_FUNDO)

    def obter_croqui_roebel_topo(self):
        return self.obter_grupo(self.CROQUI_ROEBEL_TOPO)

    class Meta:
        model = DadosConstrutivosBobina
        exclude = ["maquina"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        for field in self.fields.values():
            if isinstance(field.widget, forms.Select):
                field.widget.attrs.update({"class": "form-select"})
            else:
                field.widget.attrs.update({"class": "form-control"})

            if isinstance(field, forms.DecimalField):
                field.widget.attrs.update({
                    "step": "0.01"
                })

            elif isinstance(field, forms.IntegerField):
                field.widget.attrs.update({
                    "step": "1",
                    "min": "0"
                })

        for campo, label in self.LABELS.items():
            if campo in self.fields:
                self.fields[campo].label = label

    def obter_grupo(self, grupo):
        return [
            self[campo]
            for campo in grupo
            if campo in self.fields
        ]

    def obter_croqui(self):
        return self.obter_grupo(self.CROQUI)

    def obter_amarracao(self):
        return self.obter_grupo(self.AMARRACAO)

    def obter_configuracao(self):
        return self.obter_grupo(self.CONFIGURACAO)

    def obter_montada(self):
        return self.obter_grupo(self.MONTADA)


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
                field.widget.attrs.update({
                    "step": "0.01"
                })

            elif isinstance(field, forms.IntegerField):
                field.widget.attrs.update({
                    "step": "1",
                    "min": "0"
                })

    def obter_grupo(self, grupo):
        return [
            self[campo]
            for campo in grupo
        ]

    def obter_parte1(self):
        return self.obter_grupo(self.PARTE1)

    def obter_parte2(self):
        return self.obter_grupo(self.PARTE2)


class MateriaisBobinagemRoebelForm(forms.ModelForm):
    CONDUTOR_ISOLAMENTO = [
        "condutor",
        "condutor_topo",
        "isolacao_panqueca",
        "isolacao_condutores",
        "isolacao_principal",
        "isolacao_antiaderente",
    ]

    RESINAS = [
        "consolidacao_condutores",
        "resina_impregnacao",
        "resina_acabamento",
        "massa_enchimento",
        "massa_condutiva",
    ]

    CONDUTIVO = [
        "protecao_condutiva_tipo",
        "verniz_condutivo",
        "fita_condutiva",
    ]

    SEMICONDUTIVO = [
        "protecao_semicondutiva_tipo",
        "verniz_semicondutivo",
        "fita_semicondutiva",
    ]

    ACABAMENTO = [
        "fita_sacrificio",
        "cadarco_fibra_vidro",
        "fita_acabamento",
        "termorretratil",
        "pavio_central",
        "aros_amarracao",
    ]

    COMPONENTES = [
        "material_solda",
        "calcos_radiais",
        "calcos_tangenciais",
        "conexoes",
        "barramentos_ligacao",
        "cunhagem",
        "sensor",
    ]

    PARAMETROS = [
        "sobreposicao_iso_principal",
        "sobreposicao_semicondutiva",
        "comprimento_semicondutiva_cabeceira_mm",
        "sobreposicao_fibra_vidro",
        "sobressalente_bobinas",
        "coeficiente_seguranca_bobinas",
    ]

    class Meta:
        model = MateriaisBobinagemRoebel
        exclude = ["maquina", "posicao", "copiar_topo_campos"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        for nome, field in self.fields.items():
            if isinstance(field, forms.ModelChoiceField):
                field.widget.attrs.update({"class": "form-select"})
                atual_id = getattr(self.instance, f"{nome}_id", None) if self.instance and self.instance.pk else None
                filtro = Q(ativo=True) | Q(pk=atual_id) if atual_id else Q(ativo=True)
                field.queryset = field.queryset.filter(filtro).order_by(
                    "codigo_material", "nome"
                )
            else:
                field.widget.attrs.update({"class": "form-control"})
                if isinstance(field, forms.DecimalField):
                    field.widget.attrs.update({"step": "0.01"})

    def obter_grupo(self, grupo):
        return [
            self[campo]
            for campo in grupo
            if campo in self.fields
        ]

    def obter_condutor_isolamento(self):
        return self.obter_grupo(self.CONDUTOR_ISOLAMENTO)

    def obter_resinas(self):
        return self.obter_grupo(self.RESINAS)

    def obter_condutivo(self):
        return self.obter_grupo(self.CONDUTIVO)

    def obter_semicondutivo(self):
        return self.obter_grupo(self.SEMICONDUTIVO)

    def obter_acabamento(self):
        return self.obter_grupo(self.ACABAMENTO)

    def obter_componentes(self):
        return self.obter_grupo(self.COMPONENTES)

    def obter_parametros(self):
        return self.obter_grupo(self.PARAMETROS)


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