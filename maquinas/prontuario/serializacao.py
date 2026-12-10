from __future__ import annotations

from typing import Any

from django import forms
from django.templatetags.static import static
from django.urls import reverse

from cadastros.models import (
    DadosConstrutivosBobina,
    DadosEstator,
    DadosGeometricosMaquina,
    DadosPerifericos,
    Maquina,
    MateriaisBobinagemRoebel,
    ResIsolamento,
)

from ..forms import (
    DadosBobinaForm,
    DadosEnsaiosForm,
    DadosEstatorForm,
    DadosGeometricosForm,
    DadosMaquinaForm,
    DadosPerifericosForm,
    MateriaisBobinagemRoebelForm,
)
from .bobinagem import calcular_bobinagem_dinamico
from .cabos_perifericos import _serializar_cabos_perifericos
from .comuns import _fmt_num, _get_contexto_bobina, _obter_ou_criar_bobinagem


def _serializar_campo(bound_field) -> dict[str, Any]:
    field = bound_field.field
    widget = field.widget
    raw_val = bound_field.value()

    if isinstance(field, forms.BooleanField):
        ftype = "checkbox"
        value: Any = bool(raw_val)
        display = "Sim" if value else "Não"
        options = None
        step = None
    elif isinstance(field, (forms.ModelChoiceField, forms.ChoiceField)):
        ftype = "select"
        value = "" if raw_val is None else str(raw_val)
        options = []
        display = "—"
        for opt_val, opt_label in bound_field.field.choices:
            opt_val_str = "" if opt_val is None else str(opt_val)
            opt_label_str = str(opt_label)
            if opt_val_str == "":
                continue
            options.append({"value": opt_val_str, "label": opt_label_str})
            if opt_val_str == value:
                display = opt_label_str
        step = None
    elif isinstance(widget, forms.Textarea):
        ftype = "textarea"
        value = "" if raw_val is None else str(raw_val)
        display = value if value else "—"
        options = None
        step = None
    elif isinstance(field, (forms.DecimalField, forms.FloatField, forms.IntegerField)):
        ftype = "number"
        value = "" if raw_val is None else str(raw_val)
        if raw_val is None or raw_val == "":
            display = "—"
        elif isinstance(field, forms.IntegerField):
            display = _fmt_num(raw_val, 0)
        else:
            display = _fmt_num(raw_val, 2)
        options = None
        step = "1" if isinstance(field, forms.IntegerField) else "any"
    elif isinstance(field, forms.DateField):
        ftype = "date"
        value = "" if raw_val is None else str(raw_val)
        display = value if value else "—"
        options = None
        step = None
    else:
        ftype = "text"
        value = "" if raw_val is None else str(raw_val)
        display = value if value else "—"
        options = None
        step = None

    legada = getattr(bound_field.form, "selecoes_legadas_incompativeis", {}).get(bound_field.name)
    if legada and ftype == "select" and value == legada["value"]:
        display = f"[Seleção legada incompatível] {legada['label']}"

    return {
        "name": bound_field.name,
        "label": str(field.label or bound_field.name),
        "type": ftype,
        "value": value,
        "display": display,
        "required": bool(field.required),
        "step": step,
        "selecao_legada": legada,
        "options": options,
    }


def _serializar_grupo(bound_fields, excluir: set[str] | None = None) -> list[dict[str, Any]]:
    excluir = excluir or set()
    return [_serializar_campo(bf) for bf in bound_fields if bf.name not in excluir]


