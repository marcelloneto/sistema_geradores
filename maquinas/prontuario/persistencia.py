from __future__ import annotations

from decimal import Decimal
from typing import Any

from django import forms
from django.core.exceptions import ValidationError
from django.db import models, transaction

from cadastros.models import DadosConstrutivosBobina, Maquina, MateriaisBobinagemRoebel
from cadastros.services.dados_nominais import normalizar_numero_elementos
from calculos.calculos.perfis_ranhura import validar_salvamento_cotas_ranhura
from materiais.models import Material
from materiais.services.selecao_service import validar_material_para_campo

CAMPOS_GRUPO_RANHURA = frozenset({
    "tipo_ranhura",
    "tipo_canal",
    "ranhura_a",
    "ranhura_b",
    "ranhura_c",
    "ranhura_d",
    "ranhura_e",
    "ranhura_f",
    "folga_ranhura",
})

from ..forms_modules.construtivos import DadosBobinaForm
from ..forms_modules.maquina import preparar_potencia_maquina
from .bobinagem import calcular_bobinagem_dinamico
from .cabos_perifericos import _salvar_cabos_perifericos, _validar_cabos_perifericos
from .calcos_ranhura import _salvar_calcos_ranhura, _validar_calcos_ranhura
from .variacoes_bobina import (
    salvar_variacoes_bobina,
    sincronizar_croqui_legado,
    validar_variacoes_bobina,
)
from .comuns import (
    MATERIAIS_BOBINAGEM_POR_TIPO,
    _copiar_campos_bobinagem,
    _get_contexto_bobina,
    _get_tab_instance,
    _obter_ou_criar_bobinagem,
)
from .serializacao import (
    _ContextoSerializacaoMateriais,
    _serializar_aba,
    compactar_opcoes_payload_prontuario,
)


