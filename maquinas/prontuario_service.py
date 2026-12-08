from __future__ import annotations

from decimal import Decimal
from typing import Any

from django import forms
from django.db import models, transaction
from django.templatetags.static import static
from django.urls import reverse

from cadastros.models import (
    DadosConstrutivosBobina,
    DadosEstator,
    DadosGeometricosMaquina,
    CaboPeriferico,
    DadosPerifericos,
    Maquina,
    MateriaisBobinagemRoebel,
    ResIsolamento,
)
from calculos.calculos.compilador import CompiladorCalculos

from .forms import (
    DadosBobinaForm,
    DadosEnsaiosForm,
    DadosEstatorForm,
    DadosGeometricosForm,
    DadosMaquinaForm,
    DadosPerifericosForm,
    MateriaisBobinagemRoebelForm,
)

MATERIAIS_BOBINAGEM_POR_TIPO = (
    ("protecao_condutiva_tipo", "verniz_condutivo", "fita_condutiva"),
    ("protecao_semicondutiva_tipo", "verniz_semicondutivo", "fita_semicondutiva"),
)


def _fmt_num(val: Any, casas: int = 2) -> str:
    if val is None or val == "":
        return "—"
    try:
        num = float(val)
    except (TypeError, ValueError):
        return str(val)
    if casas == 0:
        return f"{num:,.0f}".replace(",", ".")
    texto = f"{num:,.{casas}f}".replace(",", "X").replace(".", ",").replace("X", ".")
    if "," in texto:
        texto = texto.rstrip("0").rstrip(",")
    return texto


def _serializar_cabos_perifericos(perif: DadosPerifericos) -> dict[str, list[dict[str, Any]]]:
    grupos = {"barra_terminal": [], "fora_carcaca": []}
    for cabo in perif.cabos.all():
        grupos[cabo.tipo].append({
            "numero": cabo.numero,
            "descricao": cabo.descricao,
            "comprimento": "" if cabo.comprimento is None else str(cabo.comprimento),
            "quantidade": cabo.quantidade,
        })
    return grupos


def _validar_cabos_perifericos(perif: DadosPerifericos, dados: Any):
    tipos = ("barra_terminal", "fora_carcaca")
    if not isinstance(dados, dict) or any(not isinstance(dados.get(tipo), list) for tipo in tipos):
        return None, {"cabos": ["Informe listas v?lidas para os dois grupos de cabos."]}

    perif = DadosPerifericos.objects.select_for_update().get(pk=perif.pk)
    existentes = {
        tipo: {c.numero: c for c in CaboPeriferico.objects.filter(dados_perifericos=perif, tipo=tipo)}
        for tipo in tipos
    }
    preparados: dict[str, list[dict[str, Any]]] = {}
    erros: dict[str, list[str]] = {}
    for tipo in tipos:
        preparados[tipo] = []
        usados: set[int] = set()
        proximo = max(existentes[tipo], default=0) + 1
        for indice, item in enumerate(dados[tipo], start=1):
            prefixo = f"cabos.{tipo}.{indice}"
            if not isinstance(item, dict):
                erros[prefixo] = ["Registro inv?lido."]
                continue
            numero_raw = item.get("numero")
            if numero_raw in ("", None):
                numero = proximo
                proximo += 1
            else:
                try:
                    numero = int(numero_raw)
                except (TypeError, ValueError):
                    erros[prefixo + ".numero"] = ["N?mero de registro inv?lido."]
                    continue
                if numero <= 0 or numero not in existentes[tipo]:
                    erros[prefixo + ".numero"] = ["Registro n?o encontrado."]
                    continue
            if numero in usados:
                erros[prefixo + ".numero"] = ["N?mero de registro repetido."]
                continue
            usados.add(numero)

            descricao = str(item.get("descricao") or "").strip()
            if len(descricao) > 150:
                erros[prefixo + ".descricao"] = ["A descri??o deve ter at? 150 caracteres."]
            comprimento_raw = item.get("comprimento")
            comprimento = None
            if comprimento_raw not in ("", None):
                try:
                    comprimento = Decimal(str(comprimento_raw).strip().replace(",", "."))
                    if not comprimento.is_finite() or comprimento < 0 or comprimento.as_tuple().exponent < -2 or comprimento >= Decimal("100000000"):
                        raise ValueError
                except Exception:
                    erros[prefixo + ".comprimento"] = ["Informe um comprimento v?lido, com at? duas casas decimais."]
            try:
                quantidade_raw = str(item.get("quantidade")).strip()
                quantidade = int(quantidade_raw)
                if quantidade_raw != str(quantidade) or quantidade <= 0:
                    raise ValueError
            except (TypeError, ValueError):
                erros[prefixo + ".quantidade"] = ["Informe uma quantidade inteira maior que zero."]
                quantidade = 1
            preparados[tipo].append({
                "numero": numero,
                "descricao": descricao,
                "comprimento": comprimento,
                "quantidade": quantidade,
            })
    return (None if erros else preparados), erros


