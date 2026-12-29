from __future__ import annotations

import os
from typing import Any

from django import forms
from django.contrib.staticfiles import finders
from django.templatetags.static import static
from django.urls import reverse

from materiais.models import AptidaoTecnicaMaterial, Material
from materiais.services.aptidoes_tecnicas import obter_aplicacao_por_campo
from materiais.services.selecao_service import (
    obter_contexto_por_campo,
    obter_spec_contexto,
    queryset_elegivel_contexto,
    serializar_opcao_selecao,
)

from cadastros.models import (
    DadosConstrutivosBobina,
    DadosEstator,
    DadosGeometricosMaquina,
    DadosPerifericos,
    FerramentasFabricacao,
    Maquina,
    MateriaisBobinagemRoebel,
    ResIsolamento,
)

from cadastros.services.processo_impregnacao import (
    obter_roteiro_processo,
    resolver_politica_impregnacao,
    validar_compatibilidade_fita_processo,
)
from cadastros.services.sobressalentes import distribuir_sobressalentes_roebel
from materiais.models import rotulo_tipo_fita_isolante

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
from .calcos_ranhura import _serializar_calcos_ranhura
from .variacoes_bobina import serializar_variacoes_bobina
from .fabricacao import (
    CAMPOS_COPIA_MATERIAIS_POR_ETAPA,
    CAMPOS_FABRICACAO_MATERIAIS,
    CAMPOS_FERRAMENTAS_POR_ETAPA,
    PREFIXO_COPIA_ETAPA,
    ETAPAS_FABRICACAO,
    calcular_fixacoes_cura_condutores_roebel,
    serializar_fixacoes_cura,
)
from .comuns import _fmt_num, _get_contexto_bobina, _obter_ou_criar_bobinagem


def _static_versionado(caminho: str) -> str:
    url = static(caminho)
    arquivo = finders.find(caminho)
    if arquivo:
        try:
            versao = int(os.path.getmtime(arquivo))
            return f"{url}?v={versao}"
        except OSError:
            pass
    return url


class _ContextoSerializacaoMateriais:
    """Cache por requisição para evitar N+1 e serializações repetidas no prontuário."""

    def __init__(self) -> None:
        self._aptidoes_por_chave: dict[tuple[int, str], list[AptidaoTecnicaMaterial]] | None = None
        self._objetos_base_por_contexto: dict[str, list[Material]] = {}
        self._opcoes_base_por_chave: dict[tuple[str, str, str], list[dict[str, Any]]] = {}
        self._ids_base_por_chave: dict[tuple[str, str, str], set[str]] = {}
        self._estator_por_maquina: dict[int, DadosEstator] = {}
        self._bobinagem_por_chave: dict[tuple[int, str], MateriaisBobinagemRoebel] = {}

    def obter_estator(self, maquina: Maquina) -> DadosEstator:
        estator = self._estator_por_maquina.get(maquina.id)
        if estator is None:
            estator, _ = DadosEstator.objects.get_or_create(maquina=maquina)
            self._estator_por_maquina[maquina.id] = estator
        return estator

    def obter_contexto_bobina(self, maquina: Maquina) -> tuple[str, str, bool]:
        estator = self.obter_estator(maquina)
        tipo_bobina = estator.tipo_bobina or ""
        tipo_bobinado = estator.tipo_bobinado or "imbricado"
        barras_iguais = bool(estator.barras_topo_fundo_iguais)
        return tipo_bobina, tipo_bobinado, barras_iguais

    def obter_bobinagem(self, maquina: Maquina, posicao: str) -> MateriaisBobinagemRoebel:
        chave = (maquina.id, posicao)
        inst = self._bobinagem_por_chave.get(chave)
        if inst is None:
            inst = _obter_ou_criar_bobinagem(maquina, posicao)
            self._bobinagem_por_chave[chave] = inst
        return inst

    def obter_aptidoes(self, material_id: int, aplicacao: str) -> list[AptidaoTecnicaMaterial]:
        if self._aptidoes_por_chave is None:
            mapa: dict[tuple[int, str], list[AptidaoTecnicaMaterial]] = {}
            for reg in AptidaoTecnicaMaterial.objects.all():
                mapa.setdefault((reg.material_id, reg.aplicacao), []).append(reg)
            self._aptidoes_por_chave = mapa
        return self._aptidoes_por_chave.get((material_id, aplicacao), [])

    def _montar_item_opcao(
        self,
        obj: Material,
        *,
        aplicacao: str = "",
        processo: str = "",
    ) -> dict[str, Any]:
        regs = self.obter_aptidoes(obj.pk, aplicacao) if aplicacao else None
        meta = serializar_opcao_selecao(
            obj,
            aplicacao=aplicacao or None,
            processo=processo or "",
            registros_aptidao=regs,
        )
        return {
            "value": str(obj.pk),
            "label": str(obj),
            **meta,
        }

    def obter_opcoes_base(
        self,
        contexto: str,
        aplicacao: str = "",
        processo: str = "",
    ) -> tuple[list[dict[str, Any]], set[str]]:
        chave = (contexto, aplicacao or "", processo or "")
        opcoes = self._opcoes_base_por_chave.get(chave)
        if opcoes is not None:
            return opcoes, self._ids_base_por_chave[chave]

        objetos = self._objetos_base_por_contexto.get(contexto)
        if objetos is None:
            objetos = list(queryset_elegivel_contexto(contexto, incluir_atual_id=None))
            self._objetos_base_por_contexto[contexto] = objetos

        opcoes = [
            self._montar_item_opcao(obj, aplicacao=aplicacao, processo=processo)
            for obj in objetos
        ]
        ids_base = {op["value"] for op in opcoes}
        self._opcoes_base_por_chave[chave] = opcoes
        self._ids_base_por_chave[chave] = ids_base
        return opcoes, ids_base

    def obter_opcoes_campo_material(
        self,
        *,
        contexto: str,
        aplicacao: str,
        processo: str,
        valor_atual: str,
        queryset,
    ) -> tuple[list[dict[str, Any]], str]:
        opcoes_base, ids_base = self.obter_opcoes_base(contexto, aplicacao, processo)
        display = "—"

        if valor_atual:
            if valor_atual in ids_base:
                for op in opcoes_base:
                    if op["value"] == valor_atual:
                        display = (
                            f"{op['label']} (Inativo — seleção atual)"
                            if not op.get("ativo", True)
                            else op["label"]
                        )
                        break
                return list(opcoes_base), display

            # Exceção isolada do campo (inativo ou ativo incompatível incluído por incluir_atual_id)
            try:
                atual_pk = int(valor_atual)
            except (TypeError, ValueError):
                atual_pk = None

            if atual_pk is not None:
                extra_obj = queryset.filter(pk=atual_pk).first()
                if extra_obj is not None:
                    extra_item = self._montar_item_opcao(
                        extra_obj,
                        aplicacao=aplicacao,
                        processo=processo,
                    )
                    display = (
                        f"{extra_item['label']} (Inativo — seleção atual)"
                        if not extra_item.get("ativo", True)
                        else extra_item["label"]
                    )
                    opcoes_campo = [*opcoes_base, extra_item]
                    opcoes_campo.sort(
                        key=lambda op: (
                            (op.get("codigo") or "") == "",
                            op.get("codigo") or "",
                            op.get("nome") or "",
                            op.get("id") or 0,
                        )
                    )
                    return opcoes_campo, display

        return list(opcoes_base), display

    def obter_catalogo_base_por_chave(self) -> dict[str, list[dict[str, Any]]]:
        return {
            f"{ctx}|{app}|{proc}": opcoes
            for (ctx, app, proc), opcoes in self._opcoes_base_por_chave.items()
        }