@transaction.atomic
def salvar_secao_prontuario(
    maquina: Maquina,
    tab_id: str,
    fields_data: dict[str, Any],
    posicao: str | None = None,
    copiar_topo_campos: dict[str, Any] | None = None,
    *,
    compactar_opcoes: bool = False,
) -> tuple[bool, dict[str, Any]]:
    if tab_id == "fabricacao":
        from .fabricacao import salvar_secao_fabricacao
        return salvar_secao_fabricacao(
            maquina,
            fields_data,
            posicao,
            compactar_opcoes=compactar_opcoes,
        )

    if tab_id == "bobinagem":
        fields_data = fields_data.copy()
        errors: dict[str, list[str]] = {}
        campos_sobressalentes = (
            {"sobressalente_barras_topo", "sobressalente_barras_fundo"}
            if posicao == "compartilhada"
            else {"sobressalente_barras"}
        )
        campo_quantidade = forms.IntegerField(min_value=0, max_value=2147483647)
        for nome in campos_sobressalentes.intersection(fields_data):
            try:
                fields_data[nome] = campo_quantidade.clean(fields_data[nome])
            except ValidationError as erro:
                errors[nome] = erro.messages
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

        # Uma alteração do Topo pode gravar o Fundo enquanto outro usuário o edita.
        Maquina.objects.select_for_update().get(pk=maquina.pk)

    # Modo compartilhado em Bobinagem (barras_topo_fundo_iguais=True): grava em 'topo' e 'fundo'
    if tab_id == "bobinagem" and posicao == "compartilhada":
        mat_topo = _obter_ou_criar_bobinagem(maquina, "topo")
        mat_fundo = _obter_ou_criar_bobinagem(maquina, "fundo")
        errors: dict[str, list[str]] = {}
        alterados_topo: list[str] = []
        alterados_fundo: list[str] = []

        for fname, raw_val in fields_data.items():
            if fname == "sobressalente_barras_topo":
                mat_topo.sobressalente_barras = raw_val
                alterados_topo.append("sobressalente_barras")
                continue
            if fname == "sobressalente_barras_fundo":
                mat_fundo.sobressalente_barras = raw_val
                alterados_fundo.append("sobressalente_barras")
                continue
            if fname in ("maquina", "posicao", "copiar_topo_campos", "condutor_topo", "sobressalente_barras"):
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
                elif issubclass(model_field.related_model, Material):
                    atual_comp = val_t_atual if val_t_atual == val_f_atual else None
                    obj_valido, erro_mat = validar_material_para_campo(
                        raw_val,
                        fname,
                        atual_id=atual_comp,
                        rotulo_campo=str(model_field.verbose_name or fname),
                        model_cls=model_field.related_model,
                    )
                    if erro_mat:
                        errors[fname] = [erro_mat]
                        continue
                    pk_int = obj_valido.pk if obj_valido is not None else None
                    setattr(mat_topo, f"{fname}_id", pk_int)
                    setattr(mat_fundo, f"{fname}_id", pk_int)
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
            elif isinstance(model_field, models.IntegerField):
                if raw_val in ("", None):
                    continue
                try:
                    int_val = int(raw_val)
                except (TypeError, ValueError):
                    errors[fname] = ["Informe um número inteiro válido."]
                    continue
                if isinstance(model_field, models.PositiveIntegerField) and int_val < 0:
                    errors[fname] = ["O valor não pode ser negativo."]
                    continue
                setattr(mat_topo, fname, int_val)
                setattr(mat_fundo, fname, int_val)
                alterados_topo.append(fname)
                alterados_fundo.append(fname)

        if errors:
            return False, {"errors": errors, "error": next(iter(errors.values()))[0]}

        alterou_sobressalentes = "sobressalente_barras" in alterados_topo or "sobressalente_barras" in alterados_fundo
        if (
            alterou_sobressalentes
            and mat_fundo.sobressalente_barras != mat_topo.sobressalente_barras
            and (mat_fundo.copiar_topo_campos or {}).get("sobressalente_barras")
        ):
            mat_fundo.copiar_topo_campos = {**mat_fundo.copiar_topo_campos, "sobressalente_barras": False}
            alterados_fundo.append("copiar_topo_campos")

        if alterados_topo:
            mat_topo.save(update_fields=alterados_topo)
        if alterados_fundo:
            mat_fundo.save(update_fields=alterados_fundo)

        cache_ctx = _ContextoSerializacaoMateriais()
        tabs_atualizadas = [_serializar_aba(maquina, "bobinagem", cache_ctx=cache_ctx)]
        if alterou_sobressalentes:
            tabs_atualizadas.append(_serializar_aba(maquina, "fabricacao", cache_ctx=cache_ctx))
        resp_comp = {
            "tab": tabs_atualizadas[0],
            "tabs_atualizadas": tabs_atualizadas,
            "bobinagem_calculos": calcular_bobinagem_dinamico(maquina, posicao="compartilhada"),
            "mensagem": "Materiais compartilhados salvos em Barra de Topo e Barra de Fundo.",
        }
        if compactar_opcoes:
            resp_comp = compactar_opcoes_payload_prontuario(
                resp_comp,
                catalogo_base=cache_ctx.obter_catalogo_base_por_chave(),
            )
        return True, resp_comp

    instance = _get_tab_instance(maquina, tab_id, posicao=posicao)
    model_cls = instance.__class__

    errors: dict[str, list[str]] = {}
    if tab_id == "estator":
        tipo_bobina = fields_data.get("tipo_bobina", instance.tipo_bobina)
        tipo_bobinado = fields_data.get("tipo_bobinado", instance.tipo_bobinado)
        if tipo_bobina == "barra_roebel" and tipo_bobinado == "cavalete":
            errors["tipo_bobinado"] = ["Cavalete s\u00f3 est\u00e1 dispon\u00edvel para bobinas multiespiras."]
        tipo_construcao = fields_data.get("tipo_construcao_roebel", instance.tipo_construcao_roebel)
        if tipo_bobina == "barra_roebel" and tipo_construcao not in ("simples", "dupla"):
            errors["tipo_construcao_roebel"] = ["Selecione Roebel simples ou dupla."]
        if errors:
            return False, {"errors": errors, "error": next(iter(errors.values()))[0]}

    cabos_preparados = None
    if tab_id == "perifericos" and "cabos" in fields_data:
        cabos_preparados, erros_cabos = _validar_cabos_perifericos(instance, fields_data["cabos"])
        if erros_cabos:
            return False, {"errors": erros_cabos, "error": next(iter(erros_cabos.values()))[0]}

    variacoes_bobina_preparadas = None
    estator_variacoes = getattr(maquina, "dados_estator", None)
    if tab_id == "estator" and tipo_bobina == "multiespiras":
        usa_variacoes = fields_data.get("possui_varios_tamanhos_bobina", instance.possui_varios_tamanhos_bobina)
        editando_passos = {"variacoes_bobina", "possui_varios_tamanhos_bobina", "numero_bobinas"} & fields_data.keys()
        if usa_variacoes and editando_passos:
            variacoes_bobina_preparadas, erros_variacoes = validar_variacoes_bobina(
                instance,
                fields_data.get("variacoes_bobina"),
                fields_data.get("numero_bobinas", instance.numero_bobinas),
                tipo_bobinado=tipo_bobinado,
            )
            if erros_variacoes:
                return False, {"errors": erros_variacoes, "error": next(iter(erros_variacoes.values()))[0]}

    if tab_id == "construtivos" and estator_variacoes and estator_variacoes.possui_varios_tamanhos_bobina and "variacoes_bobina" in fields_data:
        variacoes_bobina_preparadas, erros_variacoes = validar_variacoes_bobina(
            estator_variacoes, fields_data["variacoes_bobina"], estator_variacoes.numero_bobinas,
            tipo_bobinado=estator_variacoes.tipo_bobinado, exigir_medidas=True,
        )
        if erros_variacoes:
            return False, {"errors": erros_variacoes, "error": next(iter(erros_variacoes.values()))[0]}

    if (
        tab_id == "construtivos"
        and estator_variacoes
        and estator_variacoes.tipo_bobina == "multiespiras"
        and estator_variacoes.tipo_bobinado == "cavalete"
        and not estator_variacoes.possui_varios_tamanhos_bobina
        and "comprimento_cabeceira_cavalete_mm" in fields_data
    ):
        fields_data = fields_data.copy()
        nome_cabeceira = "comprimento_cabeceira_cavalete_mm"
        campo_medida = forms.DecimalField(max_digits=10, decimal_places=2, min_value=0, required=False)
        for nome in (nome_cabeceira, "croqui_k", "raio_cabeceira_cavalete_mm", "croqui_ponta"):
            if nome not in fields_data:
                continue
            try:
                valor = fields_data[nome]
                fields_data[nome] = campo_medida.clean(str(valor).replace(",", ".") if valor is not None else None)
            except ValidationError as exc:
                errors[nome] = exc.messages
        if errors:
            return False, {"errors": errors, "error": next(iter(errors.values()))[0]}
        comprimento = fields_data.pop(nome_cabeceira)
        comprimento_atual = (instance.croqui_j or 0) + (instance.croqui_l or 0)
        if (comprimento or 0) != comprimento_atual:
            fields_data.update(croqui_j=comprimento, croqui_l=None)

    calcos_ranhura_preparados = None
    if tab_id == "perifericos" and "calcos_ranhura" in fields_data:
        calcos_ranhura_preparados, erros_calcos = _validar_calcos_ranhura(
            instance,
            fields_data["calcos_ranhura"],
        )
        if erros_calcos:
            return False, {"errors": erros_calcos, "error": next(iter(erros_calcos.values()))[0]}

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

    if tab_id == "dados_gerais":
        try:
            campos_potencia = preparar_potencia_maquina(fields_data, instance)
        except ValidationError as exc:
            errors.update(exc.message_dict)
        else:
            for nome, valor in campos_potencia.items():
                setattr(instance, nome, valor)
        campos_nominais = {"potencia_valor", "potencia_unidade", "potencia_kva", "potencia_kw", "fator_potencia"}
        fields_data = {nome: valor for nome, valor in fields_data.items() if nome not in campos_nominais}

    for fname, raw_val in fields_data.items():
        if tab_id == "estator" and fname == "numero_elementos":
            try:
                instance.numero_elementos = normalizar_numero_elementos(raw_val)
            except ValidationError as exc:
                errors[fname] = exc.messages
            continue
        if fname in ("maquina", "posicao", "copiar_topo_campos", "numero_barras_total"):
            continue
        if tab_id == "perifericos" and fname == "calcos_ranhura":
            continue
        try:
            model_field = model_cls._meta.get_field(fname)
        except Exception:
            continue
        if model_field.auto_created or not model_field.concrete or model_field.many_to_many:
            continue

        if isinstance(model_field, models.BooleanField):
            setattr(instance, fname, bool(raw_val))
        elif isinstance(model_field, models.ForeignKey):
            if raw_val in ("", None):
                if not model_field.null:
                    errors[fname] = ["Este campo é obrigatório."]
                else:
                    setattr(instance, f"{fname}_id", None)
            elif issubclass(model_field.related_model, Material):
                atual_id = getattr(instance, f"{fname}_id", None)
                obj_valido, erro_mat = validar_material_para_campo(
                    raw_val,
                    fname,
                    atual_id=atual_id,
                    rotulo_campo=str(model_field.verbose_name or fname),
                    model_cls=model_field.related_model,
                )
                if erro_mat:
                    errors[fname] = [erro_mat]
                else:
                    setattr(instance, f"{fname}_id", obj_valido.pk if obj_valido is not None else None)
            else:
                try:
                    pk_int = int(raw_val)
                    if not model_field.related_model.objects.filter(pk=pk_int).exists():
                        errors[fname] = ["Registro selecionado não encontrado."]
                    else:
                        setattr(instance, f"{fname}_id", pk_int)
                except (TypeError, ValueError):
                    errors[fname] = ["Valor inválido."]
        elif tab_id == "construtivos" and fname in DadosConstrutivosBobina.COTAS_CURVAS_ROEBEL_LEGADAS:
            continue
        elif tab_id == "construtivos" and fname in DadosBobinaForm.MEDIDAS_ROEBEL_VALIDADAS:
            try:
                valor = str(raw_val).strip().replace(",", ".") if raw_val is not None else ""
                setattr(instance, fname, model_field.clean(valor or None, instance))
            except ValidationError as exc:
                errors[fname] = exc.messages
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
                    valor_decimal = Decimal(str(raw_val).replace(",", "."))
                    if not valor_decimal.is_finite() or valor_decimal != valor_decimal.to_integral_value():
                        raise ValueError("fracao")
                    val_int = int(valor_decimal)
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

    if tab_id == "geometricos" and CAMPOS_GRUPO_RANHURA.intersection(fields_data):
        erros_ranhura = validar_salvamento_cotas_ranhura(
            instance.tipo_ranhura,
            ranhura_a=instance.ranhura_a,
            ranhura_b=instance.ranhura_b,
            ranhura_c=instance.ranhura_c,
            ranhura_d=instance.ranhura_d,
            ranhura_e=instance.ranhura_e,
            ranhura_f=instance.ranhura_f,
        )
        if erros_ranhura:
            return False, {
                "errors": erros_ranhura,
                "error": next(iter(erros_ranhura.values()))[0],
            }

    alterou_sobressalentes = tab_id == "bobinagem" and "sobressalente_barras" in fields_data
    # Tratamento especial de copiar_topo_campos e espelhamento em Bobinagem
    if tab_id == "bobinagem":
        assert isinstance(instance, MateriaisBobinagemRoebel)
        tipo_bobina, _, _ = _get_contexto_bobina(maquina)
        if instance.posicao == "fundo":
            if isinstance(copiar_topo_campos, dict):
                from .fabricacao import PREFIXO_COPIA_ETAPA

                preferencias_fabricacao = {
                    chave: valor for chave, valor in (instance.copiar_topo_campos or {}).items()
                    if chave.startswith(PREFIXO_COPIA_ETAPA)
                }
                instance.copiar_topo_campos = {
                    **preferencias_fabricacao,
                    **{chave: bool(valor) for chave, valor in copiar_topo_campos.items()
                       if not chave.startswith(PREFIXO_COPIA_ETAPA)},
                }
            campos_marcados = {k for k, v in (instance.copiar_topo_campos or {}).items() if v}
            if campos_marcados:
                mat_topo = _obter_ou_criar_bobinagem(maquina, "topo")
                sobressalentes_antes = instance.sobressalente_barras
                _copiar_campos_bobinagem(mat_topo, instance, apenas_campos=campos_marcados)
                alterou_sobressalentes |= instance.sobressalente_barras != sobressalentes_antes
            else:
                instance.save()
        else:
            instance.save()
            if tipo_bobina != "multiespiras" and instance.posicao == "topo":
                mat_fundo = _obter_ou_criar_bobinagem(maquina, "fundo")
                campos_marcados = {k for k, v in (mat_fundo.copiar_topo_campos or {}).items() if v}
                if campos_marcados:
                    sobressalentes_antes = mat_fundo.sobressalente_barras
                    _copiar_campos_bobinagem(instance, mat_fundo, apenas_campos=campos_marcados)
                    alterou_sobressalentes |= mat_fundo.sobressalente_barras != sobressalentes_antes
    else:
        instance.save()

    if tab_id == "perifericos" and cabos_preparados is not None:
        _salvar_cabos_perifericos(instance, cabos_preparados)

    if tab_id == "perifericos" and calcos_ranhura_preparados is not None:
        _salvar_calcos_ranhura(instance, calcos_ranhura_preparados)

    if tab_id == "estator" and variacoes_bobina_preparadas is not None:
        salvar_variacoes_bobina(instance, variacoes_bobina_preparadas)
    elif tab_id == "construtivos" and variacoes_bobina_preparadas is not None and estator_variacoes:
        salvar_variacoes_bobina(estator_variacoes, variacoes_bobina_preparadas)
        sincronizar_croqui_legado(estator_variacoes)

    cache_ctx = _ContextoSerializacaoMateriais()
    tabs_atualizadas = [_serializar_aba(maquina, tab_id, cache_ctx=cache_ctx)]
    if tab_id == "estator":
        for dep in ("geometricos", "construtivos", "bobinagem"):
            tabs_atualizadas.append(_serializar_aba(maquina, dep, cache_ctx=cache_ctx))
    elif alterou_sobressalentes:
        tabs_atualizadas.append(_serializar_aba(maquina, "fabricacao", cache_ctx=cache_ctx))

    resp_final = {
        "tab": tabs_atualizadas[0],
        "tabs_atualizadas": tabs_atualizadas,
        "bobinagem_calculos": calcular_bobinagem_dinamico(maquina, posicao=posicao),
        "mensagem": "Dados atualizados com sucesso.",
    }
    if compactar_opcoes:
        resp_final = compactar_opcoes_payload_prontuario(
            resp_final,
            catalogo_base=cache_ctx.obter_catalogo_base_por_chave(),
        )
    return True, resp_final
