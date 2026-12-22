from django import forms
from django.db.models import Q

from cadastros.models import MateriaisBobinagemRoebel
from materiais.services.finalidades_service import (
    MAPA_FINALIDADES_CAMPO_TECNICO,
    descrever_incompatibilidade,
    ids_compativeis_para_campo,
    material_compativel_com_campo,
    obter_finalidades_efetivas,
)


class MateriaisBobinagemRoebelForm(forms.ModelForm):
    CONDUTOR_ISOLAMENTO = [
        "condutor",
        "condutor_topo",
        "isolacao_panqueca",
        "isolacao_condutores",
        "isolacao_entre_colunas",
        "isolacao_principal",
        "isolacao_antiaderente",
        "protecao_forma_sem_adesivo",
    ]

    RESINAS = [
        "consolidacao_condutores",
        "resina_impregnacao",
        "resina_acabamento",
        "tinta_acabamento",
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
        "lamina_solda",
        "calcos_radiais",
        "calcos_tangenciais",
        "conexoes",
        "barramentos_ligacao",
        "cunhagem",
        "sensor",
    ]

    PARAMETROS = [
        "sobreposicao_iso_principal",
        "sobreposicao_iso_panqueca",
        "comprimento_transposicao_mm",
        "n_transposicao",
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
        self.selecoes_legadas_incompativeis: dict[str, dict] = {}
        posicao = getattr(self.instance, "posicao", None) or MateriaisBobinagemRoebel.Posicao.TOPO

        for nome, field in self.fields.items():
            if isinstance(field, forms.ModelChoiceField):
                field.widget.attrs.update({"class": "form-select"})
                atual_id = getattr(self.instance, f"{nome}_id", None) if self.instance and self.instance.pk else None

                if nome in MAPA_FINALIDADES_CAMPO_TECNICO:
                    ativos_qs = field.queryset.filter(ativo=True).order_by("codigo_material", "nome")
                    ids_validos = ids_compativeis_para_campo(ativos_qs, nome, posicao=posicao)

                    if atual_id:
                        atual_obj = field.queryset.filter(pk=atual_id).first()
                        if atual_obj is not None:
                            if material_compativel_com_campo(atual_obj, nome, posicao=posicao):
                                if atual_id not in ids_validos:
                                    ids_validos.append(atual_id)
                            else:
                                self.selecoes_legadas_incompativeis[nome] = {
                                    "id": atual_obj.id,
                                    "value": str(atual_obj.id),
                                    "label": str(atual_obj),
                                    "codigo": getattr(atual_obj, "codigo_material", "") or "",
                                    "nome": getattr(atual_obj, "nome", str(atual_obj)),
                                    "finalidades": sorted(obter_finalidades_efetivas(atual_obj)),
                                    "mensagem": descrever_incompatibilidade(atual_obj, nome, posicao=posicao),
                                }

                    field.queryset = field.queryset.filter(pk__in=ids_validos).order_by(
                        "codigo_material", "nome"
                    )
                    if nome == "protecao_forma_sem_adesivo":
                        field.queryset = field.queryset.filter(adesivado=False)
                elif nome == "tinta_acabamento":
                    from materiais.models import ResinaVerniz
                    permitidas = {ResinaVerniz.Finalidade.ACABAMENTO, ResinaVerniz.Finalidade.CONSOLIDACAO}
                    ids_validos = [
                        material.pk for material in field.queryset
                        if set(getattr(material, "finalidades", []) or []) & permitidas
                    ]
                    field.queryset = field.queryset.filter(pk__in=ids_validos).order_by(
                        "codigo_material", "nome"
                    )
                else:
                    filtro = Q(ativo=True) | Q(pk=atual_id) if atual_id else Q(ativo=True)
                    field.queryset = field.queryset.filter(filtro).order_by(
                        "codigo_material", "nome"
                    )
            else:
                field.widget.attrs.update({"class": "form-control"})
                if isinstance(field, forms.DecimalField):
                    field.widget.attrs.update({"step": "0.01"})

    def obter_grupo(self, grupo):
        return [self[campo] for campo in grupo if campo in self.fields]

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