def _serializar_campo(
    bound_field,
    *,
    familia_construtiva: str = "",
    processo_impregnacao: str = "",
    cache_ctx: _ContextoSerializacaoMateriais | None = None,
) -> dict[str, Any]:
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
        material_selecao = None
        if (
            isinstance(field, forms.ModelChoiceField)
            and field.queryset is not None
            and issubclass(field.queryset.model, Material)
        ):
            contexto_mat = obter_contexto_por_campo(bound_field.name, model_cls=field.queryset.model)
            spec_mat = obter_spec_contexto(contexto_mat) if contexto_mat else None
            aplicacao_mat = obter_aplicacao_por_campo(
                bound_field.name,
                familia_construtiva=familia_construtiva,
            )
            if spec_mat is not None:
                material_selecao = {
                    "contexto": spec_mat.codigo,
                    "aplicacao": aplicacao_mat or "",
                    "processo": processo_impregnacao or "",
                    "suporta_busca_medidas": spec_mat.suporta_busca_medidas,
                    "api_url": reverse("materiais:api_selecao"),
                }
            if cache_ctx is not None and spec_mat is not None:
                options, display = cache_ctx.obter_opcoes_campo_material(
                    contexto=spec_mat.codigo,
                    aplicacao=aplicacao_mat or "",
                    processo=processo_impregnacao or "",
                    valor_atual=value,
                    queryset=field.queryset,
                )
            else:
                for obj in field.queryset:
                    opt_val_str = str(obj.pk)
                    regs_apt = (
                        cache_ctx.obter_aptidoes(obj.pk, aplicacao_mat)
                        if (cache_ctx is not None and aplicacao_mat)
                        else None
                    )
                    meta = serializar_opcao_selecao(
                        obj,
                        aplicacao=aplicacao_mat or None,
                        processo=processo_impregnacao or "",
                        registros_aptidao=regs_apt,
                    )
                    opt_label_str = str(obj)
                    options.append({
                        "value": opt_val_str,
                        "label": opt_label_str,
                        **meta,
                    })
                    if opt_val_str == value:
                        display = (
                            f"{opt_label_str} (Inativo — seleção atual)"
                            if not meta["ativo"]
                            else opt_label_str
                        )
        else:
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
        "material_selecao": material_selecao if ftype == "select" else None,
        "options": options,
    }


def _serializar_grupo(
    bound_fields,
    excluir: set[str] | None = None,
    *,
    familia_construtiva: str = "",
    processo_impregnacao: str = "",
    cache_ctx: _ContextoSerializacaoMateriais | None = None,
) -> list[dict[str, Any]]:
    excluir = excluir or set()
    return [
        _serializar_campo(
            bf,
            familia_construtiva=familia_construtiva,
            processo_impregnacao=processo_impregnacao,
            cache_ctx=cache_ctx,
        )
        for bf in bound_fields
        if bf.name not in excluir
    ]


def _serializar_secoes_bobinagem(
    mat_bob: MateriaisBobinagemRoebel,
    excluir: set[str],
    *,
    cache_ctx: _ContextoSerializacaoMateriais | None = None,
) -> list[dict[str, Any]]:
    form = MateriaisBobinagemRoebelForm(instance=mat_bob)

    def campos(grupo):
        itens = _serializar_grupo(form.obter_grupo(grupo), excluir=excluir, cache_ctx=cache_ctx)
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
            "fields": _serializar_grupo(form.obter_resinas(), excluir=excluir, cache_ctx=cache_ctx),
        },
        {
            "id": "condutivo",
            "title": "Proteção Condutiva (Parte Reta)",
            "subtitle": "Selecione fita ou verniz condutivo (apenas um material).",
            "fields": _serializar_grupo(form.obter_condutivo(), excluir=excluir, cache_ctx=cache_ctx),
        },
        {
            "id": "semicondutivo",
            "title": "Proteção Semicondutiva (Saída de Ranhura)",
            "subtitle": "Selecione fita ou verniz semicondutivo (apenas um material).",
            "fields": _serializar_grupo(form.obter_semicondutivo(), excluir=excluir, cache_ctx=cache_ctx),
        },
        {
            "id": "acabamento",
            "title": "Acabamento e Cadarços",
            "subtitle": "Fita de sacrifício, fibra de vidro, acabamento e antiaderente.",
            "fields": _serializar_grupo(form.obter_acabamento(), excluir=excluir, cache_ctx=cache_ctx),
        },
        {
            "id": "componentes",
            "title": "Componentes, Calços e Solda",
            "subtitle": "Calços, cunhagem, sensores, termorretrátil e solda/brasagem.",
            "fields": _serializar_grupo(form.obter_componentes(), excluir=excluir, cache_ctx=cache_ctx),
        },
        {
            "id": "parametros",
            "title": "Parâmetros de Sobreposição e Margem",
            "subtitle": "Sobreposições (%), sobressalentes e coeficiente de segurança.",
            "fields": campos(form.PARAMETROS),
        },
    ]