def _serializar_secoes_bobinagem(
    mat_bob: MateriaisBobinagemRoebel, excluir: set[str]
) -> list[dict[str, Any]]:
    form = MateriaisBobinagemRoebelForm(instance=mat_bob)

    def campos(grupo):
        itens = _serializar_grupo(form.obter_grupo(grupo), excluir=excluir)
        if mat_bob.posicao == "unica":
            rotulos = {
                "isolacao_panqueca": "Isola\u00e7\u00e3o da Panqueca (etapa preliminar)",
                "isolacao_condutores": "Isola\u00e7\u00e3o entre espiras",
            }
        else:
            rotulos = {"isolacao_condutores": "Isola\u00e7\u00e3o da transposi\u00e7\u00e3o"}
        rotulos["isolacao_principal"] = "Isola\u00e7\u00e3o principal"
        rotulos["isolacao_entre_colunas"] = "Isola\u00e7\u00e3o entre colunas (Roebel)"
        for item in itens:
            if item["name"] in rotulos:
                item["label"] = rotulos[item["name"]]
        return itens

    return [
        {
            "id": "condutor_isolamento",
            "title": "Condutor e Isolamento",
            "subtitle": "Condutor principal, isolação de panqueca, condutores e principal.",
            "fields": campos(form.CONDUTOR_ISOLAMENTO),
        },
        {
            "id": "resinas",
            "title": "Resinas, Vernizes e Massas",
            "subtitle": "Consolidação, impregnação (CY), acabamento (F) e massas.",
            "fields": _serializar_grupo(form.obter_resinas(), excluir=excluir),
        },
        {
            "id": "condutivo",
            "title": "Proteção Condutiva (Parte Reta)",
            "subtitle": "Selecione fita ou verniz condutivo (apenas um material).",
            "fields": _serializar_grupo(form.obter_condutivo(), excluir=excluir),
        },
        {
            "id": "semicondutivo",
            "title": "Proteção Semicondutiva (Saída de Ranhura)",
            "subtitle": "Selecione fita ou verniz semicondutivo (apenas um material).",
            "fields": _serializar_grupo(form.obter_semicondutivo(), excluir=excluir),
        },
        {
            "id": "acabamento",
            "title": "Acabamento e Cadarços",
            "subtitle": "Fita de sacrifício, fibra de vidro, acabamento e antiaderente.",
            "fields": _serializar_grupo(form.obter_acabamento(), excluir=excluir),
        },
        {
            "id": "componentes",
            "title": "Componentes, Calços e Solda",
            "subtitle": "Calços, cunhagem, sensores, termorretrátil e solda/brasagem.",
            "fields": _serializar_grupo(form.obter_componentes(), excluir=excluir),
        },
        {
            "id": "parametros",
            "title": "Parâmetros de Sobreposição e Margem",
            "subtitle": "Sobreposições (%), sobressalentes e coeficiente de segurança.",
            "fields": campos(form.PARAMETROS),
        },
    ]