def _salvar_cabos_perifericos(perif: DadosPerifericos, preparados: dict[str, list[dict[str, Any]]]) -> None:
    for tipo, linhas in preparados.items():
        numeros = {linha["numero"] for linha in linhas}
        CaboPeriferico.objects.filter(dados_perifericos=perif, tipo=tipo).exclude(numero__in=numeros).delete()
        atuais = {
            cabo.numero: cabo
            for cabo in CaboPeriferico.objects.filter(dados_perifericos=perif, tipo=tipo)
        }
        for linha in linhas:
            cabo = atuais.get(linha["numero"]) or CaboPeriferico(
                dados_perifericos=perif,
                tipo=tipo,
                numero=linha["numero"],
            )
            cabo.descricao = linha["descricao"]
            cabo.comprimento = linha["comprimento"]
            cabo.quantidade = linha["quantidade"]
            cabo.save()


def _is_positive(val: Any) -> bool:
    if val is None or val == "":
        return False
    try:
        return float(val) > 0
    except (TypeError, ValueError):
        return False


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

    return {
        "name": bound_field.name,
        "label": str(field.label or bound_field.name),
        "type": ftype,
        "value": value,
        "display": display,
        "required": bool(field.required),
        "step": step,
        "options": options,
    }


def _serializar_grupo(bound_fields, excluir: set[str] | None = None) -> list[dict[str, Any]]:
    excluir = excluir or set()
    return [_serializar_campo(bf) for bf in bound_fields if bf.name not in excluir]


def _obter_ou_criar_bobinagem(maquina: Maquina, posicao: str) -> MateriaisBobinagemRoebel:
    obj, _ = MateriaisBobinagemRoebel.objects.get_or_create(
        maquina=maquina,
        posicao=posicao,
    )
    return obj


def _copiar_campos_bobinagem(
    origem: MateriaisBobinagemRoebel,
    destino: MateriaisBobinagemRoebel,
    apenas_campos: set[str] | None = None,
) -> None:
    for f in MateriaisBobinagemRoebel._meta.concrete_fields:
        if f.name in ("id", "maquina", "posicao", "copiar_topo_campos"):
            continue
        if apenas_campos is not None and f.name not in apenas_campos:
            continue
        setattr(destino, f.attname, getattr(origem, f.attname))
    destino.save()


def _get_tab_instance(maquina: Maquina, tab_id: str, posicao: str | None = None):
    if tab_id == "dados_gerais":
        return maquina
    if tab_id == "estator":
        obj, _ = DadosEstator.objects.get_or_create(maquina=maquina)
        return obj
    if tab_id == "perifericos":
        obj, _ = DadosPerifericos.objects.get_or_create(maquina=maquina)
        return obj
    if tab_id == "geometricos":
        obj, _ = DadosGeometricosMaquina.objects.get_or_create(maquina=maquina)
        return obj
    if tab_id == "construtivos":
        obj, _ = DadosConstrutivosBobina.objects.get_or_create(maquina=maquina)
        return obj
    if tab_id == "ensaios":
        obj, _ = ResIsolamento.objects.get_or_create(maquina=maquina)
        return obj
    if tab_id == "bobinagem":
        estator, _ = DadosEstator.objects.get_or_create(maquina=maquina)
        pos_padrao = "unica" if estator.tipo_bobina == "multiespiras" else "topo"
        return _obter_ou_criar_bobinagem(maquina, posicao or pos_padrao)
    raise ValueError(f"Aba desconhecida: {tab_id}")