def _serializar_campos_ferramentas(ferramentas: FerramentasFabricacao, nomes) -> list[dict[str, Any]]:
    resultado = []
    for nome in nomes:
        campo = FerramentasFabricacao._meta.get_field(nome)
        valor = getattr(ferramentas, nome)
        numero = campo.get_internal_type() in {"PositiveIntegerField", "IntegerField"}
        resultado.append({
            "name": nome,
            "label": str(campo.verbose_name),
            "type": "textarea" if nome == "cura_cond_observacoes" else ("number" if numero else "text"),
            "value": "" if valor is None else str(valor),
            "display": "\u2014" if valor is None or valor == "" else str(valor),
            "required": False,
            "step": "1" if numero else None,
            "options": None,
        })
    return resultado


def _serializar_secoes_fabricacao(
    mat_bob: MateriaisBobinagemRoebel,
    posicao: str,
    *,
    pode_copiar=False,
    maquina: Maquina | None = None,
    estator: DadosEstator | None = None,
    outra_posicao_mat: MateriaisBobinagemRoebel | None = None,
    outra_posicao_nome: str | None = None,
    outra_posicao_copia_topo: bool = False,
    cache_ctx: _ContextoSerializacaoMateriais | None = None,
) -> list[dict[str, Any]]:
    form = MateriaisBobinagemRoebelForm(instance=mat_bob)
    maquina_ref = maquina or mat_bob.maquina
    estator_ref = estator or getattr(maquina_ref, "dados_estator", None)
    tensao_v = getattr(maquina_ref, "tensao_v", None)
    processo_salvo = getattr(estator_ref, "processo_impregnacao", "") or ""
    politica = resolver_politica_impregnacao(tensao_v, processo_salvo=processo_salvo)

    secoes = []
    familia_construtiva = getattr(estator_ref, "tipo_bobina", "") or ""
    processo_efetivo_ser = politica.get("processo_efetivo") or ""
    for etapa in ETAPAS_FABRICACAO:
        campos = [
            _serializar_campo(
                form[nome],
                familia_construtiva=familia_construtiva,
                processo_impregnacao=processo_efetivo_ser,
                cache_ctx=cache_ctx,
            )
            for nome in etapa.get("campos", ())
            if nome in form.fields
        ]
        if posicao == "unica":
            campos = [
                campo
                for campo in campos
                if campo["name"] not in {"condutor_topo", "comprimento_transposicao_mm", "n_transposicao", "isolacao_entre_colunas"}
            ]
        else:
            campos = [
                campo
                for campo in campos
                if campo["name"] not in {"condutor_topo", "isolacao_panqueca", "sobreposicao_iso_panqueca"}
            ]
        legacy_cadarco = getattr(mat_bob, "fita_acabamento", None)
        legacy_condutor_topo = getattr(mat_bob, "condutor_topo", None) if posicao == "topo" else None
        for campo in campos:
            if campo["name"] == "cadarco_fibra_vidro" and not campo.get("value") and legacy_cadarco:
                campo["value"] = str(legacy_cadarco.pk)
                campo["display"] = str(legacy_cadarco)
            elif campo["name"] == "condutor" and not campo.get("value") and legacy_condutor_topo:
                campo["value"] = str(legacy_condutor_topo.pk)
                campo["display"] = str(legacy_condutor_topo)
        rotulo_condutor = (
            "Condutor \u2014 Barra de Fundo"
            if posicao == "fundo"
            else ("Condutor \u2014 Barra de Topo" if posicao == "topo" else "Condutor")
        )
        rotulos = {
            "condutor": rotulo_condutor,
            "isolacao_panqueca": "Isola\u00e7\u00e3o da panqueca (etapa preliminar)",
            "isolacao_condutores": "Isola\u00e7\u00e3o entre espiras" if posicao == "unica" else "Isola\u00e7\u00e3o da transposi\u00e7\u00e3o",
            "isolacao_principal": "Isolação da parte reta",
            "isolacao_principal_cabeceira": "Isolação das cabeceiras",
            "resina_impregnacao": "Resina de impregnação",
            "isolacao_antiaderente": "Armalon adesivado",
            "protecao_forma_sem_adesivo": "Armalon sem adesivo (prote\u00e7\u00e3o de forma)",
            "cadarco_fibra_vidro": "Cadar\u00e7o de fibra de vidro / Fita de acabamento",
            "tinta_acabamento": "Tinta",
            "lamina_solda": "L\u00e2mina Silfoscoper",
        }
        for field in campos:
            if field["name"] in rotulos:
                field["label"] = rotulos[field["name"]]

        secao_extra: dict[str, Any] = {}
        subtitle_secao = "Materiais e insumos desta etapa do processo."
        if etapa["id"] == "isolacao_barras":
            if politica["obrigatorio"]:
                proc_display = f"{politica['processo_efetivo_label']} (obrigatório — {politica['tensao_formatada']})"
                proc_val = politica["processo_efetivo"]
            elif politica["processo_salvo"]:
                proc_display = politica["processo_salvo_label"]
                if politica["processo_salvo_incompativel"]:
                    proc_display += f" (incompatível com {politica['tensao_formatada']})"
                proc_val = politica["processo_salvo"]
            else:
                proc_display = "— (Pendente)"
                proc_val = ""

            campo_processo = {
                "name": "processo_impregnacao",
                "label": "Processo de impregnação",
                "type": "select",
                "value": proc_val,
                "display": proc_display,
                "required": False,
                "step": None,
                "selecao_legada": None,
                "material_selecao": None,
                "options": politica["opcoes"],
            }
            campos = [campo_processo, *campos]
            for campo in campos:
                if campo["name"] == "resina_impregnacao" and not campo["value"]:
                    campo["display"] = "Pendente de seleção"
                if campo["name"] == "isolacao_principal_cabeceira" and (
                    not mat_bob.isolacao_principal_cabeceira_id
                    or mat_bob.isolacao_principal_cabeceira_id == mat_bob.isolacao_principal_id
                ):
                    campo["display"] = "Mesma fita da parte reta"

            # Sinaliza fita incompatível com o processo efetivo na posição atual
            if politica["processo_efetivo"] and mat_bob.isolacao_principal_id:
                ok_fita, erro_fita = validar_compatibilidade_fita_processo(
                    mat_bob.isolacao_principal,
                    politica["processo_efetivo"],
                )
                if not ok_fita:
                    for campo in campos:
                        if campo["name"] == "isolacao_principal":
                            campo["selecao_legada"] = {
                                "value": str(mat_bob.isolacao_principal_id),
                                "label": str(mat_bob.isolacao_principal),
                                "mensagem": erro_fita,
                            }
                            campo["display"] = f"[Incompatível com {politica['processo_efetivo_label']}] {mat_bob.isolacao_principal}"

            outra_info = None
            if outra_posicao_mat is not None and outra_posicao_nome:
                outra_iso = getattr(outra_posicao_mat, "isolacao_principal", None)
                outra_info = {
                    "posicao": outra_posicao_nome,
                    "titulo": "Barra de Fundo" if outra_posicao_nome == "fundo" else "Barra de Topo",
                    "copia_do_topo": bool(outra_posicao_copia_topo),
                    "isolacao_principal_id": str(outra_iso.pk) if outra_iso is not None else "",
                    "isolacao_principal_nome": str(outra_iso) if outra_iso is not None else "",
                    "isolacao_principal_tipo_fita": getattr(outra_iso, "tipo_fita_isolante", "") if outra_iso is not None else "",
                    "isolacao_principal_tipo_fita_label": rotulo_tipo_fita_isolante(outra_iso) if outra_iso is not None else "",
                }

            roteiro_ativo = politica.get("roteiro")
            if roteiro_ativo:
                subtitle_secao = roteiro_ativo["roteiro"]
            elif politica.get("pendencia"):
                subtitle_secao = politica["pendencia"]

            secao_extra["impregnacao_info"] = {
                "tensao_v": str(politica["tensao_v"]) if politica["tensao_v"] is not None else None,
                "tensao_formatada": politica["tensao_formatada"],
                "faixa": politica["faixa"],
                "obrigatorio": politica["obrigatorio"],
                "opcoes": politica["opcoes"],
                "processo_salvo": politica["processo_salvo"],
                "processo_salvo_label": politica["processo_salvo_label"],
                "processo_efetivo": politica["processo_efetivo"],
                "processo_efetivo_label": politica["processo_efetivo_label"],
                "tipo_fita_exigido": politica["tipo_fita_exigido"],
                "tipo_fita_exigido_label": politica["tipo_fita_exigido_label"],
                "processo_salvo_incompativel": politica["processo_salvo_incompativel"],
                "pendencia": politica["pendencia"],
                "aviso_tensao": politica["aviso_tensao"],
                "roteiro": roteiro_ativo,
                "processos_com_resina": [
                    codigo for codigo in politica["opcoes_permitidas"]
                    if (obter_roteiro_processo(codigo) or {}).get("usa_resina_impregnacao")
                ],
                "outra_posicao": outra_info,
            }

        secoes.append({
            "id": etapa["id"],
            "title": etapa["titulo"],
            "subtitle": subtitle_secao,
            "fields": campos,
            "posicao": posicao,
            **secao_extra,
        })
        campos_copiaveis = CAMPOS_COPIA_MATERIAIS_POR_ETAPA[etapa["id"]]
        if pode_copiar and campos_copiaveis:
            preferencias = mat_bob.copiar_topo_campos or {}
            secoes[-1]["copia_materiais_topo"] = {
                "ativa": preferencias.get(PREFIXO_COPIA_ETAPA + etapa["id"]) is True,
                "campos": sorted(campos_copiaveis),
            }
    return secoes