def _serializar_aba(maquina: Maquina, tab_id: str) -> dict[str, Any]:
    if tab_id == "dados_gerais":
        form = DadosMaquinaForm(instance=maquina)
        return {
            "id": "dados_gerais",
            "title": "Dados Gerais",
            "url": reverse("maquinas:home", args=[maquina.id]),
            "sections": [
                {
                    "id": "identificacao",
                    "title": "Identificação da Máquina",
                    "subtitle": "Cliente, instalação, número de série e classificação do ativo.",
                    "fields": _serializar_grupo(form.obter_identificacao()),
                },
                {
                    "id": "caracteristicas",
                    "title": "Características Nominais",
                    "subtitle": "Potência, tensão, corrente, frequência, polos e rotação.",
                    "fields": _serializar_grupo(form.obter_caracteristicas()),
                },
            ],
        }

    if tab_id == "estator":
        estator, _ = DadosEstator.objects.get_or_create(maquina=maquina)
        form = DadosEstatorForm(instance=estator)
        bobinado_fields = _serializar_grupo(
            form.obter_bobinado(),
            excluir={"numero_barras_fundo", "numero_barras_topo"},
        )
        if estator.tipo_bobina != "barra_roebel":
            bobinado_fields = [f for f in bobinado_fields if f["name"] != "tipo_construcao_roebel"]
        for field in bobinado_fields:
            if field["name"] == "tipo_bobinado" and estator.tipo_bobina == "barra_roebel":
                field["options"] = [o for o in (field.get("options") or []) if o["value"] != "cavalete"]

        nomes_presentes = {f["name"] for f in bobinado_fields}
        for extra_name in ("condutores_barra_fundo", "condutores_barra_topo"):
            if extra_name not in nomes_presentes and extra_name in form.fields:
                bobinado_fields.append(_serializar_campo(form[extra_name]))

        # Campo virtual único "Nº de barras" = soma de topo + fundo
        if estator.numero_barras_topo is not None or estator.numero_barras_fundo is not None:
            total_barras = int(estator.numero_barras_topo or 0) + int(
                estator.numero_barras_fundo or 0
            )
            total_barras_val = str(total_barras)
            total_barras_display = _fmt_num(total_barras, 0)
        else:
            total_barras_val = ""
            total_barras_display = "—"

        campo_total_barras = {
            "name": "numero_barras_total",
            "label": "Nº de barras",
            "type": "number",
            "value": total_barras_val,
            "display": total_barras_display,
            "required": False,
            "step": "2",
            "options": None,
        }
        # Posiciona logo após cor_estator
        idx_cor = next(
            (i for i, f in enumerate(bobinado_fields) if f["name"] == "cor_estator"),
            -1,
        )
        if idx_cor >= 0:
            bobinado_fields.insert(idx_cor + 1, campo_total_barras)
        else:
            bobinado_fields.append(campo_total_barras)

        bobinado_sec: dict[str, Any] = {
            "id": "bobinado",
            "title": "Dados do Bobinado",
            "subtitle": "Tipo de bobina/bobinado, espiras, ligações, sensores e barras.",
            "fields": bobinado_fields,
            "barras_toggle": {
                "field": "barras_topo_fundo_iguais",
                "value": bool(estator.barras_topo_fundo_iguais),
                "group_title": "Condutores por Barra (Topo e Fundo)",
                "pairs": [
                    {
                        "fundo": "condutores_barra_fundo",
                        "topo": "condutores_barra_topo",
                        "label_igual": "Nº de condutores por barra",
                        "label_fundo": "Nº de condutores por barra",
                        "label_topo": "Nº de condutores por barra",
                    },
                ],
            },
        }

        return {
            "id": "estator",
            "title": "Estator",
            "url": reverse("maquinas:estator", args=[maquina.id]),
            "barras_topo_fundo_iguais": bool(estator.barras_topo_fundo_iguais),
            "sections": [
                bobinado_sec,
                {
                    "id": "nucleo",
                    "title": "Núcleo Magnético",
                    "subtitle": "Dimensões do pacote magnético, canais de ventilação e entreferro.",
                    "fields": _serializar_grupo(form.obter_nucleo()),
                },
            ],
        }

    if tab_id == "perifericos":
        perif, _ = DadosPerifericos.objects.get_or_create(maquina=maquina)
        form = DadosPerifericosForm(instance=perif)
        return {
            "id": "perifericos",
            "title": "Periféricos",
            "url": reverse("maquinas:perifericos", args=[maquina.id]),
            "sections": [
                {
                    "id": "aro",
                    "title": "Aro de Amarração",
                    "subtitle": "Dimensões e características do aro de sustentação das cabeças de bobina.",
                    "fields": _serializar_grupo(form.obter_aro()),
                },
                {
                    "id": "calco",
                    "title": "Calços",
                    "subtitle": "Quantidades e especificações de calços periféricos.",
                    "fields": _serializar_grupo(form.obter_n_calco()),
                },
                {
                    "id": "obs_calco",
                    "title": "Observações dos Calços",
                    "subtitle": "Notas construtivas e de montagem dos calços.",
                    "fields": _serializar_grupo(form.obter_obs_calco()),
                },
                {
                    "id": "inferior",
                    "title": "Parte Inferior",
                    "subtitle": "Componentes e medidas da extremidade inferior.",
                    "fields": _serializar_grupo(form.obter_inferior()),
                    "cable_groups": _serializar_cabos_perifericos(perif),
                },
            ],
        }

    if tab_id == "geometricos":
        geo, _ = DadosGeometricosMaquina.objects.get_or_create(maquina=maquina)
        tipo_bobina, _, _ = _get_contexto_bobina(maquina)
        form = DadosGeometricosForm(instance=geo)
        eh_roebel = tipo_bobina != "multiespiras"

        ranhura_img_map = {
            "ranhura1": static("operacao/img/ranhura_1.png"),
            "ranhura2": static("operacao/img/ranhura_2.png"),
            "ranhura3": static("operacao/img/ranhura_3.png"),
        }
        ranhura_img_atual = ranhura_img_map.get(
            geo.tipo_ranhura or "ranhura1",
            ranhura_img_map["ranhura1"],
        )

        ranhura_fields = _serializar_grupo(form.obter_ranhura())
        if "tipo_ranhura" in form.fields and not any(f["name"] == "tipo_ranhura" for f in ranhura_fields):
            ranhura_fields.insert(0, _serializar_campo(form["tipo_ranhura"]))

        calco_fields = _serializar_grupo(form.obter_calco())
        if "tipo_calco" in form.fields and not any(f["name"] == "tipo_calco" for f in calco_fields):
            calco_fields.insert(0, _serializar_campo(form["tipo_calco"]))

        bobina_fields = _serializar_grupo(form.obter_bobina())
        if eh_roebel:
            for topo_name in (
                "bobina_topo_e",
                "bobina_topo_f",
                "bobina_topo_g",
                "bobina_topo_h",
            ):
                if topo_name in form.fields and not any(f["name"] == topo_name for f in bobina_fields):
                    bobina_fields.append(_serializar_campo(form[topo_name]))

        condutor_fields = _serializar_grupo(form.obter_condutor())
        if eh_roebel:
            for topo_name in (
                "condutor_topo_e",
                "condutor_topo_f",
                "condutor_topo_E_iso",
                "condutor_topo_F_iso",
            ):
                if topo_name in form.fields and not any(f["name"] == topo_name for f in condutor_fields):
                    condutor_fields.append(_serializar_campo(form[topo_name]))

        bobina_sec: dict[str, Any] = {
            "id": "bobina",
            "title": "Seção da Bobina",
            "subtitle": "Dimensões externas e isolação da seção da bobina.",
            "image_url": static("operacao/img/secao_bobina.png"),
            "image_alt": "Desenho de referência da seção da bobina",
            "fields": bobina_fields,
        }
        if eh_roebel:
            bobina_sec["barras_toggle"] = {
                "field": "secao_bobina_iguais",
                "value": bool(geo.secao_bobina_iguais),
                "group_title": "Barra (Topo e Fundo)",
                "pairs": [
                    {"fundo": "bobina_e", "topo": "bobina_topo_e", "label_igual": "E", "label_fundo": "E", "label_topo": "E"},
                    {"fundo": "bobina_f", "topo": "bobina_topo_f", "label_igual": "F", "label_fundo": "F", "label_topo": "F"},
                    {"fundo": "bobina_g", "topo": "bobina_topo_g", "label_igual": "G", "label_fundo": "G", "label_topo": "G"},
                    {"fundo": "bobina_h", "topo": "bobina_topo_h", "label_igual": "H", "label_fundo": "H", "label_topo": "H"},
                ],
            }

        condutor_sec: dict[str, Any] = {
            "id": "condutor",
            "title": "Seção do Condutor",
            "subtitle": "Geometria do fio/barra condutora e camadas.",
            "image_url": static("operacao/img/secao_condutor.png"),
            "image_alt": "Desenho de referência da seção do condutor",
            "fields": condutor_fields,
        }
        if eh_roebel:
            condutor_sec["barras_toggle"] = {
                "field": "secao_condutor_iguais",
                "value": bool(geo.secao_condutor_iguais),
                "group_title": "Barra (Topo e Fundo)",
                "pairs": [
                    {"fundo": "condutor_e", "topo": "condutor_topo_e", "label_igual": "e", "label_fundo": "e", "label_topo": "e"},
                    {"fundo": "condutor_f", "topo": "condutor_topo_f", "label_igual": "f", "label_fundo": "f", "label_topo": "f"},
                    {"fundo": "condutor_E_iso", "topo": "condutor_topo_E_iso", "label_igual": "E", "label_fundo": "E", "label_topo": "E"},
                    {"fundo": "condutor_F_iso", "topo": "condutor_topo_F_iso", "label_igual": "F", "label_fundo": "F", "label_topo": "F"},
                ],
            }

        return {
            "id": "geometricos",
            "title": "Geométricos",
            "url": reverse("maquinas:geometricos", args=[maquina.id]),
            "sections": [
                {
                    "id": "ranhura",
                    "title": "Ranhuras",
                    "subtitle": "Dimensões geométricas da ranhura do estator.",
                    "image_url": ranhura_img_atual,
                    "image_alt": "Desenho de referência da ranhura",
                    "image_selector_field": "tipo_ranhura",
                    "image_map": ranhura_img_map,
                    "fields": ranhura_fields,
                },
                bobina_sec,
                condutor_sec,
                {
                    "id": "calco_geo",
                    "title": "Seção dos Calços",
                    "subtitle": "Dimensões de cunhas e calços de ranhura.",
                    "image_url": static("operacao/img/calco_1.png"),
                    "image_alt": "Desenho de referência da seção dos calços",
                    "fields": calco_fields,
                },
            ],
        }

    if tab_id == "construtivos":
        bob, _ = DadosConstrutivosBobina.objects.get_or_create(maquina=maquina)
        tipo_bobina, tipo_bobinado, _ = _get_contexto_bobina(maquina)
        form = DadosBobinaForm(instance=bob)

        eh_roebel = tipo_bobina != "multiespiras"

        if eh_roebel:
            img_croqui = static(
                "operacao/img/croqui_roebel_ondulado.png"
                if tipo_bobinado == "ondulado"
                else "operacao/img/croqui_roebel_imbricado.png"
            )
            img_amarracao = static(
                "operacao/img/amarracao_roebel_ondulado.png"
                if tipo_bobinado == "ondulado"
                else "operacao/img/amarracao_roebel_imbricado.png"
            )
        else:
            img_croqui = static("operacao/img/croqui_multiespiras.png")
            img_amarracao = static("operacao/img/amarracao_multiespiras.png")

        sections: list[dict[str, Any]] = []

        if eh_roebel:
            roebel_fields = []
            for fname in (
                "fundo_a",
                "fundo_b",
                "fundo_c",
                "fundo_d",
                "fundo_l",
                "topo_a",
                "topo_b",
                "topo_c",
                "topo_d",
                "topo_l",
            ):
                if fname in form.fields:
                    roebel_fields.append(_serializar_campo(form[fname]))

            sections.append(
                {
                    "id": "barras_roebel",
                    "title": "Barras Roebel (Fundo / Topo)",
                    "subtitle": "Cabeceiras, pontas expostas e parte reta das barras.",
                    "image_url": img_croqui,
                    "image_alt": "Croqui construtivo de barra Roebel",
                    "fields": roebel_fields,
                    "barras_toggle": {
                        "field": "barras_topo_fundo_iguais",
                        "value": bool(bob.barras_topo_fundo_iguais),
                        "group_title": "Barra (Topo e Fundo)",
                        "pairs": [
                            {
                                "fundo": "fundo_a",
                                "topo": "topo_a",
                                "label_igual": "* Barra - Cabeceira superior A (mm)",
                                "label_fundo": "Cabeceira superior A (mm)",
                                "label_topo": "Cabeceira superior A (mm)",
                            },
                            {
                                "fundo": "fundo_b",
                                "topo": "topo_b",
                                "label_igual": "* Barra - Cabeceira inferior B (mm)",
                                "label_fundo": "Cabeceira inferior B (mm)",
                                "label_topo": "Cabeceira inferior B (mm)",
                            },
                            {
                                "fundo": "fundo_c",
                                "topo": "topo_c",
                                "label_igual": "* Barra - Ponta exposta inferior C (mm)",
                                "label_fundo": "Ponta exposta inferior C (mm)",
                                "label_topo": "Ponta exposta inferior C (mm)",
                            },
                            {
                                "fundo": "fundo_d",
                                "topo": "topo_d",
                                "label_igual": "* Barra - Ponta exposta superior D (mm)",
                                "label_fundo": "Ponta exposta superior D (mm)",
                                "label_topo": "Ponta exposta superior D (mm)",
                            },
                            {
                                "fundo": "fundo_l",
                                "topo": "topo_l",
                                "label_igual": "* Barra - Comprimento parte reta L (mm)",
                                "label_fundo": "Comprimento parte reta L (mm)",
                                "label_topo": "Comprimento parte reta L (mm)",
                            },
                        ],
                    },
                }
            )
        else:
            sections.append(
                {
                    "id": "croqui",
                    "title": "Croqui",
                    "subtitle": "Cotas do croqui construtivo da bobina multiespiras.",
                    "image_url": img_croqui,
                    "image_alt": "Croqui construtivo de bobina multiespiras",
                    "fields": _serializar_grupo(form.obter_croqui()),
                }
            )

        sections.extend(
            [
                {
                    "id": "amarracao",
                    "title": "Amarração",
                    "subtitle": "Cotas de amarração A1/A2, B1/B2, C1/C2 e D1/D2.",
                    "image_url": img_amarracao,
                    "image_alt": "Desenho de referência de amarração",
                    "fields": _serializar_grupo(form.obter_amarracao()),
                },
                {
                    "id": "configuracao",
                    "title": "Configuração",
                    "subtitle": "Cotas de configuração A1/A2, B1/B2, C1/C2 e D1/D2.",
                    "image_url": static("operacao/img/configuracao.png"),
                    "image_alt": "Desenho de referência de configuração",
                    "fields": _serializar_grupo(form.obter_configuracao()),
                },
                {
                    "id": "montada",
                    "title": "Bobina Montada",
                    "subtitle": "Dimensões finais da bobina montada no estator.",
                    "image_url": static("operacao/img/montada.png"),
                    "image_alt": "Desenho de referência da bobina montada",
                    "fields": _serializar_grupo(form.obter_montada()),
                },
            ]
        )

        return {
            "id": "construtivos",
            "title": "Construtivos",
            "url": reverse("maquinas:construtivos", args=[maquina.id]),
            "barras_topo_fundo_iguais": bool(bob.barras_topo_fundo_iguais),
            "sections": sections,
        }

    if tab_id == "ensaios":
        ens, _ = ResIsolamento.objects.get_or_create(maquina=maquina)
        form = DadosEnsaiosForm(instance=ens)
        return {
            "id": "ensaios",
            "title": "Ensaios",
            "url": reverse("maquinas:ensaios", args=[maquina.id]),
            "sections": [
                {
                    "id": "parte1",
                    "title": "Resistência de Isolamento — Parte 1",
                    "subtitle": "Condições de ensaio e medições iniciais.",
                    "fields": _serializar_grupo(form.obter_parte1()),
                },
                {
                    "id": "parte2",
                    "title": "Resistência de Isolamento — Parte 2",
                    "subtitle": "Índices de polarização, absorção e observações.",
                    "fields": _serializar_grupo(form.obter_parte2()),
                },
            ],
        }

    if tab_id == "bobinagem":
        tipo_bobina, _, barras_iguais = _get_contexto_bobina(maquina)

        if tipo_bobina == "multiespiras":
            mat_unica = _obter_ou_criar_bobinagem(maquina, "unica")
            excluir = {
                "condutor_topo",
                "pavio_central",
                "isolacao_entre_colunas",
                "comprimento_transposicao_mm",
                "n_transposicao",
            }
            secoes_unica = _serializar_secoes_bobinagem(mat_unica, excluir)
            return {
                "id": "bobinagem",
                "title": "Bobinagem",
                "url": reverse("maquinas:bobinagem_roebel", args=[maquina.id]),
                "bobinagem_mode": "unica",
                "sections": secoes_unica,
                "bobinagem_positions": [
                    {
                        "posicao": "unica",
                        "title": "Materiais de Bobinagem",
                        "sections": secoes_unica,
                        "copiar_topo_campos": {},
                    }
                ],
            }

        mat_topo = _obter_ou_criar_bobinagem(maquina, "topo")
        mat_fundo = _obter_ou_criar_bobinagem(maquina, "fundo")
        excluir_roebel = {
            "condutor_topo",
            "isolacao_panqueca",
            "sobreposicao_iso_panqueca",
        }
        secoes_topo = _serializar_secoes_bobinagem(mat_topo, excluir_roebel)
        secoes_fundo = _serializar_secoes_bobinagem(mat_fundo, excluir_roebel)

        if barras_iguais:
            # Monta visão compartilhada única: se topo e fundo divergirem, não escolhe lado silenciosamente
            secoes_compartilhadas: list[dict[str, Any]] = []
            for sec_t, sec_f in zip(secoes_topo, secoes_fundo):
                campos_f_por_nome = {f["name"]: f for f in sec_f["fields"]}
                campos_comp: list[dict[str, Any]] = []
                for ft in sec_t["fields"]:
                    ff = campos_f_por_nome.get(ft["name"])
                    val_t = ft["value"]
                    val_f = ff["value"] if ff else ""
                    if val_t != val_f:
                        campos_comp.append(
                            {
                                **ft,
                                "value": "",
                                "display": "—",
                                "divergente": True,
                                "divergencia_msg": "Topo e Fundo possuem valores diferentes — selecione o valor comum para salvar nos dois.",
                            }
                        )
                    else:
                        campos_comp.append(ft)
                secoes_compartilhadas.append({**sec_t, "fields": campos_comp})

            return {
                "id": "bobinagem",
                "title": "Bobinagem",
                "url": reverse("maquinas:bobinagem_roebel", args=[maquina.id]),
                "bobinagem_mode": "iguais",
                "sections": secoes_compartilhadas,
                "bobinagem_positions": [
                    {
                        "posicao": "compartilhada",
                        "title": "Materiais de Bobinagem (Topo e Fundo Iguais)",
                        "sections": secoes_compartilhadas,
                        "copiar_topo_campos": {},
                    }
                ],
            }

        return {
            "id": "bobinagem",
            "title": "Bobinagem",
            "url": reverse("maquinas:bobinagem_roebel", args=[maquina.id]),
            "bobinagem_mode": "separadas",
            "sections": secoes_topo,
            "bobinagem_positions": [
                {
                    "posicao": "topo",
                    "title": "Barra de Topo",
                    "sections": secoes_topo,
                    "copiar_topo_campos": {},
                },
                {
                    "posicao": "fundo",
                    "title": "Barra de Fundo",
                    "sections": secoes_fundo,
                    "copiar_topo_campos": dict(mat_fundo.copiar_topo_campos or {}),
                },
            ],
        }

    raise ValueError(f"Aba desconhecida: {tab_id}")