def _get_contexto_bobina(maquina: Maquina) -> tuple[str, str, bool]:
    estator, _ = DadosEstator.objects.get_or_create(maquina=maquina)
    tipo_bobina = estator.tipo_bobina or ""
    tipo_bobinado = estator.tipo_bobinado or "imbricado"
    barras_iguais = bool(estator.barras_topo_fundo_iguais)
    return tipo_bobina, tipo_bobinado, barras_iguais


def _serializar_secoes_bobinagem(
    mat_bob: MateriaisBobinagemRoebel, excluir: set[str]
) -> list[dict[str, Any]]:
    form = MateriaisBobinagemRoebelForm(instance=mat_bob)
    return [
        {
            "id": "condutor_isolamento",
            "title": "Condutor e Isolamento",
            "subtitle": "Condutor principal, isolação de panqueca, condutores e principal.",
            "fields": _serializar_grupo(form.obter_condutor_isolamento(), excluir=excluir),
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
            "fields": _serializar_grupo(form.obter_parametros(), excluir=excluir),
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
            excluir = {"condutor_topo", "isolacao_panqueca", "pavio_central"}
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
        excluir_roebel = {"condutor_topo"}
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


def _aplicar_overrides_bobinagem(mat_bob: MateriaisBobinagemRoebel, overrides: dict[str, Any]) -> None:
    for campo, valor in overrides.items():
        if not hasattr(mat_bob, campo):
            continue
        try:
            model_field = MateriaisBobinagemRoebel._meta.get_field(campo)
        except Exception:
            continue
        if isinstance(model_field, models.ForeignKey):
            if valor in ("", None):
                setattr(mat_bob, f"{campo}_id", None)
                setattr(mat_bob, campo, None)
            else:
                try:
                    pk_int = int(valor)
                    rel_obj = model_field.related_model.objects.filter(pk=pk_int).first()
                    setattr(mat_bob, campo, rel_obj)
                except (TypeError, ValueError):
                    pass
        elif isinstance(model_field, models.DecimalField):
            if valor not in ("", None):
                try:
                    setattr(mat_bob, campo, Decimal(str(valor).replace(",", ".")))
                except Exception:
                    pass


def _extrair_metricas_lado(
    mat_bob: MateriaisBobinagemRoebel,
    lado_obj: Any,
    cons: dict[str, Any],
    usar_lado_especifico: bool,
    is_multiespira: bool,
    qtd_barras: int,
) -> dict[str, dict[str, Any]]:
    unidade_peca = "bobina" if is_multiespira else "barra"
    campos: dict[str, dict[str, Any]] = {}

    def _res(attr_name: str) -> dict[str, Any]:
        if lado_obj is None:
            return {}
        return getattr(lado_obj, attr_name, None) or {}

    # 1) Condutor
    if mat_bob.condutor_id:
        if usar_lado_especifico and lado_obj is not None:
            cobre_unit = getattr(lado_obj, "peso_cobre_barra_kg", None)
            cobre_total = getattr(lado_obj, "peso_cobre_total_kg", None)
            cobre_margem = getattr(lado_obj, "peso_cobre_total_margem_kg", None)
        else:
            cobre_unit = (
                getattr(lado_obj, "peso_cobre_bobina_kg", None)
                if is_multiespira
                else getattr(lado_obj, "peso_cobre_barra_kg", None)
            )
            cobre_total = cons.get("peso_cobre_total_kg")
            cobre_margem = cons.get("peso_cobre_total_margem_kg")
            if not _is_positive(cobre_unit) and _is_positive(cobre_total) and qtd_barras > 0:
                cobre_unit = float(cobre_total) / qtd_barras

        metricas = []
        if _is_positive(cobre_unit):
            metricas.append({"label": f"Cobre / {unidade_peca}", "valor": f"{_fmt_num(cobre_unit)} kg"})
        if _is_positive(cobre_total):
            metricas.append({"label": "Cobre total", "valor": f"{_fmt_num(cobre_total)} kg"})
        if _is_positive(cobre_margem):
            metricas.append({"label": "Com margem", "valor": f"{_fmt_num(cobre_margem)} kg"})

        campos["condutor"] = {
            "calculavel": bool(metricas),
            "metricas": metricas,
            "aviso": None if metricas else "Preencha nº de barras/bobinas, condutores e croqui para calcular o cobre.",
        }

    # Helper para fitas / isolações lineares
    def _add_linear(campo_nome: str, res_attr: str, cons_m: str, cons_m_mar: str, cons_rolos: str | None = None):
        if not getattr(mat_bob, f"{campo_nome}_id", None):
            return
        if usar_lado_especifico:
            r = _res(res_attr)
            m_tot = r.get("metros_total")
            m_mar = r.get("metros_total_margem")
            rolos = r.get("rolos_total_margem") if cons_rolos else None
        else:
            m_tot = cons.get(cons_m)
            m_mar = cons.get(cons_m_mar)
            rolos = cons.get(cons_rolos) if cons_rolos else None
        metricas = []
        if _is_positive(m_tot):
            metricas.append({"label": "Total", "valor": f"{_fmt_num(m_tot)} m"})
        if _is_positive(m_mar):
            metricas.append({"label": "Com margem", "valor": f"{_fmt_num(m_mar)} m"})
        if _is_positive(rolos):
            metricas.append({"label": "Rolos", "valor": f"{int(rolos)} un."})
        campos[campo_nome] = {"calculavel": bool(metricas), "metricas": metricas}

    _add_linear("isolacao_principal", "resultado_iso_principal", "iso_principal_metros_total", "iso_principal_metros_margem", "iso_principal_rolos_total")
    _add_linear("isolacao_condutores", "resultado_iso_espiras", "iso_espiras_metros_total", "iso_espiras_metros_margem", "iso_espiras_rolos_total")
    _add_linear("fita_condutiva", "resultado_fita_condutiva", "fita_condutiva_metros_total", "fita_condutiva_metros_margem", "fita_condutiva_rolos_total")
    _add_linear("fita_semicondutiva", "resultado_fita_semicondutiva", "semicondutiva_metros_total", "semicondutiva_metros_margem", "semicondutiva_rolos_total")
    _add_linear("isolacao_antiaderente", "resultado_armalon", "armalon_metros_total", "armalon_metros_margem", None)
    _add_linear("termorretratil", "resultado_termoretratil", "termoretratil_metros_total", "termoretratil_metros_margem", None)

    if mat_bob.cadarco_fibra_vidro_id or mat_bob.fita_acabamento_id:
        alvo = "cadarco_fibra_vidro" if mat_bob.cadarco_fibra_vidro_id else "fita_acabamento"
        _add_linear(alvo, "resultado_fita_fibra_vidro", "fibra_vidro_metros_total", "fibra_vidro_metros_margem", "fibra_vidro_rolos_total")

    # Consolidação de condutores (ISO 3004)
    if mat_bob.consolidacao_condutores_id:
        if usar_lado_especifico:
            r = _res("resultado_iso_3004")
            kg_tot = r.get("kg_total")
            kg_mar = r.get("kg_total_margem")
            emb = r.get("embalagens_margem")
        else:
            kg_tot = cons.get("iso_3004_kg_total")
            kg_mar = cons.get("iso_3004_kg_margem")
            emb = cons.get("iso_3004_embalagens_margem")
        metricas = []
        if _is_positive(kg_tot):
            metricas.append({"label": "Total", "valor": f"{_fmt_num(kg_tot)} kg"})
        if _is_positive(kg_mar):
            metricas.append({"label": "Com margem", "valor": f"{_fmt_num(kg_mar)} kg"})
        if _is_positive(emb):
            metricas.append({"label": "Embalagens", "valor": f"{int(emb)} un."})
        campos["consolidacao_condutores"] = {"calculavel": bool(metricas), "metricas": metricas}

    # Resinas / Vernizes / Massas
    for campo_nome, res_attr, key_tot_r, key_mar_r, cons_tot, cons_mar in (
        ("verniz_condutivo", "resultado_verniz_condutivo", "kg_total", "kg_total_margem", "verniz_condutivo_kg_total", "verniz_condutivo_kg_margem"),
        ("resina_impregnacao", "resultado_resina_cy", "kg_total", "kg_total_margem", "resina_cy_kg_total", "resina_cy_kg_margem"),
        ("resina_acabamento", "resultado_resina_f", "kg_total", "kg_total_margem", "resina_f_kg_total", "resina_f_kg_margem"),
        ("massa_condutiva", "resultado_massa_condutiva", "total_kg", "total_kg_margem", "massa_condutiva_total_kg", "massa_condutiva_total_margem"),
    ):
        if getattr(mat_bob, f"{campo_nome}_id", None):
            if usar_lado_especifico:
                r = _res(res_attr)
                kg_tot = r.get(key_tot_r)
                kg_mar = r.get(key_mar_r)
            else:
                kg_tot = cons.get(cons_tot)
                kg_mar = cons.get(cons_mar)
            metricas = []
            if _is_positive(kg_tot):
                metricas.append({"label": "Total", "valor": f"{_fmt_num(kg_tot)} kg"})
            if _is_positive(kg_mar):
                metricas.append({"label": "Com margem", "valor": f"{_fmt_num(kg_mar)} kg"})
            campos[campo_nome] = {"calculavel": bool(metricas), "metricas": metricas}

    # Solda / Brasagem
    if mat_bob.material_solda_id:
        if usar_lado_especifico:
            r = _res("resultado_silfoscoper")
            kg_tot = r.get("kg_total")
            var_mar = r.get("varetas_total_margem")
            var_tot = r.get("varetas_total")
        else:
            kg_tot = cons.get("silfoscoper_kg_total")
            var_mar = cons.get("silfoscoper_varetas_margem")
            var_tot = cons.get("silfoscoper_varetas_total")
        metricas = []
        if _is_positive(kg_tot):
            metricas.append({"label": "Total", "valor": f"{_fmt_num(kg_tot)} kg"})
        if _is_positive(var_mar):
            metricas.append({"label": "Varetas (c/ margem)", "valor": f"{int(var_mar)} un."})
        elif _is_positive(var_tot):
            metricas.append({"label": "Varetas", "valor": f"{int(var_tot)} un."})
        campos["material_solda"] = {"calculavel": bool(metricas), "metricas": metricas}

    return campos


def calcular_bobinagem_dinamico(
    maquina: Maquina,
    overrides: dict[str, Any] | None = None,
    posicao: str | None = None,
) -> dict[str, Any]:
    """
    Executa CompiladorCalculos com eventuais overrides em memória (sem persistir)
    e retorna os resultados dependentes mapeados por campo de MateriaisBobinagemRoebel:
    - posicao == 'topo': usa somente os resultados de 'topo' do compilador.
    - posicao == 'fundo': usa somente os resultados de 'fundo' do compilador.
    - posicao == 'compartilhada' (barras iguais) ou 'unica' (multiespiras): usa o resultado consolidado.
    """
    estator, _ = DadosEstator.objects.get_or_create(maquina=maquina)
    geom, _ = DadosGeometricosMaquina.objects.get_or_create(maquina=maquina)
    bob, _ = DadosConstrutivosBobina.objects.get_or_create(maquina=maquina)

    eh_multiespiras = estator.tipo_bobina == "multiespiras"
    if posicao is None:
        if eh_multiespiras:
            posicao = "unica"
        elif estator.barras_topo_fundo_iguais:
            posicao = "compartilhada"
        else:
            posicao = "topo"

    if posicao == "compartilhada":
        mat_topo = _obter_ou_criar_bobinagem(maquina, "topo")
        mat_fundo = _obter_ou_criar_bobinagem(maquina, "fundo")
        if overrides:
            _aplicar_overrides_bobinagem(mat_topo, overrides)
            _aplicar_overrides_bobinagem(mat_fundo, overrides)
        mat_ref = mat_topo
        maquina._materiais_bobinagem_overrides = {"topo": mat_topo, "fundo": mat_fundo}
        maquina.dados_bobinagem_roebel = mat_topo
    else:
        mat_ref = _obter_ou_criar_bobinagem(maquina, posicao)
        if overrides:
            _aplicar_overrides_bobinagem(mat_ref, overrides)
        maquina._materiais_bobinagem_overrides = {posicao: mat_ref}
        maquina.dados_bobinagem_roebel = mat_ref

    maquina.dados_estator = estator
    maquina.dados_geometricos = geom
    maquina.dados_bobina = bob

    try:
        comp = CompiladorCalculos(maquina=maquina)
        calculos = comp.executar() or {}
    except Exception as exc:
        return {"ok": False, "erro": str(exc), "posicao": posicao, "campos": {}}
    finally:
        if hasattr(maquina, "_materiais_bobinagem_overrides"):
            delattr(maquina, "_materiais_bobinagem_overrides")

    status_calc = calculos.get("status")
    fundo = calculos.get("fundo")
    topo = calculos.get("topo")
    cons = calculos.get("consolidado") or {}
    is_multiespira = bool(calculos.get("is_multiespira"))
    qtd_barras = int(calculos.get("quantidade_barras_considerada") or 0)

    usar_lado_especifico = (not is_multiespira) and posicao in ("topo", "fundo")
    if usar_lado_especifico:
        lado_obj = topo if posicao == "topo" else fundo
    else:
        lado_obj = fundo or topo

    campos: dict[str, dict[str, Any]] = {}
    if status_calc == "ok" and lado_obj is not None:
        campos = _extrair_metricas_lado(
            mat_bob=mat_ref,
            lado_obj=lado_obj,
            cons=cons,
            usar_lado_especifico=usar_lado_especifico,
            is_multiespira=is_multiespira,
            qtd_barras=qtd_barras,
        )

    return {
        "ok": status_calc == "ok",
        "erro": calculos.get("mensagem") if status_calc != "ok" else None,
        "posicao": posicao,
        "escopo": posicao if usar_lado_especifico else "consolidado",
        "tipo": calculos.get("tipo") or "",
        "quantidade_barras": qtd_barras,
        "rotulo_unidade": "bobinas" if is_multiespira else "barras",
        "campos": campos,
    }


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


@transaction.atomic
def salvar_secao_prontuario(
    maquina: Maquina,
    tab_id: str,
    fields_data: dict[str, Any],
    posicao: str | None = None,
    copiar_topo_campos: dict[str, Any] | None = None,
) -> tuple[bool, dict[str, Any]]:
    if tab_id == "bobinagem":
        fields_data = fields_data.copy()
        errors: dict[str, list[str]] = {}
        for tipo_field, verniz_field, fita_field in MATERIAIS_BOBINAGEM_POR_TIPO:
            if tipo_field not in fields_data:
                if (
                    fields_data.get(verniz_field) not in ("", None)
                    or fields_data.get(fita_field) not in ("", None)
                ):
                    errors[tipo_field] = [
                        "Escolha Verniz ou Fita antes de selecionar o material."
                    ]
                continue

            tipo = fields_data.get(tipo_field) or ""
            if tipo not in ("", "verniz", "fita"):
                errors[tipo_field] = ["Escolha Verniz ou Fita."]
            elif tipo == "verniz":
                fields_data[fita_field] = ""
            elif tipo == "fita":
                fields_data[verniz_field] = ""
            else:
                fields_data[verniz_field] = ""
                fields_data[fita_field] = ""

        if errors:
            return False, {
                "errors": errors,
                "error": next(iter(errors.values()))[0],
            }

    # Modo compartilhado em Bobinagem (barras_topo_fundo_iguais=True): grava em 'topo' e 'fundo'
    if tab_id == "bobinagem" and posicao == "compartilhada":
        mat_topo = _obter_ou_criar_bobinagem(maquina, "topo")
        mat_fundo = _obter_ou_criar_bobinagem(maquina, "fundo")
        errors: dict[str, list[str]] = {}
        alterados_topo: list[str] = []
        alterados_fundo: list[str] = []

        for fname, raw_val in fields_data.items():
            if fname in ("maquina", "posicao", "copiar_topo_campos", "condutor_topo"):
                continue
            try:
                model_field = MateriaisBobinagemRoebel._meta.get_field(fname)
            except Exception:
                continue

            # Se topo e fundo já divergiam e o usuário deixou vazio, não sobrescreve silenciosamente
            val_t_atual = getattr(mat_topo, model_field.attname)
            val_f_atual = getattr(mat_fundo, model_field.attname)
            if raw_val in ("", None) and val_t_atual != val_f_atual:
                continue

            if isinstance(model_field, models.ForeignKey):
                if raw_val in ("", None):
                    setattr(mat_topo, f"{fname}_id", None)
                    setattr(mat_fundo, f"{fname}_id", None)
                else:
                    try:
                        pk_int = int(raw_val)
                        if not model_field.related_model.objects.filter(pk=pk_int).exists():
                            errors[fname] = ["Registro selecionado não encontrado."]
                            continue
                        setattr(mat_topo, f"{fname}_id", pk_int)
                        setattr(mat_fundo, f"{fname}_id", pk_int)
                    except (TypeError, ValueError):
                        errors[fname] = ["Valor inválido."]
                        continue
                alterados_topo.append(f"{fname}_id")
                alterados_fundo.append(f"{fname}_id")
            elif isinstance(model_field, models.DecimalField):
                if raw_val in ("", None):
                    continue
                try:
                    dec_val = Decimal(str(raw_val).replace(",", "."))
                except Exception:
                    errors[fname] = ["Informe um número válido."]
                    continue
                setattr(mat_topo, fname, dec_val)
                setattr(mat_fundo, fname, dec_val)
                alterados_topo.append(fname)
                alterados_fundo.append(fname)

        if errors:
            return False, {"errors": errors, "error": next(iter(errors.values()))[0]}

        if alterados_topo:
            mat_topo.save(update_fields=alterados_topo)
        if alterados_fundo:
            mat_fundo.save(update_fields=alterados_fundo)

        tabs_atualizadas = [_serializar_aba(maquina, "bobinagem")]
        return True, {
            "tab": tabs_atualizadas[0],
            "tabs_atualizadas": tabs_atualizadas,
            "bobinagem_calculos": calcular_bobinagem_dinamico(maquina, posicao="compartilhada"),
            "mensagem": "Materiais compartilhados salvos em Barra de Topo e Barra de Fundo.",
        }

    instance = _get_tab_instance(maquina, tab_id, posicao=posicao)
    model_cls = instance.__class__

    errors: dict[str, list[str]] = {}
    cabos_preparados = None
    if tab_id == "perifericos" and "cabos" in fields_data:
        cabos_preparados, erros_cabos = _validar_cabos_perifericos(instance, fields_data["cabos"])
        if erros_cabos:
            return False, {"errors": erros_cabos, "error": next(iter(erros_cabos.values()))[0]}

    # Validação e divisão do campo virtual 'numero_barras_total' em Estator
    if tab_id == "estator" and "numero_barras_total" in fields_data:
        raw_total = fields_data.get("numero_barras_total")
        if raw_total in ("", None):
            instance.numero_barras_topo = None
            instance.numero_barras_fundo = None
        else:
            try:
                txt_total = str(raw_total).strip().replace(",", ".")
                if "." in txt_total:
                    f_val = float(txt_total)
                    if not f_val.is_integer():
                        raise ValueError("fracao")
                    total_int = int(f_val)
                else:
                    total_int = int(txt_total)
                if total_int < 0:
                    errors["numero_barras_total"] = ["O número total de barras não pode ser negativo."]
                elif total_int % 2 != 0:
                    errors["numero_barras_total"] = [
                        "O número total de barras deve ser par para dividir igualmente entre topo e fundo."
                    ]
                else:
                    metade = total_int // 2
                    instance.numero_barras_topo = metade
                    instance.numero_barras_fundo = metade
            except (TypeError, ValueError):
                errors["numero_barras_total"] = ["Informe um número inteiro par válido."]

    for fname, raw_val in fields_data.items():
        if fname in ("maquina", "posicao", "copiar_topo_campos", "numero_barras_total"):
            continue
        try:
            model_field = model_cls._meta.get_field(fname)
        except Exception:
            continue

        if isinstance(model_field, models.BooleanField):
            setattr(instance, fname, bool(raw_val))
        elif isinstance(model_field, models.ForeignKey):
            if raw_val in ("", None):
                if not model_field.null:
                    errors[fname] = ["Este campo é obrigatório."]
                else:
                    setattr(instance, f"{fname}_id", None)
            else:
                try:
                    pk_int = int(raw_val)
                    if not model_field.related_model.objects.filter(pk=pk_int).exists():
                        errors[fname] = ["Registro selecionado não encontrado."]
                    else:
                        setattr(instance, f"{fname}_id", pk_int)
                except (TypeError, ValueError):
                    errors[fname] = ["Valor inválido."]
        elif isinstance(model_field, models.DecimalField):
            if raw_val in ("", None):
                if not model_field.null:
                    errors[fname] = ["Este campo é obrigatório."]
                else:
                    setattr(instance, fname, None)
            else:
                try:
                    setattr(instance, fname, Decimal(str(raw_val).replace(",", ".")))
                except Exception:
                    errors[fname] = ["Informe um número válido."]
        elif isinstance(model_field, models.IntegerField):
            if raw_val in ("", None):
                if not model_field.null:
                    errors[fname] = ["Este campo é obrigatório."]
                else:
                    setattr(instance, fname, None)
            else:
                try:
                    val_int = int(float(str(raw_val).replace(",", ".")))
                    if isinstance(model_field, models.PositiveIntegerField) and val_int < 0:
                        errors[fname] = ["O valor não pode ser negativo."]
                    else:
                        setattr(instance, fname, val_int)
                except (TypeError, ValueError):
                    errors[fname] = ["Informe um número inteiro válido."]
        else:
            val_str = "" if raw_val is None else str(raw_val).strip()
            if not val_str and not model_field.blank and not model_field.null:
                errors[fname] = ["Este campo é obrigatório."]
            else:
                setattr(instance, fname, val_str if (val_str or not model_field.null) else None)

    if errors:
        return False, {"errors": errors, "error": next(iter(errors.values()))[0]}

    # Tratamento especial de copiar_topo_campos e espelhamento em Bobinagem
    if tab_id == "bobinagem":
        assert isinstance(instance, MateriaisBobinagemRoebel)
        tipo_bobina, _, barras_iguais = _get_contexto_bobina(maquina)
        if instance.posicao == "fundo" and isinstance(copiar_topo_campos, dict):
            mapa_copia = {str(k): bool(v) for k, v in copiar_topo_campos.items()}
            instance.copiar_topo_campos = mapa_copia
            mat_topo = _obter_ou_criar_bobinagem(maquina, "topo")
            for k, copiar in mapa_copia.items():
                if copiar and hasattr(mat_topo, k):
                    try:
                        mf = MateriaisBobinagemRoebel._meta.get_field(k)
                        setattr(instance, mf.attname, getattr(mat_topo, mf.attname))
                    except Exception:
                        pass
            instance.save()
        else:
            instance.save()
            if tipo_bobina != "multiespiras" and instance.posicao == "topo":
                mat_fundo = _obter_ou_criar_bobinagem(maquina, "fundo")
                campos_marcados = {
                    k for k, v in (mat_fundo.copiar_topo_campos or {}).items() if v
                }
                if campos_marcados:
                    _copiar_campos_bobinagem(instance, mat_fundo, apenas_campos=campos_marcados)
    else:
        instance.save()

    if tab_id == "perifericos" and cabos_preparados is not None:
        _salvar_cabos_perifericos(instance, cabos_preparados)

    tabs_atualizadas = [_serializar_aba(maquina, tab_id)]
    if tab_id == "estator":
        for dep in ("geometricos", "construtivos", "bobinagem"):
            tabs_atualizadas.append(_serializar_aba(maquina, dep))

    return True, {
        "tab": tabs_atualizadas[0],
        "tabs_atualizadas": tabs_atualizadas,
        "bobinagem_calculos": calcular_bobinagem_dinamico(maquina, posicao=posicao),
        "mensagem": "Dados atualizados com sucesso.",
    }