def _serializar_secoes_ferramentas(ferramentas: FerramentasFabricacao, estator=None, sobressalente: int = 0) -> list[dict[str, Any]]:
    secoes = []
    tipo_bobina = getattr(estator, "tipo_bobina", "")
    extra = max(0, int(sobressalente or 0))
    if tipo_bobina == "multiespiras":
        quantidade_pecas = int(getattr(estator, "numero_bobinas", None) or 0) + extra
        calculo_etiquetas = quantidade_pecas
        calculo_lixas = quantidade_pecas * 2
        unidade = "bobina(s)"
    else:
        quantidade_pecas = int(getattr(estator, "numero_barras_topo", None) or 0) + int(getattr(estator, "numero_barras_fundo", None) or 0) + extra
        calculo_etiquetas = quantidade_pecas
        calculo_lixas = quantidade_pecas
        unidade = "barra(s)"
    fixacoes_roebel = None if tipo_bobina == "multiespiras" else calcular_fixacoes_cura_condutores_roebel(quantidade_pecas)
    for etapa in ETAPAS_FABRICACAO:
        campos = CAMPOS_FERRAMENTAS_POR_ETAPA.get(etapa["id"], ())
        if campos:
            subtitle = "Ferramentas e quantidades de apoio da etapa."
            campos_serializados = _serializar_campos_ferramentas(ferramentas, campos)
            if etapa["id"] == "identificacao":
                manual = ferramentas.etiquetas_qtd_manual
                efetivo = manual if manual is not None else calculo_etiquetas
                subtitle = f"Calculado: {calculo_etiquetas} etiqueta(s) para {quantidade_pecas} {unidade}. Em uso: {efetivo}."
            elif etapa["id"] == "cura_condutores" and fixacoes_roebel is not None:
                br_auto = fixacoes_roebel["barra_roscada_1"]
                porca_auto = fixacoes_roebel["porca_1"]
                br_efetivo = ferramentas.cura_cond_barra_roscada_qtd if ferramentas.cura_cond_barra_roscada_qtd is not None else br_auto
                porca_efetivo = ferramentas.cura_cond_porca_qtd if ferramentas.cura_cond_porca_qtd is not None else porca_auto
                subtitle = (
                    f'Calculado ({fixacoes_roebel["lotes"]} lote(s) de {fixacoes_roebel["tamanho_lote"]} barras '
                    f'para {quantidade_pecas} {unidade}): '
                    f'Barra roscada 1": {br_auto} un. (em uso: {br_efetivo}) | '
                    f'Porca 1": {porca_auto} un. (em uso: {porca_efetivo}).'
                )
                for campo_item in campos_serializados:
                    if campo_item["name"] == "cura_cond_barra_roscada_qtd":
                        campo_item["label"] = 'Barra roscada 1" (ajuste manual)'
                    elif campo_item["name"] == "cura_cond_porca_qtd":
                        campo_item["label"] = 'Porca 1" (ajuste manual)'
            elif etapa["id"] == "acabamento_condutores":
                manual = ferramentas.acab_cond_lixas_qtd_manual
                efetivo = manual if manual is not None else calculo_lixas
                subtitle = f"Calculado: {calculo_lixas} lixa(s) para {quantidade_pecas} {unidade}. Em uso: {efetivo}."
            secoes.append({
                "id": "ferramentas_" + etapa["id"],
                "title": etapa["titulo"],
                "subtitle": subtitle,
                "fields": campos_serializados,
            })
        if etapa.get("fixacoes"):
            secoes.append({
                "id": "fixacoes_cura_isolacao",
                "title": "Barra roscada e porca \u2014 cura da isola\u00e7\u00e3o",
                "subtitle": "Cadastre cada tamanho separadamente; o comprimento \u00e9 opcional para porcas.",
                "fields": [],
                "fixacao_groups": serializar_fixacoes_cura(ferramentas),
            })
    return secoes