def serializar_prontuario_completo(maquina: Maquina, active_tab: str) -> dict[str, Any]:
    tab_ids = [
        "dados_gerais",
        "estator",
        "perifericos",
        "geometricos",
        "construtivos",
        "ensaios",
        "bobinagem",
    ]
    tabs = [_serializar_aba(maquina, tid) for tid in tab_ids]
    return {
        "maquina": {
            "id": maquina.id,
            "numero_serie": maquina.numero_serie,
            "cliente_nome": maquina.cliente.nome if maquina.cliente else "",
            "usina_nome": maquina.usina.nome if maquina.usina else (maquina.unidade_fabril or ""),
            "potencia_kva": float(maquina.potencia_kva) if maquina.potencia_kva is not None else None,
            "tensao_v": float(maquina.tensao_v) if maquina.tensao_v is not None else None,
        },
        "active_tab": active_tab,
        "tabs": tabs,
        "bobinagem_calculos": calcular_bobinagem_dinamico(maquina),
        "urls": {
            "lista_maquinas": reverse("maquinas:lista"),
            "lista_os": reverse("maquinas:lista_os", args=[maquina.id]),
            "ir_calculos": reverse("maquinas:ir_calculos", args=[maquina.id]),
            "api_salvar_secao": reverse("maquinas:api_prontuario_salvar", args=[maquina.id]),
            "api_calcular_bobinagem": reverse("maquinas:api_bobinagem_calcular", args=[maquina.id]),
        },
    }
