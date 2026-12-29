from django import forms

from cadastros.models import DadosConstrutivosBobina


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
        "topo_desloc_radial": "Deslocamento radial de Topo (mm)",
        "fundo_desloc_radial": "Deslocamento radial de Fundo (mm)",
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
    CAMPO_COMPRIMENTO_TOTAL_ROEBEL = "comprimento_total_roebel_mm"
    MEDIDAS_ROEBEL_VALIDADAS = {
        CAMPO_COMPRIMENTO_TOTAL_ROEBEL, *DadosConstrutivosBobina.COTAS_CURVAS_ROEBEL,
    }

    def pares_croqui_roebel(self):
        for fundo, topo in zip(self.CROQUI_ROEBEL_FUNDO, self.CROQUI_ROEBEL_TOPO, strict=True):
            rotulo = self.fields[fundo].label.removeprefix("Fundo - ")
            yield {
                "fundo": fundo, "topo": topo,
                "label_igual": f"* Barra - {rotulo}",
                "label_fundo": rotulo, "label_topo": rotulo,
            }

    def obter_croqui_roebel_fundo(self):
        return self.obter_grupo(self.CROQUI_ROEBEL_FUNDO)

    def obter_croqui_roebel_topo(self):
        return self.obter_grupo(self.CROQUI_ROEBEL_TOPO)

    class Meta:
        model = DadosConstrutivosBobina
        exclude = ["maquina", *DadosConstrutivosBobina.COTAS_CURVAS_ROEBEL_LEGADAS]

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

    def obter_croqui(self):
        return self.obter_grupo(self.CROQUI)

    def obter_amarracao(self):
        return self.obter_grupo(self.AMARRACAO)

    def obter_configuracao(self):
        return self.obter_grupo(self.CONFIGURACAO)

    def obter_montada(self):
        return self.obter_grupo(self.MONTADA)