def _serializar_aba(
    maquina: Maquina,
    tab_id: str,
    *,
    cache_ctx: _ContextoSerializacaoMateriais | None = None,
) -> dict[str, Any]:
    if tab_id == "dados_gerais":
        form = DadosMaquinaForm(instance=maquina)
        caracteristicas = _serializar_grupo(form.obter_caracteristicas())
        unidade = form.initial["potencia_unidade"]
        for campo in caracteristicas:
            if campo["name"] == "potencia_valor":
                valor = form.initial["potencia_valor"]
                campo["display"] = f"{_fmt_num(valor, 2)} {unidade}" if valor is not None else "—"
            elif campo["name"] == "fator_potencia":
                valor = maquina.fator_potencia
                campo["display"] = _fmt_num(valor, 2) if valor is not None else "—"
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
                    "fields": caracteristicas,
                },
            ],
        }

    if tab_id == "estator":
        estator = cache_ctx.obter_estator(maquina) if cache_ctx is not None else DadosEstator.objects.get_or_create(maquina=maquina)[0]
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

        eh_cavalete = estator.tipo_bobina == "multiespiras" and estator.tipo_bobinado == "cavalete"
        variacoes = serializar_variacoes_bobina(estator) if estator.tipo_bobina == "multiespiras" else []
        passos_secoes = []
        if eh_cavalete:
            campos_passos = ("numero_bobinas", "possui_varios_tamanhos_bobina", "passo")
            passos_secoes.append({
                "id": "passos_cavalete",
                "title": "Passos da Bobina Cavalete",
                "fields": [_serializar_campo(form[nome]) for nome in campos_passos],
                "variacoes_bobina": variacoes,
                "variacoes_bobina_ativas": bool(estator.possui_varios_tamanhos_bobina),
                "tipo_bobinado": "cavalete",
            })
            bobinado_fields = [f for f in bobinado_fields if f["name"] not in campos_passos]

        bobinado_sec: dict[str, Any] = {
            "id": "bobinado",
            "title": "Dados do Bobinado",
            "subtitle": "Tipo de bobina/bobinado, espiras, ligações, sensores e barras.",
            "fields": bobinado_fields,
            "variacoes_bobina": [] if eh_cavalete else variacoes,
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
                *passos_secoes,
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
                    "id": "calcos_ranhura",
                    "title": "Cal\u00e7os da Ranhura",
                    "subtitle": "Registros empilhados no fundo, meio e topo do canal.",
                    "fields": [],
                    "shim_groups": _serializar_calcos_ranhura(perif),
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
        tipo_bobina, _, _ = (
            cache_ctx.obter_contexto_bobina(maquina)
            if cache_ctx is not None
            else _get_contexto_bobina(maquina)
        )
        form = DadosGeometricosForm(instance=geo)
        eh_roebel = tipo_bobina != "multiespiras"

        ranhura_img_map = {
            "ranhura1": _static_versionado("operacao/img/ranhura_1.png"),
            "ranhura2": _static_versionado("operacao/img/ranhura_2.png"),
            "ranhura3": _static_versionado("operacao/img/ranhura_3.png"),
        }
        ranhura_img_atual = ranhura_img_map.get(
            geo.tipo_ranhura or "ranhura1",
            ranhura_img_map["ranhura1"],
        )

        ranhura_fields = _serializar_grupo(form.obter_ranhura())
        if "tipo_ranhura" in form.fields and not any(f["name"] == "tipo_ranhura" for f in ranhura_fields):
            ranhura_fields.insert(0, _serializar_campo(form["tipo_ranhura"]))
        if "tipo_canal" in form.fields and not any(f["name"] == "tipo_canal" for f in ranhura_fields):
            ranhura_fields.insert(1, _serializar_campo(form["tipo_canal"]))

        calco_fields = _serializar_grupo(form.obter_calco())
        tipo_calco = {"calco1": "trapezoidal", "calco2": "hexagonal", "calco3": "retangular", "calco4": "oblongo"}.get(geo.tipo_calco, geo.tipo_calco or "trapezoidal")
        rotulos_calco = {
            "trapezoidal": {"calco_a": "Largura da base", "calco_b": "Largura do topo", "calco_c": "Altura"},
            "hexagonal": {"calco_a": "Largura m\u00e1xima", "calco_b": "Largura das faces planas", "calco_c": "Altura"},
            "retangular": {"calco_a": "Largura", "calco_b": "Altura", "calco_c": "N\u00e3o utilizado"},
            "oblongo": {"calco_a": "Largura total", "calco_b": "Altura", "calco_c": "Raio dos extremos"},
        }
        for campo in calco_fields:
            if campo["name"] in rotulos_calco.get(tipo_calco, {}):
                campo["label"] = rotulos_calco[tipo_calco][campo["name"]]
            elif campo["name"] == "calco_d":
                campo["label"] = "L (comprimento da cunha)"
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
                    "field_labels_by_selector": DadosGeometricosForm.ROTULOS_RANHURA_POR_TIPO,
                    "hidden_fields_by_selector": DadosGeometricosForm.CAMPOS_OCULTOS_RANHURA_POR_TIPO,
                    "fields": ranhura_fields,
                },
                bobina_sec,
                condutor_sec,
                {
                    "id": "calco_geo",
                    "title": "Seção das Cunhas",
                    "subtitle": "Perfil e dimensões da cunha de fechamento da ranhura.",
                    "image_url": static("operacao/img/calco_1.png"),
                    "image_alt": "Desenho de referência dos perfis de cunha",
                    "fields": calco_fields,
                },
            ],
        }

    if tab_id == "construtivos":
        bob, _ = DadosConstrutivosBobina.objects.get_or_create(maquina=maquina)
        tipo_bobina, tipo_bobinado, _ = (
            cache_ctx.obter_contexto_bobina(maquina)
            if cache_ctx is not None
            else _get_contexto_bobina(maquina)
        )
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
                *form.CROQUI_ROEBEL_FUNDO,
                *form.CROQUI_ROEBEL_TOPO,
                form.CAMPO_COMPRIMENTO_TOTAL_ROEBEL,
                *bob.COTAS_CURVAS_ROEBEL,
            ):
                if fname in form.fields:
                    roebel_fields.append(_serializar_campo(form[fname]))

            sections.append(
                {
                    "id": "barras_roebel",
                    "title": "Barras Roebel (Fundo / Topo)",
                    "subtitle": "Cabeceiras, pontas expostas, comprimentos, raios e angulação das barras.",
                    "image_url": img_croqui,
                    "image_alt": "Croqui construtivo de barra Roebel",
                    "fields": roebel_fields,
                    "fields_after_barras": list(bob.COTAS_CURVAS_ROEBEL),
                    "barras_toggle": {
                        "field": "barras_topo_fundo_iguais",
                        "value": bool(bob.barras_topo_fundo_iguais),
                        "group_title": "Barra (Topo e Fundo)",
                        "pairs": list(form.pares_croqui_roebel()),
                    },
                }
            )
        elif tipo_bobinado == "cavalete":
            estator = maquina.dados_estator
            campos_cavalete = []
            if not estator.possui_varios_tamanhos_bobina:
                parte_reta = _serializar_campo(form["croqui_k"])
                parte_reta["label"] = "Parte reta A (mm)"
                cab = _serializar_campo(form["croqui_j"])
                comprimento = (bob.croqui_j or 0) + (bob.croqui_l or 0)
                cab.update(
                    name="comprimento_cabeceira_cavalete_mm",
                    label="Comprimento da cabeceira (mm)",
                    value=str(comprimento) if comprimento else "",
                    display=_fmt_num(comprimento, 2) if comprimento else "\u2014",
                )
                ponta = _serializar_campo(form["croqui_ponta"])
                ponta["label"] = "Comprimento da ponta (mm)"
                campos_cavalete = [parte_reta, cab, _serializar_campo(form["raio_cabeceira_cavalete_mm"]), ponta]
            sections.append({
                "id": "croqui",
                "title": "Medidas da Bobina Cavalete",
                "fields": campos_cavalete,
                "variacoes_bobina": serializar_variacoes_bobina(estator) if estator.possui_varios_tamanhos_bobina else [],
                "variacoes_bobina_ativas": bool(estator.possui_varios_tamanhos_bobina),
                "tipo_bobinado": tipo_bobinado,
            })
        else:
            sections.append(
                {
                    "id": "croqui",
                    "title": "Croqui",
                    "subtitle": "Cotas do croqui construtivo da bobina multiespiras.",
                    "image_url": img_croqui,
                    "image_alt": "Croqui construtivo de bobina multiespiras",
                    "fields": _serializar_grupo(form.obter_croqui()),
                    "variacoes_bobina": serializar_variacoes_bobina(getattr(maquina, "dados_estator", None)),
                    "variacoes_bobina_ativas": bool(getattr(getattr(maquina, "dados_estator", None), "possui_varios_tamanhos_bobina", False)),
                    "total_bobinas": str(getattr(getattr(maquina, "dados_estator", None), "numero_bobinas", None) or ""),
                    "tipo_bobinado": tipo_bobinado,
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

    if tab_id == "fabricacao":
        ctx_local = cache_ctx if cache_ctx is not None else _ContextoSerializacaoMateriais()
        tipo_bobina, tipo_bobinado, _ = ctx_local.obter_contexto_bobina(maquina)
        estator_fab = ctx_local.obter_estator(maquina)
        ferramentas = FerramentasFabricacao.objects.filter(maquina=maquina).first() or FerramentasFabricacao(maquina=maquina)
        if tipo_bobina == "multiespiras":
            instancia = ctx_local.obter_bobinagem(maquina, "unica")
            sobressalente_qtd = int(getattr(instancia, "sobressalente_bobinas", 0) or 0)
            titulo_posicao = "Bobina cavalete" if tipo_bobinado == "cavalete" else "Bobina multiespiras"
            posicoes = [{
                "posicao": "unica",
                "title": titulo_posicao,
                "sections": _serializar_secoes_fabricacao(
                    instancia,
                    "unica",
                    maquina=maquina,
                    estator=estator_fab,
                    cache_ctx=ctx_local,
                ),
            }]
        else:
            topo = ctx_local.obter_bobinagem(maquina, "topo")
            fundo = ctx_local.obter_bobinagem(maquina, "fundo")
            sobressalente_qtd = sum(distribuir_sobressalentes_roebel(topo, fundo))
            fundo_copia_iso = bool((fundo.copiar_topo_campos or {}).get(PREFIXO_COPIA_ETAPA + "isolacao_barras"))
            posicoes = [
                {
                    "posicao": "topo",
                    "title": "Barra de Topo",
                    "sections": _serializar_secoes_fabricacao(
                        topo,
                        "topo",
                        maquina=maquina,
                        estator=estator_fab,
                        outra_posicao_mat=fundo,
                        outra_posicao_nome="fundo",
                        outra_posicao_copia_topo=fundo_copia_iso,
                        cache_ctx=ctx_local,
                    ),
                },
                {
                    "posicao": "fundo",
                    "title": "Barra de Fundo",
                    "sections": _serializar_secoes_fabricacao(
                        fundo,
                        "fundo",
                        pode_copiar=tipo_bobina == "barra_roebel",
                        maquina=maquina,
                        estator=estator_fab,
                        outra_posicao_mat=topo,
                        outra_posicao_nome="topo",
                        outra_posicao_copia_topo=fundo_copia_iso,
                        cache_ctx=ctx_local,
                    ),
                },
            ]
        return {
            "id": "fabricacao",
            "title": "Fabrica\u00e7\u00e3o",
            "url": reverse("maquinas:fabricacao", args=[maquina.id]),
            "sections": posicoes[0]["sections"],
            "fabricacao_positions": posicoes,
            "ferramentas_sections": _serializar_secoes_ferramentas(
                ferramentas,
                estator_fab,
                sobressalente=sobressalente_qtd,
            ),
        }

    if tab_id == "bobinagem":
        ctx_local = cache_ctx if cache_ctx is not None else _ContextoSerializacaoMateriais()
        tipo_bobina, _, barras_iguais = ctx_local.obter_contexto_bobina(maquina)

        if tipo_bobina == "multiespiras":
            mat_unica = ctx_local.obter_bobinagem(maquina, "unica")
            excluir = {
                *CAMPOS_FABRICACAO_MATERIAIS,
                "condutor_topo",
                "pavio_central",
                "isolacao_entre_colunas",
                "comprimento_transposicao_mm",
                "n_transposicao",
                "sobressalente_barras",
            }
            secoes_unica = _serializar_secoes_bobinagem(mat_unica, excluir, cache_ctx=ctx_local)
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

        mat_topo = ctx_local.obter_bobinagem(maquina, "topo")
        mat_fundo = ctx_local.obter_bobinagem(maquina, "fundo")
        excluir_roebel = {
            *CAMPOS_FABRICACAO_MATERIAIS,
            "condutor_topo",
            "isolacao_panqueca",
            "sobreposicao_iso_panqueca",
            "sobressalente_bobinas",
        }
        secoes_topo = _serializar_secoes_bobinagem(mat_topo, excluir_roebel, cache_ctx=ctx_local)
        secoes_fundo = _serializar_secoes_bobinagem(mat_fundo, excluir_roebel, cache_ctx=ctx_local)
        sob_fundo, sob_topo = distribuir_sobressalentes_roebel(mat_topo, mat_fundo)
        for secoes, pos, quantidade in ((secoes_topo, "topo", sob_topo), (secoes_fundo, "fundo", sob_fundo)):
            parametros = next(secao for secao in secoes if secao["id"] == "parametros")
            campo = next(item for item in parametros["fields"] if item["name"] == "sobressalente_barras")
            campo.update(
                label=f"Nº de barras sobressalentes de {pos}", value=str(quantidade),
                display=_fmt_num(quantidade, 0), step="1", required=True,
            )

        if barras_iguais:
            # Monta visão compartilhada única: se topo e fundo divergirem, não escolhe lado silenciosamente
            secoes_compartilhadas: list[dict[str, Any]] = []
            for sec_t, sec_f in zip(secoes_topo, secoes_fundo):
                campos_f_por_nome = {f["name"]: f for f in sec_f["fields"]}
                campos_comp: list[dict[str, Any]] = []
                for ft in sec_t["fields"]:
                    ff = campos_f_por_nome.get(ft["name"])
                    if ft["name"] == "sobressalente_barras":
                        campos_comp.append({**ft, "name": "sobressalente_barras_topo"})
                        if ff is not None:
                            campos_comp.append({**ff, "name": "sobressalente_barras_fundo"})
                        continue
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
                    "copiar_topo_campos": {
                        chave: valor for chave, valor in (mat_fundo.copiar_topo_campos or {}).items()
                        if not chave.startswith(PREFIXO_COPIA_ETAPA)
                    },
                },
            ],
        }

    raise ValueError(f"Aba desconhecida: {tab_id}")


def _compactar_campo_material(
    field: dict[str, Any],
    catalogo_materiais: dict[str, list[dict[str, Any]]],
    catalogo_base: dict[str, list[dict[str, Any]]],
    ids_base_por_chave: dict[str, set[str]],
    ctx_fallback: _ContextoSerializacaoMateriais,
) -> dict[str, Any]:
    mat_sel = field.get("material_selecao")
    opcoes = field.get("options")
    if not mat_sel or not isinstance(opcoes, list):
        return field

    ctx = str(mat_sel.get("contexto") or "")
    app = str(mat_sel.get("aplicacao") or "")
    proc = str(mat_sel.get("processo") or "")
    if not ctx:
        return field

    chave = f"{ctx}|{app}|{proc}"
    lista_base = catalogo_base.get(chave)
    if lista_base is None:
        lista_base, ids_base = ctx_fallback.obter_opcoes_base(ctx, app, proc)
        catalogo_base[chave] = lista_base
        ids_base_por_chave[chave] = ids_base
    else:
        ids_base = ids_base_por_chave.get(chave)
        if ids_base is None:
            ids_base = {str(op.get("value", "")) for op in lista_base}
            ids_base_por_chave[chave] = ids_base

    ids_campo = {str(op.get("value", "")) for op in opcoes}
    # Só substitui por options_ref quando o campo contém toda a base elegível
    if not ids_base.issubset(ids_campo):
        return field

    catalogo_materiais[chave] = lista_base
    extras = [op for op in opcoes if str(op.get("value", "")) not in ids_base]
    novo_campo = dict(field)
    novo_campo["options"] = None
    novo_campo["options_ref"] = chave
    novo_campo["options_extra"] = extras or None
    return novo_campo


def _compactar_secao(
    section: dict[str, Any],
    catalogo_materiais: dict[str, list[dict[str, Any]]],
    catalogo_base: dict[str, list[dict[str, Any]]],
    ids_base_por_chave: dict[str, set[str]],
    ctx_fallback: _ContextoSerializacaoMateriais,
) -> dict[str, Any]:
    nova_secao = dict(section)
    campos = section.get("fields")
    if isinstance(campos, list):
        nova_secao["fields"] = [
            _compactar_campo_material(
                campo,
                catalogo_materiais,
                catalogo_base,
                ids_base_por_chave,
                ctx_fallback,
            )
            if isinstance(campo, dict)
            else campo
            for campo in campos
        ]
    campo_ref = section.get("campo_iso_principal_ref")
    if isinstance(campo_ref, dict):
        nova_secao["campo_iso_principal_ref"] = _compactar_campo_material(
            campo_ref,
            catalogo_materiais,
            catalogo_base,
            ids_base_por_chave,
            ctx_fallback,
        )
    return nova_secao


def _compactar_aba(
    tab: dict[str, Any],
    catalogo_materiais: dict[str, list[dict[str, Any]]],
    catalogo_base: dict[str, list[dict[str, Any]]],
    ids_base_por_chave: dict[str, set[str]],
    ctx_fallback: _ContextoSerializacaoMateriais,
) -> dict[str, Any]:
    nova_aba = dict(tab)
    secoes_por_id_obj: dict[int, dict[str, Any]] = {}

    def compactar_lista_secoes(secoes):
        if not isinstance(secoes, list):
            return secoes
        res = []
        for sec in secoes:
            if not isinstance(sec, dict):
                res.append(sec)
                continue
            sid = id(sec)
            if sid not in secoes_por_id_obj:
                secoes_por_id_obj[sid] = _compactar_secao(
                    sec,
                    catalogo_materiais,
                    catalogo_base,
                    ids_base_por_chave,
                    ctx_fallback,
                )
            res.append(secoes_por_id_obj[sid])
        return res

    if "sections" in tab:
        nova_aba["sections"] = compactar_lista_secoes(tab["sections"])
    if "ferramentas_sections" in tab:
        nova_aba["ferramentas_sections"] = compactar_lista_secoes(tab["ferramentas_sections"])
    for chave_pos in ("fabricacao_positions", "bobinagem_positions"):
        posicoes = tab.get(chave_pos)
        if isinstance(posicoes, list):
            nova_aba[chave_pos] = [
                {**pos, "sections": compactar_lista_secoes(pos.get("sections"))}
                if isinstance(pos, dict)
                else pos
                for pos in posicoes
            ]
    return nova_aba


def compactar_opcoes_payload_prontuario(
    payload: dict[str, Any],
    *,
    catalogo_base: dict[str, list[dict[str, Any]]] | None = None,
) -> dict[str, Any]:
    """Deduplica opções de campos de material para o payload HTTP sem vazar exceções por campo."""
    resultado = dict(payload)
    catalogo_materiais: dict[str, list[dict[str, Any]]] = dict(payload.get("catalogo_materiais") or {})
    base_trabalho: dict[str, list[dict[str, Any]]] = dict(catalogo_base or {})
    ids_base_por_chave: dict[str, set[str]] = {}
    ctx_fallback = _ContextoSerializacaoMateriais()
    abas_compactadas_por_id: dict[int, dict[str, Any]] = {}

    def compactar_tab_unica(tab_obj):
        if not isinstance(tab_obj, dict):
            return tab_obj
        tid = id(tab_obj)
        if tid not in abas_compactadas_por_id:
            abas_compactadas_por_id[tid] = _compactar_aba(
                tab_obj,
                catalogo_materiais,
                base_trabalho,
                ids_base_por_chave,
                ctx_fallback,
            )
        return abas_compactadas_por_id[tid]

    for chave_lista in ("tabs", "tabs_atualizadas"):
        lista_abas = payload.get(chave_lista)
        if isinstance(lista_abas, list):
            resultado[chave_lista] = [compactar_tab_unica(t) for t in lista_abas]

    if isinstance(payload.get("tab"), dict):
        resultado["tab"] = compactar_tab_unica(payload["tab"])

    resultado["catalogo_materiais"] = catalogo_materiais
    return resultado


def serializar_prontuario_completo(
    maquina: Maquina,
    active_tab: str,
    *,
    compactar_opcoes: bool = False,
) -> dict[str, Any]:
    tab_ids = [
        "dados_gerais",
        "estator",
        "perifericos",
        "geometricos",
        "construtivos",
        "ensaios",
        "fabricacao",
        "bobinagem",
    ]
    cache_ctx = _ContextoSerializacaoMateriais()
    tabs = [_serializar_aba(maquina, tid, cache_ctx=cache_ctx) for tid in tab_ids]
    payload: dict[str, Any] = {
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
    if compactar_opcoes:
        return compactar_opcoes_payload_prontuario(
            payload,
            catalogo_base=cache_ctx.obter_catalogo_base_por_chave(),
        )
    return payload
